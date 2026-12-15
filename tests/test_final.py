"""Tests for the final run's seal on the test tasks (E1): records files are hand-written to tmp_path."""

import json
from pathlib import Path

from gatekeeper.final import TEST_TASKS, used_test_tasks


def write_records(path: Path, task_ids: list[str]) -> None:
    path.write_text("".join(json.dumps({"task_id": task_id}) + "\n" for task_id in task_ids), encoding="utf-8")


def test_records_of_practice_tasks_only_pass_the_seal(tmp_path: Path) -> None:
    write_records(tmp_path / "no-human-practice.jsonl", ["12", "15", "17"])

    assert used_test_tasks(tmp_path) == {}


def test_a_test_task_in_an_earlier_records_file_breaks_the_seal(tmp_path: Path) -> None:
    write_records(tmp_path / "no-human-practice.jsonl", ["12", "2", "15"])

    assert used_test_tasks(tmp_path) == {"no-human-practice.jsonl": ["2"]}


def test_the_final_runs_own_records_do_not_break_the_seal(tmp_path: Path) -> None:
    write_records(tmp_path / "final-no-human.jsonl", sorted(TEST_TASKS))

    assert used_test_tasks(tmp_path) == {}
