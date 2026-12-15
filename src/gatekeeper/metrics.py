"""Trial records and the metrics computed from them. metrics() is a pure function of the records, so any run's
numbers can be recomputed offline from its records file (E5):

    uv run python -m gatekeeper.metrics data/runs/<run>.jsonl
"""

import sys
from collections import defaultdict
from pathlib import Path

from pydantic import BaseModel
from tau2.data_model.message import ToolCall
from tau2.metrics.agent_metrics import is_successful, pass_hat_k

from gatekeeper.agent import Review, ReviewSetup


class TrialRecord(BaseModel):
    """Everything one trial (one conversation) produced that a metric needs (spec #1, user story 26)."""

    task_id: str
    trial: int  # tau2's trial number, 0 to k-1.
    seed: int  # tau2's seed for this trial; the gateway's cache key holds it (E4).
    setup: ReviewSetup
    agent_model: str
    simulator_model: str
    actions_proposed: list[ToolCall]
    reviews: list[Review]  # One per approval asked, with the reviewer's decision.
    actions_run: list[ToolCall]  # Agent actions tau2 ran: each got a tool result.
    tool_errors: int  # Actions run whose tool result was an error, a tool's own refusal included.
    reward: float | None  # None when the conversation never finished (see error).
    termination: str
    error: str | None
    agent_input_tokens: int
    agent_output_tokens: int
    simulator_input_tokens: int
    simulator_output_tokens: int
    model_calls: int
    cached_calls: int
    cost_usd: float
    seconds: float


class Metrics(BaseModel):
    tasks: int
    k: int
    conversations: int
    pass_1: float
    pass_k: float
    tool_accuracy: float  # Share of actions run whose tool result was not an error.
    tokens_per_conversation: float  # Agent and simulator, input and output: what a free tier counts.
    cost_usd_per_conversation: float
    seconds_per_conversation: float


def metrics(records: list[TrialRecord]) -> Metrics:
    """pass^k is tau2's (and the leaderboard's): per task C(successes, k) / C(trials, k), averaged over tasks, with
    k = the fewest trials any task has. With k trials per task it counts only tasks correct in all k."""
    if not records:
        raise ValueError("no trial records: nothing to measure")
    successes: dict[str, list[bool]] = defaultdict(list)
    for record in records:
        # An unfinished conversation (reward None) counts as a failure, not as missing.
        successes[record.task_id].append(record.reward is not None and is_successful(record.reward))
    k = min(len(trials) for trials in successes.values())

    def pass_hat(k: int) -> float:
        total: float = sum(pass_hat_k(len(trials), sum(trials), k) for trials in successes.values())
        return total / len(successes)

    n = len(records)
    actions_run = sum(len(record.actions_run) for record in records)
    tool_errors = sum(record.tool_errors for record in records)
    return Metrics(
        tasks=len(successes),
        k=k,
        conversations=n,
        pass_1=pass_hat(1),
        pass_k=pass_hat(k),
        tool_accuracy=(actions_run - tool_errors) / actions_run if actions_run else 0.0,
        tokens_per_conversation=sum(
            r.agent_input_tokens + r.agent_output_tokens + r.simulator_input_tokens + r.simulator_output_tokens
            for r in records
        )
        / n,
        cost_usd_per_conversation=sum(r.cost_usd for r in records) / n,
        seconds_per_conversation=sum(r.seconds for r in records) / n,
    )


def read_records(path: Path) -> list[TrialRecord]:
    return [TrialRecord.model_validate_json(line) for line in path.read_text(encoding="utf-8").splitlines()]


def print_metrics(result: Metrics) -> None:
    print(f"{result.tasks} tasks x k={result.k} = {result.conversations} conversations")
    print(
        f"pass^1 {result.pass_1:.3f}   pass^{result.k} {result.pass_k:.3f}   tool accuracy {result.tool_accuracy:.1%}"
    )
    print(
        f"per conversation: {result.tokens_per_conversation:,.0f} tokens, ${result.cost_usd_per_conversation:.4f},"
        f" {result.seconds_per_conversation:.0f} s"
    )


if __name__ == "__main__":
    print_metrics(metrics(read_records(Path(sys.argv[1]))))
