"""The observer: reads the measures and speaks only when a rule trips.

Changes nothing and writes nothing. Each line it prints is a thing for the orchestrator
to look at, with the jobs it rests on; an empty output means nothing tripped. Standard
library only. Run from the repository root:

    python docs/process/improve/observe.py            # asks Cloudroom for threads not yet measured
    python docs/process/improve/observe.py --offline  # from runs.json as it stands

The rules, and why each is there, are in README.md beside this file.
"""
from __future__ import annotations

import json
import statistics
import sys

import measure

LAST = 20            # the newest finished builds, compared with all before them
FELL = 15            # points of "finished alone" lost before it is said
ROSE = 1.5           # times the earlier median cost before it is said
MANY = 4             # extra messages on one job before it is named (an approach and one send-back are 2)
WEAK = 1.5           # a part of the score whose mean is under this is named
ENOUGH = 5           # scored jobs before a part's mean is read
FIRST_SCORED = 314   # jobs before this were never scored (14 December 2026); older jobs are not named again


def _number(run: dict) -> int:
    digits = "".join(ch for ch in run["id"] if ch.isdigit())
    return int(digits) if digits else 0


def observe(runs: dict, first_scored: int = FIRST_SCORED) -> list[str]:
    done = sorted((r for r in runs.values() if r.get("measured") and r["outcome"] in measure.FINISHED), key=_number)
    builds = [r for r in done if r.get("kind") == "build"]
    new, old = builds[-LAST:], builds[:-LAST]
    said: list[str] = []
    if len(new) == LAST and len(old) >= LAST:
        alone = lambda rows: round(100 * sum(r["messages"] <= 1 for r in rows) / len(rows))
        if alone(old) - alone(new) >= FELL:
            said.append(f"Builds finished alone fell: {alone(old)}% before, {alone(new)}% in the last {LAST}. "
                        "Read the briefs of the jobs that took messages: a brief that leaves a question open costs one.")
        costs = lambda rows: [r["cost"] for r in rows if r.get("cost") is not None]
        if costs(new) and costs(old):
            before, now = statistics.median(costs(old)), statistics.median(costs(new))
            if before > 0 and now >= ROSE * before:
                said.append(f"The median cost of a build rose: {round(before, 1)} before, {round(now, 1)} in the last "
                            f"{LAST} (list price). Check the model and effort chosen for them on the board.")
    many = [f"{r['id']} ({r['messages'] - 1})" for r in new if r["messages"] - 1 >= MANY and _number(r) >= first_scored]
    if many:
        said.append(f"Jobs that took {MANY} or more extra messages: {', '.join(many)}. "
                    "At the second time the same thing is sent back, the orchestrator steps in (rule 2).")
    recent = [r for r in done if _number(r) >= first_scored]
    unscored = [r["id"] for r in recent if not r.get("score")]
    if unscored:
        said.append(f"Finished without a Score line: {', '.join(unscored)}. Verification ends with one (README, the scorer).")
    scored = [r["score"] for r in recent if r.get("score")]
    if len(scored) >= ENOUGH:
        for part in measure.SCORE_PARTS:
            # Proof is read over builds only: a review or a report gets 1 by its nature (reading of 14 December 2026).
            read = [r["score"] for r in recent if r.get("score") and (part != "proof" or r.get("kind") == "build")]
            if len(read) < ENOUGH:
                continue
            mean = statistics.mean(s.get(part, 0) for s in read)
            if mean < WEAK:
                said.append(f"The part '{part}' of the score is weak: {round(mean, 1)} of 2 over {len(read)} jobs.")
    return said


def main(argv: list[str]) -> int:
    old = json.loads(measure.RUNS.read_text(encoding="utf-8")) if measure.RUNS.is_file() else {}
    jobs = measure.parse_board(measure.BOARD.read_text(encoding="utf-8"))
    runs = measure.collect(jobs, old, fetch=None if "--offline" in argv else measure.fetch_log)
    for line in observe(runs):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
