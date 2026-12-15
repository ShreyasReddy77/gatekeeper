"""Runs tasks x k trials under one review setup through tau2's runner and scorer, saves one trial record per
conversation and prints the metrics:

    uv run python -m gatekeeper.eval --run money-practice --setup "review only money actions" --split train --tasks 12 15 17 -k 3

A daily quota stops the run with a message; the same command run again replays the done calls from the cache and
continues. Records go to data/runs/<run>.jsonl once the whole run has finished, tau2's full conversations (messages
and scorer detail) to data/runs/<run>.conversations.jsonl, and an existing file is never overwritten (V8).
--trace sends the run to a local Phoenix as project <run>; start Phoenix first:

    uvx --from arize-phoenix phoenix serve
"""

import argparse
from pathlib import Path
from typing import get_args

from tau2 import TextRunConfig
from tau2.data_model.message import AssistantMessage, ToolMessage, UserMessage
from tau2.data_model.semantic_communication import CommunicateScorer, CommunicateScoring
from tau2.data_model.simulation import SimulationRun
from tau2.runner import get_tasks, run_tasks

from gatekeeper import tracing
from gatekeeper.agent import AGENT_NAME, ModelCall, Review, ReviewSetup
from gatekeeper.bridge import USER_NAME, RunPaused
from gatekeeper.llm import cost_usd
from gatekeeper.metrics import TrialRecord, metrics, print_metrics

AGENT = "moonshotai/kimi-k3.1-pro"  # G14: 2 of 3 practice tasks in the pilot, no daily cap.
SIMULATOR = "nvidia/nemotron-3.5-lightning-30b-a3b"
RUNS_DIR = Path(__file__).resolve().parents[2] / "data" / "runs"


def run_trials(agent_model: str, setup: ReviewSetup, split: str, task_ids: list[str], k: int) -> list[SimulationRun]:
    """k trials of each task, run and scored by tau2, with every model call going through the gateway."""
    config = TextRunConfig(
        domain="airline",
        task_split_name=split,
        task_ids=task_ids,
        agent=AGENT_NAME,
        llm_agent=agent_model,
        llm_args_agent={"review_setup": setup},
        user=USER_NAME,
        llm_user=SIMULATOR,
        num_trials=k,
        max_concurrency=1,  # One conversation at a time keeps the per-minute pacing simple.
        max_retries=0,  # A retried conversation spends quota silently; a failure is reported instead.
        # G18: tau2's default judges communicate_info with a paid OpenAI model; every train fact is a number, which
        # tau-bench's original substring rule checks exactly, for free and the same way every run.
        communicate_scoring=CommunicateScoring(scorer=CommunicateScorer.SUBSTRING),
    )
    tasks = get_tasks("airline", task_split_name=split, task_ids=task_ids)
    results = run_tasks(config, tasks, console_display=False)
    return sorted(results.simulations, key=lambda simulation: (int(simulation.task_id), simulation.trial))


