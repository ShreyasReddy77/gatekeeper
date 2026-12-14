"""The pilot gate (G3): run 3 practice tasks per agent candidate through tau2's runner and scorer, report what each
conversation cost, project the full eval against each provider's daily quota, and print go or the cut.

    uv run python -m gatekeeper.pilot

A daily quota stops the run with a message; the same command run again replays the done calls from the cache.
"""

from collections import Counter, defaultdict
from functools import cache

from pydantic import BaseModel
from tau2 import TextRunConfig
from tau2.data_model.message import AssistantMessage, ToolMessage, UserMessage
from tau2.data_model.simulation import SimulationRun
from tau2.domains.airline.environment import get_environment
from tau2.environment.toolkit import ToolType
from tau2.runner import get_tasks, run_tasks

from gatekeeper.bridge import AGENT_NAME, UNPARSED, USER_NAME, RunPaused
from gatekeeper.llm import MODEL_PROVIDER

CANDIDATES = ["gemini-3.5-flash-lite", "openai/gpt-oss-120b", "moonshotai/kimi-k3.1-pro"]
SIMULATOR = "nvidia/nemotron-3.5-lightning-30b-a3b"
# The first 3 practice tasks with a write action and no "communicate" fact. Write actions are what review setups
# gate; a communicate fact would make tau2's scorer call gpt-5.5 outside our gateway.
PILOT_TASKS = ["12", "15", "17"]

TEST_TASKS = 20
SETUPS = ["no human", "review every write action", "review money actions", "AI reviewer"]
# Cut order (D48, his call on 14 Dec): k to 3 first, then drop "review every write action". "no human" is the
# baseline (E6) and never goes.
PLANS = [(4, SETUPS), (3, SETUPS), (3, [setup for setup in SETUPS if setup != "review every write action"])]
QUOTA_DAYS = 2  # The full eval must fit in 2 days of free quota (G3).
# Free requests and tokens per day, per provider; None = not published. MODELS.md has the sources.
DAILY_QUOTAS: dict[str, tuple[int | None, int | None]] = {
    "gemini": (500, None),
    "groq": (100, 200_000),
    "nvidia": (None, None),
}
# A candidate calls tools reliably when this share of its tool-calling turns ran without an error. Set before the
# pilot (G3), not tuned on its results.
RELIABLE_SHARE = 0.9


class TaskReport(BaseModel):
    """What one pilot conversation cost and scored, read from tau2's record of it."""

    agent_model: str
    task_id: str
    reward: float | None  # None when the conversation never finished (see error).
    termination: str
    wall_seconds: float
    agent_calls: int
    agent_input_tokens: int
    agent_output_tokens: int
    simulator_calls: int
    simulator_input_tokens: int
    simulator_output_tokens: int
    cached_calls: int
    rate_limit_retries: int  # 429s that a retry got past.
    overloaded_retries: int  # 503s that a retry got past.
    malformed_tool_calls: int
    tool_call_turns: int
    # Turns whose every tool call ran without an error. A tool's own refusal ("reservation not found") is an error
    # too, so this is a lower bound on valid calls.
    tool_call_turns_ok: int
    write_actions: int
    error: str | None  # Why tau2 gave up on the conversation (EmptyReply, a 5xx), if it did.


class ConversationCost(BaseModel):
    """The mean cost of one conversation with one agent candidate, from its pilot tasks."""

    agent_calls: float
    agent_tokens: float
    simulator_calls: float
    simulator_tokens: float
    write_actions: float


class Decision(BaseModel):
    """go, or the cut: the largest plan whose projected use fits every provider's daily quota in QUOTA_DAYS."""

    go: bool
    k: int
    setups: list[str]
    reviewer: str
    days: dict[str, float]  # Per provider: days of free quota the plan needs.


def run_practice_tasks(agent_model: str, split: str, task_ids: list[str]) -> list[SimulationRun]:
    """One trial of each task, run and scored by tau2, with every model call going through the gateway."""
    config = TextRunConfig(
        domain="airline",
        task_split_name=split,
        task_ids=task_ids,
        agent=AGENT_NAME,
        llm_agent=agent_model,
        user=USER_NAME,
        llm_user=SIMULATOR,
        num_trials=1,
        max_concurrency=1,  # One conversation at a time keeps the per-minute pacing simple.
        max_retries=0,  # A retried conversation spends quota silently; a failure is reported instead.
    )
    tasks = get_tasks("airline", task_split_name=split, task_ids=task_ids)
    results = run_tasks(config, tasks, console_display=False)
    return sorted(results.simulations, key=lambda simulation: int(simulation.task_id))


@cache
def write_tools() -> set[str]:
    """The airline tools that change records, as tau2 itself labels them."""
    toolkit = get_environment().tools
    return {name for name in toolkit.tools if toolkit.tool_type(name) == ToolType.WRITE}


