"""The final measured run (ticket #6): the 20 test tasks x k=3 under each of the 4 review setups, then one result
row per setup to Supabase, where the website reads it:

    uv run python -m gatekeeper.final

It refuses to start if a test task appears in any earlier run's files (E1). A busy NIM (503/504, or 429s after
every retry) waits 10 minutes and resumes from the cache; a daily quota stops it, and the same command run again
later continues. A setup's records go to data/runs/final-<setup>.jsonl once it has finished, and a finished setup
never runs again, so a re-run after the last one makes no model calls and only rewrites the result rows.
To leave it unattended, scripts/run_final.ps1 restarts it after a daily quota and shows a Windows notification
when it finishes or fails.
"""

import json
import os
import time
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql
from tau2.data_model.simulation import SimulationRun, TerminationReason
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
INFRA_TRIES = 3  # Runs of a setup that may end with infrastructure errors before the command gives up.
QUOTA_EXIT = 3  # Exit code of a daily-quota stop, so scripts/run_final.ps1 knows to wait and start again.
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
    # shortcut: a test-split eval stopped before it saved leaves only cache rows, which hold no task id, so this
    # cannot see it; fine while eval --split test has never been run, add a run log if it ever is.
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
    """All test tasks x K under one setup. Each restart after a busy wait replays the finished part from the cache.
    A conversation that tau2 ended with an infrastructure error (a timeout, a dropped connection) is a failure of
    the network, not of the agent: it is retried, and after INFRA_TRIES the command stops rather than save it."""
    infra_tries = 0
    # shortcut: a NIM outage that never ends loops here forever; stop it with Ctrl+C, the cache keeps the work.
    while True:
        try:
            simulations = run_trials(AGENT, setup, "test", sorted(TEST_TASKS, key=int), K)
        except RunPaused as error:
            if isinstance(error.__cause__, DailyQuotaUsed):
                print(error)
                raise SystemExit(QUOTA_EXIT) from error
            print(f"{error.__cause__!r}\nProvider busy: waiting {BUSY_WAIT_SECONDS // 60} min, then resuming.")
            time.sleep(BUSY_WAIT_SECONDS)
            continue
        broken = [s for s in simulations if s.termination_reason == TerminationReason.INFRASTRUCTURE_ERROR]
        if not broken:
            return simulations
        infra_tries += 1
        errors = sorted({(s.info or {}).get("error_type", "?") for s in broken})
        if infra_tries == INFRA_TRIES:
            raise SystemExit(
                f"{len(broken)} conversations still end in {errors} after {INFRA_TRIES} tries; nothing saved."
            )
        print(f"{len(broken)} conversations ended in {errors}: waiting {BUSY_WAIT_SECONDS // 60} min, then retrying.")
        time.sleep(BUSY_WAIT_SECONDS)


def setup_result(setup: ReviewSetup, records: list[TrialRecord]) -> SetupResult:
    measured = metrics(records)
    # metrics() takes k from the fewest trials any task has: a short file would publish pass^2 as the headline.
    if (measured.tasks, measured.k, measured.conversations) != (len(TEST_TASKS), K, len(TEST_TASKS) * K):
        raise ValueError(f"{setup}: {measured.tasks} tasks x k={measured.k}, expected {len(TEST_TASKS)} x k={K}")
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
    # Built from the model's fields, so the column list cannot drift from SetupResult; psycopg quotes every name.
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
