"""Tests for the metrics seam (spec #1): a pure function from trial records, checked on hand-built records."""

import pytest

from gatekeeper.metrics import TrialRecord, metrics


def record(task_id: str, trial: int, reward: float | None) -> TrialRecord:
    return TrialRecord(
        task_id=task_id,
        trial=trial,
        seed=trial,
        setup="no human",
        agent_model="agent",
        simulator_model="simulator",
        actions_proposed=[],
        reviews=[],
        actions_run=[],
        tool_errors=0,
        reward=reward,
        termination="user_stop",
        error=None,
        agent_input_tokens=100,
        agent_output_tokens=10,
        simulator_input_tokens=50,
        simulator_output_tokens=5,
        model_calls=4,
        cached_calls=0,
        cost_usd=0.0,
        seconds=60.0,
    )


def test_pass_k_counts_only_tasks_correct_in_all_k_trials() -> None:
    records = [
        *(record("1", trial, 1.0) for trial in range(3)),  # Correct in all 3 trials.
        record("2", 0, 1.0),
        record("2", 1, 1.0),
        record("2", 2, 0.0),  # Correct in 2 of 3.
        record("3", 0, None),  # Never finished: a failure.
        record("3", 1, 0.0),
        record("3", 2, 1.0),
    ]

    result = metrics(records)

    assert (result.tasks, result.k, result.conversations) == (3, 3, 9)
    assert result.pass_k == pytest.approx(1 / 3)
    assert result.pass_1 == pytest.approx((3 / 3 + 2 / 3 + 1 / 3) / 3)
    assert result.tokens_per_conversation == 165
    assert result.seconds_per_conversation == 60
