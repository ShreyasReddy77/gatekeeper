"""The final measured run (ticket #6): the 20 test tasks x k=3 under each of the 4 review setups, then one result
row per setup to Supabase, where the website reads it:

    uv run python -m gatekeeper.final

It refuses to start if a test task appears in any earlier run's files (E1). A busy NIM (503/504, or 429s after
every retry) waits 10 minutes and resumes from the cache; a daily quota stops it, and the same command run again
later continues. A setup's records go to data/runs/final-<setup>.jsonl once it has finished, and a finished setup
never runs again, so a re-run after the last one makes no model calls and only rewrites the result rows.
"""

import json
import os
import time
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql
from tau2.data_model.simulation import SimulationRun
from tau2.domains.airline.environment import get_tasks_split

from gatekeeper.agent import ReviewSetup
from gatekeeper.bridge import RunPaused
from gatekeeper.eval import AGENT, RUNS_DIR, run_trials, save
from gatekeeper.llm import DailyQuotaUsed
from gatekeeper.metrics import Metrics, TrialRecord, metrics, pass_hat_ci, print_metrics, read_records

TEST_TASKS = set(get_tasks_split()["test"])
K = 3  # G14: the headline is pass^3.
# No human first (E6); each later setup replays its cached calls up to the first action it treats differently.
SETUPS: list[ReviewSetup] = ["no human", "review only money actions", "review every write action", "AI reviewer"]
BUSY_WAIT_SECONDS = 600
RESULTS_SQL = Path(__file__).resolve().parents[2] / "sql" / "results.sql"


class SetupResult(Metrics):
    """One row of Supabase's setup_results: a setup's metrics, with a 95% confidence interval for pass^1 and pass^k."""

    setup: ReviewSetup
    pass_1_low: float
    pass_1_high: float
    pass_k_low: float
    pass_k_high: float


def used_test_tasks(runs_dir: Path) -> dict[str, list[str]]:
    """Test tasks found in the files of runs made before the final run, by file name. The final run's own files
    (final-*) are skipped, so a resumed final run passes."""
    used = {}
    for path in sorted(runs_dir.glob("*.jsonl")):
        if path.name.startswith("final-"):
            continue
        # Records and conversations files both carry task_id on every line.
        task_ids = {json.loads(line)["task_id"] for line in path.read_text(encoding="utf-8").splitlines()}
        if task_ids & TEST_TASKS:
            used[path.name] = sorted(task_ids & TEST_TASKS, key=int)
    return used


def run_until_done(setup: ReviewSetup) -> list[SimulationRun]:
    """All test tasks x K under one setup. Each restart after a busy wait replays the finished part from the cache."""
    while True:
        try:
            return run_trials(AGENT, setup, "test", sorted(TEST_TASKS, key=int), K)
        except RunPaused as error:
            if isinstance(error.__cause__, DailyQuotaUsed):
                print(error)
                raise SystemExit(1) from error
            print(f"{error.__cause__!r}\nProvider busy: waiting {BUSY_WAIT_SECONDS // 60} min, then resuming.")
            time.sleep(BUSY_WAIT_SECONDS)


def setup_result(setup: ReviewSetup, records: list[TrialRecord]) -> SetupResult:
    measured = metrics(records)
    pass_1_low, pass_1_high = pass_hat_ci(records, 1)
    pass_k_low, pass_k_high = pass_hat_ci(records, measured.k)
    return SetupResult(
        **measured.model_dump(),
        setup=setup,
        pass_1_low=pass_1_low,
        pass_1_high=pass_1_high,
        pass_k_low=pass_k_low,
        pass_k_high=pass_k_high,
    )


def publish(results: list[SetupResult]) -> None:
    """Creates the result table and its read-only policy if missing, then writes one row per setup, replacing the
    setup's old row, so publishing again is safe."""
    columns = list(SetupResult.model_fields)
    upsert = sql.SQL("INSERT INTO setup_results ({}) VALUES ({}) ON CONFLICT (setup) DO UPDATE SET {}").format(
        sql.SQL(", ").join(map(sql.Identifier, columns)),
        sql.SQL(", ").join(map(sql.Placeholder, columns)),
        sql.SQL(", ").join(sql.SQL("{0} = EXCLUDED.{0}").format(sql.Identifier(column)) for column in columns),
    )
    with psycopg.connect(os.environ["SUPABASE_DB_URL"], connect_timeout=10) as db:
        db.execute(RESULTS_SQL.read_text(encoding="utf-8"))
        db.cursor().executemany(upsert, [result.model_dump() for result in results])


def main() -> None:
    load_dotenv(override=True)  # .env wins over stale shell variables
    used = used_test_tasks(RUNS_DIR)
    if used:
        raise SystemExit(f"Test tasks were used before the final run (E1), so it would not be a clean test: {used}")
    results = []
    for setup in SETUPS:
        run = "final-" + setup.replace(" ", "-")
        if not (RUNS_DIR / f"{run}.jsonl").exists():
            save(run, run_until_done(setup), setup)
        records = read_records(RUNS_DIR / f"{run}.jsonl")
        made = sum(record.model_calls - record.cached_calls for record in records)
        print(f"\n{setup} ({run}.jsonl, {made} model calls made when it ran)")
        results.append(setup_result(setup, records))
        print_metrics(results[-1])
    publish(results)
    print(f"\n{len(results)} rows written to Supabase setup_results.")


if __name__ == "__main__":
    main()
