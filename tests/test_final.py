"""Tests for the final run: the seal on the test tasks (E1, records files hand-written to tmp_path), the retry of
infrastructure errors, and the results table matching SetupResult."""

import json
import re
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from tau2.data_model.simulation import TerminationReason

from gatekeeper import final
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


def conversation(reason: TerminationReason) -> SimpleNamespace:
    return SimpleNamespace(termination_reason=reason, info={"error_type": "APITimeoutError"})


def test_an_infrastructure_error_is_retried_not_saved(monkeypatch: pytest.MonkeyPatch) -> None:
    broken = [conversation(TerminationReason.USER_STOP), conversation(TerminationReason.INFRASTRUCTURE_ERROR)]
    fixed = [conversation(TerminationReason.USER_STOP), conversation(TerminationReason.USER_STOP)]
    runs = iter([broken, fixed])
    monkeypatch.setattr(final, "run_trials", lambda *args: next(runs))
    monkeypatch.setattr(time, "sleep", lambda seconds: None)

    assert final.run_until_done("no human") == fixed


def test_infrastructure_errors_that_persist_stop_the_command(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(final, "run_trials", lambda *args: [conversation(TerminationReason.INFRASTRUCTURE_ERROR)])
    monkeypatch.setattr(time, "sleep", lambda seconds: None)

    with pytest.raises(SystemExit, match="nothing saved"):
        final.run_until_done("no human")


def test_the_results_table_has_a_column_for_every_result_field() -> None:
    create = final.RESULTS_SQL.read_text(encoding="utf-8").split(");")[0]
    columns = re.findall(r"^  (\w+) ", create, flags=re.MULTILINE)

    assert sorted(columns) == sorted(final.SetupResult.model_fields)