def trial_record(simulation: SimulationRun, agent_model: str, setup: ReviewSetup) -> TrialRecord:
    # Agent turns carry their model calls (denied proposals included) in raw_data["agent_calls"], and AI reviews carry
    # their own; the simulator's messages are one call each. tau2's fixed greeting is not a model call, and tool
    # results have no raw_data at all.
    agent = [
        m
        for m in simulation.messages
        if isinstance(m, AssistantMessage) and isinstance(m.raw_data, dict) and "agent_calls" in m.raw_data
    ]
    simulator = [
        m
        for m in simulation.messages
        if isinstance(m, UserMessage) and isinstance(m.raw_data, dict) and "cached" in m.raw_data
    ]
    reviews = [Review.model_validate(review) for m in agent for review in m.raw_data["reviews"]]
    agent_calls = [ModelCall.model_validate(call) for m in agent for call in m.raw_data["agent_calls"]]
    reviewer_calls = [review.call for review in reviews if review.call]
    simulator_calls = [
        ModelCall(
            model=SIMULATOR,
            cached=m.raw_data["cached"],
            input_tokens=m.usage["prompt_tokens"],
            output_tokens=m.usage["completion_tokens"],
            latency_ms=m.raw_data["latency_ms"],
        )
        for m in simulator
    ]
    calls = agent_calls + reviewer_calls + simulator_calls
    tool_error = {m.id: m.error for m in simulation.messages if isinstance(m, ToolMessage)}
    actions = [action for m in agent for action in m.tool_calls or []]
    return TrialRecord(
        task_id=simulation.task_id,
        trial=simulation.trial,
        seed=simulation.seed,
        setup=setup,
        agent_model=agent_model,
        simulator_model=SIMULATOR,
        actions_proposed=[action for m in agent for action in m.raw_data["proposed"]],
        reviews=reviews,
        mistakes=[action_id for m in agent for action_id in m.raw_data["mistakes"]],
        blocked=[action_id for m in agent for action_id in m.raw_data["blocked"]],
        # An action with no tool result never ran: it was denied or the conversation stopped first.
        actions_run=[action for action in actions if action.id in tool_error],
        tool_errors=sum(tool_error.get(action.id) is True for action in actions),
        reward=simulation.reward_info.reward if simulation.reward_info else None,
        termination=simulation.termination_reason.value,
        error=(simulation.info or {}).get("error_type"),
        agent_input_tokens=sum(call.input_tokens for call in agent_calls),
        agent_output_tokens=sum(call.output_tokens for call in agent_calls),
        simulator_input_tokens=sum(call.input_tokens for call in simulator_calls),
        simulator_output_tokens=sum(call.output_tokens for call in simulator_calls),
        reviewer_input_tokens=sum(call.input_tokens for call in reviewer_calls),
        reviewer_output_tokens=sum(call.output_tokens for call in reviewer_calls),
        model_calls=len(calls),
        cached_calls=sum(call.cached for call in calls),
        cost_usd=sum(cost_usd(call.model, call.input_tokens, call.output_tokens) for call in calls),
        # Model time, not tau2's clock: a resumed run, or a setup replaying another's calls, would time the replayed
        # part at cache speed. Each call keeps its first latency instead (tool calls take milliseconds).
        seconds=sum(call.latency_ms for call in calls) / 1000,
    )


def save(run: str, simulations: list[SimulationRun], setup: ReviewSetup) -> list[TrialRecord]:
    """Writes the run's trial records and tau2's conversations to data/runs/, never over an existing file (V8)."""
    records = [trial_record(simulation, AGENT, setup) for simulation in simulations]
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    with (RUNS_DIR / f"{run}.jsonl").open("x", encoding="utf-8", newline="\n") as file:
        file.writelines(record.model_dump_json() + "\n" for record in records)
    with (RUNS_DIR / f"{run}.conversations.jsonl").open("x", encoding="utf-8", newline="\n") as file:
        file.writelines(simulation.model_dump_json() + "\n" for simulation in simulations)
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", required=True, help="name of the records file in data/runs/")
    parser.add_argument("--setup", required=True, choices=get_args(ReviewSetup))
    parser.add_argument("--split", required=True, choices=["train", "test"])  # E1: never a default.
    parser.add_argument("--tasks", required=True, nargs="+")
    parser.add_argument("-k", type=int, required=True)
    parser.add_argument("--trace", action="store_true", help="send traces to Phoenix at localhost:6006")
    args = parser.parse_args()

    path = RUNS_DIR / f"{args.run}.jsonl"
    conversations = RUNS_DIR / f"{args.run}.conversations.jsonl"
    for existing in (path, conversations):
        if existing.exists():
            raise SystemExit(f"{existing} exists; measured data is never overwritten (V8). Pick another --run name.")
    provider = tracing.start(args.run) if args.trace else None
    try:
        simulations = run_trials(AGENT, args.setup, args.split, args.tasks, args.k)
    except RunPaused as error:
        print(error)
        raise SystemExit(1) from error
    finally:
        if provider:
            provider.shutdown()  # Sends the last batch of spans.
    records = save(args.run, simulations, args.setup)

    print_metrics(metrics(records))
    made = sum(record.model_calls - record.cached_calls for record in records)
    print(f"model calls made: {made} (the rest replayed from the cache); records: {path}")


if __name__ == "__main__":
    main()
