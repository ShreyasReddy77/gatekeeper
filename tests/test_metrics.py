"""Tests for the metrics seam (spec #1): a pure function from trial records, checked on hand-built records."""

import pytest
from tau2.data_model.message import ToolCall

from gatekeeper.agent import Decision, ModelCall, Review
from gatekeeper.metrics import TrialRecord, metrics, pass_hat_ci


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
        mistakes=[],
        actions_run=[],
        tool_errors=0,
        reward=reward,
        termination="user_stop",
        error=None,
        agent_input_tokens=100,
        agent_output_tokens=10,
        simulator_input_tokens=50,
        simulator_output_tokens=5,
        reviewer_input_tokens=0,
        reviewer_output_tokens=0,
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


def action(action_id: str, reservation: str = "") -> ToolCall:
    return ToolCall(id=action_id, name="cancel_reservation", arguments={"reservation_id": reservation or action_id})


def human(action_id: str, decision: Decision) -> Review:
    return Review(action=action(action_id), decision=decision, by="human")


def ai(action_id: str, decision: Decision) -> Review:
    call = ModelCall(model="reviewer", cached=False, input_tokens=300, output_tokens=1)
    return Review(action=action(action_id), decision=decision, by="AI", call=call)


def test_human_load_mistakes_and_escalation_rate() -> None:
    # Conversation 1: mistake a is escalated, then denied by the human; b is approved by the AI and runs.
    one = record("1", 0, 1.0).model_copy(
        update={
            "reviews": [ai("a", "escalate"), human("a", "deny"), ai("b", "approve")],
            "actions_proposed": [action("a"), action("b")],
            "mistakes": ["a"],
            "actions_run": [action("b")],
        }
    )
    # Conversation 2: mistake c is approved by the AI and runs; mistake d is denied by the AI; e is escalated and
    # approved by the human.
    two = record("1", 1, 0.0).model_copy(
        update={
            "reviews": [ai("c", "approve"), ai("d", "deny"), ai("e", "escalate"), human("e", "approve")],
            "actions_proposed": [action("c"), action("d"), action("e")],
            "mistakes": ["c", "d"],
            "actions_run": [action("c"), action("e")],
        }
    )

    result = metrics([one, two])

    assert result.human_load == 1.0  # 2 human decisions over 2 conversations.
    assert (result.mistakes_stopped, result.mistakes_let_through) == (2, 1)  # a, d stopped; c ran.
    assert result.escalation_rate == pytest.approx(2 / 5)


def test_no_human_reviews_means_no_load_and_every_mistake_that_ran_let_through() -> None:
    ran = record("1", 0, 0.0).model_copy(
        update={"actions_proposed": [action("a")], "mistakes": ["a"], "actions_run": [action("a")]}
    )

    result = metrics([ran])

    assert (result.human_load, result.escalation_rate) == (0.0, 0.0)
    assert (result.mistakes_stopped, result.mistakes_let_through) == (0, 1)


def test_a_wrong_action_retried_after_denials_is_one_mistake() -> None:
    tries = [action(action_id, reservation="X") for action_id in ("a1", "a2", "a3")]
    denied = record("1", 0, 0.0).model_copy(
        update={
            "actions_proposed": tries,
            "reviews": [human(action_id, "deny") for action_id in ("a1", "a2", "a3")],
            "mistakes": ["a1", "a2", "a3"],
        }
    )

    result = metrics([denied])

    assert (result.mistakes_stopped, result.mistakes_let_through) == (1, 0)


def test_a_correct_action_the_ai_reviewer_denied_counts_once_however_often_it_was_denied() -> None:
    # c1 and c2 are the same correct action, denied twice by the AI; m is a mistake it denied, which is not counted.
    correct = [action(action_id, reservation="X") for action_id in ("c1", "c2")]
    denied = record("1", 0, 0.0).model_copy(
        update={
            "actions_proposed": [*correct, action("m")],
            "reviews": [ai("c1", "deny"), ai("c2", "deny"), ai("m", "deny")],
            "mistakes": ["m"],
        }
    )

    result = metrics([denied])

    assert (result.correct_actions_denied, result.mistakes_stopped) == (1, 1)


def test_a_mistake_the_policy_check_blocked_is_stopped_without_a_review() -> None:
    blocked = record("1", 0, 1.0).model_copy(
        update={"actions_proposed": [action("m"), action("c")], "mistakes": ["m"], "blocked": ["m", "c"]}
    )

    result = metrics([blocked])

    assert (result.human_load, result.mistakes_stopped, result.correct_actions_denied) == (0.0, 1, 1)


def test_the_95_percent_interval_is_one_to_one_when_every_trial_of_every_task_passes() -> None:
    records = [record(task, trial, 1.0) for task in ("1", "2") for trial in range(3)]

    assert pass_hat_ci(records, 3) == (1.0, 1.0)


def test_the_95_percent_interval_contains_the_measured_pass_k_and_is_wider_than_a_point() -> None:
    rewards: dict[str, list[float | None]] = {
        "1": [1.0, 1.0, 1.0],
        "2": [1.0, 0.0, 1.0],
        "3": [0.0, 0.0, None],
        "4": [1.0, 1.0, 1.0],
    }
    records = [record(task, trial, reward) for task, trials in rewards.items() for trial, reward in enumerate(trials)]
    measured = metrics(records)

    for k, point in ((1, measured.pass_1), (3, measured.pass_k)):
        low, high = pass_hat_ci(records, k)
        assert low < point < high