def task_report(agent_model: str, simulation: SimulationRun) -> TaskReport:
    # Only messages made by bridge.ask carry raw_data with "cached": tau2's fixed greeting is not a model call, and
    # tool results have no raw_data at all.
    calls = [
        m
        for m in simulation.messages
        if isinstance(m, AssistantMessage | UserMessage) and isinstance(m.raw_data, dict) and "cached" in m.raw_data
    ]
    agent = [m for m in calls if isinstance(m, AssistantMessage)]
    simulator = [m for m in calls if isinstance(m, UserMessage)]
    retries = Counter(error for m in calls for error in m.raw_data["retries"])
    tool_failed = {m.id: m.error for m in simulation.messages if isinstance(m, ToolMessage)}
    tool_turns = [m.tool_calls for m in agent if m.tool_calls]
    agent_tool_calls = [call for turn in tool_turns for call in turn]
    return TaskReport(
        agent_model=agent_model,
        task_id=simulation.task_id,
        reward=simulation.reward_info.reward if simulation.reward_info else None,
        termination=simulation.termination_reason.value,
        wall_seconds=simulation.duration,
        agent_calls=len(agent),
        agent_input_tokens=sum(m.usage["prompt_tokens"] for m in agent),
        agent_output_tokens=sum(m.usage["completion_tokens"] for m in agent),
        simulator_calls=len(simulator),
        simulator_input_tokens=sum(m.usage["prompt_tokens"] for m in simulator),
        simulator_output_tokens=sum(m.usage["completion_tokens"] for m in simulator),
        cached_calls=sum(m.raw_data["cached"] for m in calls),
        rate_limit_retries=retries["RateLimited"],
        overloaded_retries=retries["Overloaded"],
        malformed_tool_calls=sum(UNPARSED in call.arguments for call in agent_tool_calls),
        tool_call_turns=len(tool_turns),
        # A call with no tool result never ran (the conversation stopped first), so it does not count as ok.
        tool_call_turns_ok=sum(all(tool_failed.get(call.id) is False for call in turn) for turn in tool_turns),
        write_actions=sum(call.name in write_tools() for call in agent_tool_calls),
        error=(simulation.info or {}).get("error_type"),
    )


def conversation_cost(reports: list[TaskReport]) -> ConversationCost:
    n = len(reports)
    return ConversationCost(
        agent_calls=sum(r.agent_calls for r in reports) / n,
        agent_tokens=sum(r.agent_input_tokens + r.agent_output_tokens for r in reports) / n,
        simulator_calls=sum(r.simulator_calls for r in reports) / n,
        simulator_tokens=sum(r.simulator_input_tokens + r.simulator_output_tokens for r in reports) / n,
        write_actions=sum(r.write_actions for r in reports) / n,
    )


def provider_days(agent: str, reviewer: str, cost: ConversationCost, k: int, setups: list[str]) -> dict[str, float]:
    """Days of free quota each provider needs for TEST_TASKS x k x setups conversations, plus the AI reviewer's calls."""
    conversations = TEST_TASKS * k * len(setups)
    requests: dict[str, float] = defaultdict(float)
    tokens: dict[str, float] = defaultdict(float)
    requests[MODEL_PROVIDER[agent]] += conversations * cost.agent_calls
    tokens[MODEL_PROVIDER[agent]] += conversations * cost.agent_tokens
    requests[MODEL_PROVIDER[SIMULATOR]] += conversations * cost.simulator_calls
    tokens[MODEL_PROVIDER[SIMULATOR]] += conversations * cost.simulator_tokens
    if "AI reviewer" in setups:
        reviews = TEST_TASKS * k * cost.write_actions  # One review call per write action.
        requests[MODEL_PROVIDER[reviewer]] += reviews
        # shortcut: a review call is assumed as big as a mean agent call; measure it once the AI reviewer exists (#4).
        tokens[MODEL_PROVIDER[reviewer]] += reviews * cost.agent_tokens / max(cost.agent_calls, 1)
    days = {}
    for provider, provider_requests in requests.items():
        per_day_requests, per_day_tokens = DAILY_QUOTAS[provider]
        days[provider] = max(
            provider_requests / per_day_requests if per_day_requests else 0.0,
            tokens[provider] / per_day_tokens if per_day_tokens else 0.0,
        )
    return days


def cheapest_reviewer(
    agent: str, cost: ConversationCost, k: int, setups: list[str], candidates: list[str]
) -> tuple[str, dict[str, float]]:
    """The AI reviewer candidate whose plan needs the fewest days, and those days per provider."""
    options = {model: provider_days(agent, model, cost, k, setups) for model in candidates}
    reviewer = min(options, key=lambda model: max(options[model].values()))
    return reviewer, options[reviewer]


def days_text(days: dict[str, float]) -> str:
    return ", ".join(f"{provider} {needed:.2f}" for provider, needed in days.items())


