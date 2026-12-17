"""Exports recorded conversations for the website's Trace replay (ticket #9): one slim JSON file per conversation in
web/data/traces/, plus index.json listing them all and the featured ones.

    uv run python -m gatekeeper.export_traces
    uv run python -m gatekeeper.export_traces --practice

The first exports the final run and refuses unless all 4 setups are complete (20 test tasks x k=3). The second
exports practice runs so the site can be built before the final run ends; it marks them practice and also writes
web/data/practice-results.json, result rows from the practice records. The site shows practice data only under a
PRACTICE DATA banner, and a build without GATEKEEPER_PRACTICE=1 refuses it.
"""

import argparse
import json
from pathlib import Path
from typing import Any

from gatekeeper.agent import ReviewSetup
from gatekeeper.eval import RUNS_DIR
from gatekeeper.final import SETUPS, TEST_TASKS, SetupResult, setup_result
from gatekeeper.metrics import TrialRecord, metrics, pass_hat_ci, read_records

WEB_DATA = Path(__file__).resolve().parents[2] / "web" / "data"
RESULT_CUT = 2000  # Characters of a tool result kept: enough to read it, and keeps 240 files near 2 MB.
# Practice runs per setup. Only the "traced" ones kept their conversations, so the other two give result rows only.
PRACTICE_RUNS: dict[ReviewSetup, str] = {
    "no human": "no-human-practice-traced",
    "review only money actions": "money-practice",
    "review every write action": "review-all-practice-traced",
    "AI reviewer": "ai-practice",
}


def slim(conversation: dict[str, Any]) -> list[dict[str, Any]]:
    """tau2's messages cut down to what the replay shows: who spoke, the text, tool calls, reviews and blocks."""
    steps = []
    for message in conversation["messages"]:
        step: dict[str, Any] = {"role": message["role"], "text": (message.get("content") or "")[:RESULT_CUT]}
        if message.get("tool_calls"):
            step["tool_calls"] = [
                {"id": call["id"], "name": call["name"], "arguments": call["arguments"]}
                for call in message["tool_calls"]
            ]
        raw = message.get("raw_data")
        if isinstance(raw, dict) and raw.get("reviews"):
            step["reviews"] = [
                {"action": {key: review["action"][key] for key in ("id", "name", "arguments")}}
                | {"decision": review["decision"], "by": review["by"]}
                for review in raw["reviews"]
            ]
        if isinstance(raw, dict) and raw.get("blocked"):
            step["blocked"] = raw["blocked"]
        if message["role"] == "tool":
            step["id"] = message["id"]  # The call it answers: the replay folds the result under that call.
            step["error"] = message["error"]
        steps.append(step)
    return steps


def kinds(record: TrialRecord) -> list[str]:
    """The kinds of human moment a conversation is an example of; the replay features the first of each kind."""
    mistakes = set(record.mistakes)
    denied = {review.action.id for review in record.reviews if review.decision == "deny"}
    found = []
    if mistakes & denied:
        found.append("a review stopped a mistake")
    if mistakes & {action.id for action in record.actions_run}:
        found.append("a mistake was let through")
    if denied - mistakes:
        found.append("a correct action was denied")
    if any(review.decision == "escalate" for review in record.reviews):
        found.append("the AI reviewer asked the human")
    return found


def trace_id(setup: ReviewSetup, record: TrialRecord) -> str:
    return f"{setup.replace(' ', '-')}-{record.task_id}-{record.trial}"


def export(runs: dict[ReviewSetup, str], runs_dir: Path, out_dir: Path, practice: bool) -> None:
    """Writes the traces of every run that kept its conversations, and the index, replacing earlier exports."""
    traces_dir = out_dir / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)
    for old in traces_dir.glob("*.json"):
        old.unlink()  # Generated files only: the measured data stays in data/runs.
    index: dict[str, Any] = {"practice": practice, "featured": [], "traces": []}
    for setup, run in runs.items():
        conversations_path = runs_dir / f"{run}.conversations.jsonl"
        if not conversations_path.exists():
            if not practice:
                raise ValueError(f"{run}: no conversations file, so its traces cannot be exported")
            continue
        records = read_records(runs_dir / f"{run}.jsonl")
        sealed = {record.task_id for record in records} & TEST_TASKS
        if practice and sealed:
            raise ValueError(f"{run}: practice traces would publish test tasks {sorted(sealed, key=int)}")
        conversations = [json.loads(line) for line in conversations_path.read_text(encoding="utf-8").splitlines()]
        for record, conversation in zip(records, conversations, strict=True):
            # save() writes both files in the same order; check it rather than trust it.
            if (conversation["task_id"], conversation["trial"]) != (record.task_id, record.trial):
                raise ValueError(f"{run}: records and conversations are out of step at task {record.task_id}")
            steps = slim(conversation)
            summary = {
                "id": trace_id(setup, record),
                "setup": setup,
                "task_id": record.task_id,
                "trial": record.trial,
                "reward": record.reward,
                "human_moments": sum(review["by"] == "human" for step in steps for review in step.get("reviews", [])),
            }
            index["traces"].append(summary)
            trace = summary | {"practice": practice, "steps": steps}
            (traces_dir / f"{summary['id']}.json").write_text(json.dumps(trace), encoding="utf-8", newline="\n")
            for kind in kinds(record):
                if kind not in {featured["kind"] for featured in index["featured"]}:
                    index["featured"].append({"kind": kind, "id": summary["id"]})
    (traces_dir / "index.json").write_text(json.dumps(index, indent=1), encoding="utf-8", newline="\n")


def practice_result(setup: ReviewSetup, records: list[TrialRecord]) -> SetupResult:
    """A result row like final.setup_result's, without its 20 tasks x k=3 check, which practice runs never meet."""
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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--practice", action="store_true", help="export practice runs, marked practice")
    args = parser.parse_args()

    if args.practice:
        rows = [practice_result(setup, read_records(RUNS_DIR / f"{run}.jsonl")) for setup, run in PRACTICE_RUNS.items()]
        export(PRACTICE_RUNS, RUNS_DIR, WEB_DATA, practice=True)
        (WEB_DATA / "practice-results.json").write_text(
            json.dumps([row.model_dump() for row in rows], indent=1), encoding="utf-8", newline="\n"
        )
    else:
        runs: dict[ReviewSetup, str] = {setup: "final-" + setup.replace(" ", "-") for setup in SETUPS}
        for setup, run in runs.items():
            setup_result(setup, read_records(RUNS_DIR / f"{run}.jsonl"))  # Raises unless 20 tasks x k=3.
        export(runs, RUNS_DIR, WEB_DATA, practice=False)
    index = json.loads((WEB_DATA / "traces" / "index.json").read_text(encoding="utf-8"))
    print(f"{len(index['traces'])} traces and {len(index['featured'])} featured written to {WEB_DATA / 'traces'}")


if __name__ == "__main__":
    main()
