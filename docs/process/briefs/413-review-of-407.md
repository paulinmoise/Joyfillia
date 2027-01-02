# 413: review of 407 (only the Agent at work on a Task writes in its folder)

**Verdict so far, 2 January 2027, part 1 (reading only, nothing run): no blocker. Merge only after part 2, with F1 mended and a ruling on F2.** Read at `27699ffae71` against `842d2487c6a`. Everything below is **read**, none proven. The builder has run nothing either.

## Findings
- **F1, should-fix, small: saying "done" still follows a folder that became a link.** `board.py:328` asks `is_one`, not `task_folders.still_own`. Steps: while Task A runs, its emptied folder becomes a junction to Task B's (a program at Low); `guard.py:1032` lets `kanban_complete` through; the name `report.md` is taken from B's folder and offered as A's file. Should: a folder that is a link gives no file.
- **F2, for a ruling: a Task that reads an earlier Task's file by code is refused.** `own_places.py:2598`, `:3095`. Steps: Task 2 runs `python -c "print(open('../1-Report/data.csv').read())"` (also `node -e`). Against the brief's "no new refusal for an Agent reading there"; the Report names it as open. `cat`, or a script given the path, goes.
- **N1** `own_places.py:1244`: `task_verdict` returns only `told`. A second reading that runs out of time (`NOT_CHECKED`) lets the call go, against `guard.py:1032`'s "a check that fails refuses". The Report states it. Cheap to close.
- **N2** a project folder called `missions` or `mission-3` behind an unset variable gets the Mission's words, for every Agent: `mkdir -p "$OUT/missions"`. Ruled; this is the cost.
- **N3** `own_places.py:1557`: `by_line` also lifts the floor for the fields that move the work (`tool_lines.py:191`, `:204`, `:249`, whose note says the floor judges them). Later calls are judged from the new place, so it gives no more than `cd`.
- **N4** a folder copied into a folder above `Missions` is newly refused, also standing in it (`own_places.py:2825`): `cp -r photos ~`. On a key at Low it would fail anyway (the home folder is not labelled), so mostly the words change, and they speak of a Mission.
- **N5** the link sentence met mid-run says "the Task was not started and nothing was written", which is then untrue (`task_folders.py:43`).

## The six questions, by reading
1. **Another Task's file changed: no direct road found.** `write_file`, `patch`, the command forms, climbs, links, spellings, `Mission-5-2` beside `Mission-5`, conversations, after "Accepted". Every write field of a tool line is still judged; a connector's tool is refused even to read. What is not held is under 4.
2. **A Task kept from its work:** none found but F2. Its own folder is left out by every spelling; a put-back folder and a second round are the record's own path; a reviewer's named file goes.
3. **No Mission:** N2 and N4 only. Listing the home, backing it up (the source is only read), `git add`, `commit` and `status` in it go.
4. **Goes through in silence** (ruled, or stated by the Report): `rm -rf "$(ls -d ../2-*)"`; `cd "$(dirname "$PWD")" && rm -rf 2-*`; code, `sed` or `sqlite3` that climbs to the Mission's folder (`python -c "shutil.rmtree('..')"` takes earlier Tasks' files); a script run by name writes wherever its code says.
5. **The link:** a race between the look and the write gives nothing beyond Low, since Windows refuses a Low junction to a Medium folder (408, proven). A gone folder is no link; a folder made before 406 is left alone.
6. **Cost:** a second whole reading with its own clock. A raise refuses; I found no path to a lasting raise. Not measured.

## For part 2
- F1 on a real junction; F2; N4.
- `for f in ../2-Prices/*; do rm "$f"; done` (no new test has it; I expect the bash filling to refuse it, not sure); `ls ../2-Prices/* | xargs rm`; `find ../2-Prices -delete`.
- The new tests, red on the old code; then each link check and `by_line` broken once.

**Not checked:** any run, `ruff`, the real app, a conversation on the plan's program, what the Mission's page shows for a linked folder. This review is by another model than the builder.