def decide(agent: str, cost: ConversationCost, candidates: list[str]) -> Decision:
    """The first plan in PLANS that fits; for each plan the AI reviewer is the candidate that needs the fewest days."""
    for k, setups in PLANS:
        reviewer, days = cheapest_reviewer(agent, cost, k, setups, candidates)
        decision = Decision(go=max(days.values()) <= QUOTA_DAYS, k=k, setups=setups, reviewer=reviewer, days=days)
        if decision.go:
            return decision
    return decision


def reliability(reports: list[TaskReport]) -> float:
    """Share of agent turns with a tool call whose every call ran without an error (a lower bound, see TaskReport)."""
    turns = sum(r.tool_call_turns for r in reports)
    return sum(r.tool_call_turns_ok for r in reports) / turns if turns else 0.0


def choose_agent(reports: dict[str, list[TaskReport]]) -> str | None:
    """Among candidates that finished every task and call tools reliably: the highest total score, then the one
    whose full plan needs the fewest days. None if no candidate qualifies (the pass condition fails: replan)."""
    qualified = [
        model
        for model, runs in reports.items()
        if reliability(runs) >= RELIABLE_SHARE and all(r.error is None for r in runs)
    ]
    if not qualified:
        return None

    def rank(model: str) -> tuple[float, float]:
        full = decide(model, conversation_cost(reports[model]), list(reports))
        return sum(r.reward or 0.0 for r in reports[model]), -max(full.days.values())

    return max(qualified, key=rank)


def print_report(reports: dict[str, list[TaskReport]]) -> None:
    print(
        f"{'agent model':<24}{'task':>5}{'score':>6}{'calls a/s':>10}{'agent tok in/out':>18}{'sim tok in/out':>16}"
        f"{'429':>5}{'503':>5}{'bad tool':>9}{'tool ok':>9}{'writes':>7}{'cached':>7}{'secs':>7}  end"
    )
    for model, runs in reports.items():
        for r in runs:
            score = "-" if r.reward is None else f"{r.reward:.0f}"
            end = r.termination + (f" ({r.error})" if r.error else "")
            print(
                f"{model:<24}{r.task_id:>5}{score:>6}{f'{r.agent_calls}/{r.simulator_calls}':>10}"
                f"{f'{r.agent_input_tokens}/{r.agent_output_tokens}':>18}"
                f"{f'{r.simulator_input_tokens}/{r.simulator_output_tokens}':>16}"
                f"{r.rate_limit_retries:>5}{r.overloaded_retries:>5}{r.malformed_tool_calls:>9}"
                f"{f'{r.tool_call_turns_ok}/{r.tool_call_turns}':>9}{r.write_actions:>7}{r.cached_calls:>7}"
                f"{r.wall_seconds:>7.0f}  {end}"
            )
    print("\nTool-call reliability (turns whose tool calls ran without an error; tool refusals count as errors):")
    for model, runs in reports.items():
        print(f"  {model}: {reliability(runs):.0%}")

    print(f"\nFull eval projection ({TEST_TASKS} test tasks x k x setups; days of free quota per provider):")
    for model, runs in reports.items():
        cost = conversation_cost(runs)
        print(
            f"  {model}: per conversation {cost.agent_calls:.1f} agent calls ({cost.agent_tokens:,.0f} tokens),"
            f" {cost.simulator_calls:.1f} simulator calls ({cost.simulator_tokens:,.0f} tokens),"
            f" {cost.write_actions:.1f} write actions"
        )
        for k, setups in PLANS:
            reviewer, days = cheapest_reviewer(model, cost, k, setups, list(reports))
            print(f"    k={k}, {len(setups)} setups, AI reviewer {reviewer}: {days_text(days)}")
    print("  NIM publishes no daily cap, so the simulator's days show 0: a real 429 is the only check.")
    print("  Not counted: setups share cached calls until their first review differs, so the real need is lower.")

    agent = choose_agent(reports)
    if agent is None:
        print(f"\nNO GO: no candidate finished its tasks with tool calls >= {RELIABLE_SHARE:.0%} reliable. Replan.")
        return
    decision = decide(agent, conversation_cost(reports[agent]), list(reports))
    verdict = "GO" if decision.go else "NO GO even after the cuts: replan"
    print(f"\nAgent model: {agent}. AI reviewer model: {decision.reviewer}.")
    print(f"{verdict}: k={decision.k}, setups: {', '.join(decision.setups)}; days needed: {days_text(decision.days)}")


def main() -> None:
    reports: dict[str, list[TaskReport]] = {}
    try:
        for model in CANDIDATES:
            simulations = run_practice_tasks(model, split="train", task_ids=PILOT_TASKS)
            reports[model] = [task_report(model, simulation) for simulation in simulations]
    except RunPaused as error:
        print(error)
        raise SystemExit(1) from error
    print_report(reports)


if __name__ == "__main__":
    main()
