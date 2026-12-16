"""Tests for the trace export: human moments joined to their step, long tool results cut, featured conversations
chosen by rule, and the export refusing an incomplete run, a missing conversations file or test tasks in
practice traces. Files are hand-written to tmp_path."""

import json
from pathlib import Path
from typing import Any

import pytest
from test_metrics import action, ai, human, record

from gatekeeper import export_traces
from gatekeeper.export_traces import RESULT_CUT, export
from gatekeeper.final import SETUPS, TEST_TASKS
from gatekeeper.metrics import TrialRecord


def conversation(task_id: str, trial: int, reviews: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "task_id": task_id,
        "trial": trial,
        "messages": [
            {"role": "user", "content": "Please add 2 bags.", "raw_data": {"cached": True}},
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [{"id": "b1", "name": "update_reservation_baggages", "arguments": {"total": 2}}],
                "raw_data": {"reviews": reviews, "blocked": []},
            },
            {"role": "tool", "id": "b1", "content": "x" * (RESULT_CUT + 500), "error": False},
        ],
    }


def write_run(runs_dir: Path, run: str, records: list[TrialRecord], conversations: list[dict[str, Any]]) -> None:
    (runs_dir / f"{run}.jsonl").write_text("".join(r.model_dump_json() + "\n" for r in records), encoding="utf-8")
    (runs_dir / f"{run}.conversations.jsonl").write_text(
        "".join(json.dumps(c) + "\n" for c in conversations), encoding="utf-8"
    )


def test_a_human_review_lands_on_its_step_and_counts_as_a_human_moment(tmp_path: Path) -> None:
    review = human("b1", "approve").model_dump(mode="json")
    write_run(tmp_path, "run", [record("12", 0, 1.0)], [conversation("12", 0, [review])])

    export({"review every write action": "run"}, tmp_path, tmp_path / "web", practice=True)

    trace = json.loads((tmp_path / "web" / "traces" / "review-every-write-action-12-0.json").read_text("utf-8"))
    assert trace["steps"][1]["reviews"] == [
        {
            "action": {"id": "b1", "name": "cancel_reservation", "arguments": {"reservation_id": "b1"}},
            "decision": "approve",
            "by": "human",
        }
    ]
    assert trace["human_moments"] == 1
    assert trace["practice"] is True
    assert len(trace["steps"][2]["text"]) == RESULT_CUT
    assert trace["steps"][2]["id"] == "b1"


def test_featured_takes_the_first_conversation_of_each_kind(tmp_path: Path) -> None:
    stopped = record("12", 0, 1.0)
    stopped.mistakes, stopped.reviews = ["m1"], [human("m1", "deny")]
    escalated = record("12", 1, 1.0)
    escalated.reviews = [ai("b1", "escalate"), human("b1", "approve")]
    stopped_again = record("15", 0, 1.0)
    stopped_again.mistakes, stopped_again.reviews = ["m2"], [human("m2", "deny")]
    let_through = record("17", 0, 0.0)
    let_through.mistakes, let_through.actions_run = ["m3"], [action("m3")]
    records = [stopped, escalated, stopped_again, let_through]
    write_run(tmp_path, "run", records, [conversation(r.task_id, r.trial, []) for r in records])

    export({"AI reviewer": "run"}, tmp_path, tmp_path / "web", practice=False)

    index = json.loads((tmp_path / "web" / "traces" / "index.json").read_text("utf-8"))
    assert index["featured"] == [
        {"kind": "a review stopped a mistake", "id": "AI-reviewer-12-0"},
        {"kind": "the AI reviewer asked the human", "id": "AI-reviewer-12-1"},
        {"kind": "a mistake was let through", "id": "AI-reviewer-17-0"},
    ]
    assert len(index["traces"]) == 4


def test_the_final_export_refuses_an_incomplete_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for setup in SETUPS:
        run = "final-" + setup.replace(" ", "-")
        write_run(tmp_path, run, [record("2", 0, 1.0)], [conversation("2", 0, [])])
    monkeypatch.setattr(export_traces, "RUNS_DIR", tmp_path)
    monkeypatch.setattr(export_traces, "WEB_DATA", tmp_path / "web")
    monkeypatch.setattr("sys.argv", ["export_traces"])

    with pytest.raises(ValueError, match="expected 20"):
        export_traces.main()
    assert not (tmp_path / "web").exists()


def test_the_final_export_refuses_a_run_without_its_conversations(tmp_path: Path) -> None:
    (tmp_path / "run.jsonl").write_text(record("12", 0, 1.0).model_dump_json(), encoding="utf-8")

    with pytest.raises(ValueError, match="no conversations file"):
        export({"no human": "run"}, tmp_path, tmp_path / "web", practice=False)


def test_the_practice_export_refuses_test_tasks(tmp_path: Path) -> None:
    task = min(TEST_TASKS, key=int)
    write_run(tmp_path, "run", [record(task, 0, 1.0)], [conversation(task, 0, [])])

    with pytest.raises(ValueError, match="test tasks"):
        export({"no human": "run"}, tmp_path, tmp_path / "web", practice=True)
