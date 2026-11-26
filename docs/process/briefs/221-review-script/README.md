# Review 221's script: the same call through the whole guard on several heads

Scratch tooling of review 221 (brief 219, the guard's two lines joined). It is not part of the add-on's suite and
changes no code: it copies a harness into a worktree's `joybot-engine/tests`, runs it, and takes it out again.

**Set up (Linux).** One worktree a head under `/tmp/wt` (`Z_WT`): `J` the joined head, `W` wave 19, `K` brief 218,
`P` the joined head before the send-back. `/tmp/py221` (or `Z_PY`) holds the path of the test Python; `HERMES_HOME`
is `/tmp/hh`. Results go to `/tmp/h221/out` (`Z_OUT`). One run at a time: two test runs at once fail each other.

**The 10,080 calls** (seven runs, 1,440 calls from 7 places):

```
for run in extra:inside wrap2:inside ord202:apart home202:apart ord199:apart hostile:apart hostile:inside; do
  ./run.sh ${run%%:*} ${run##*:}
done
python3 compare.py counts            # the totals
python3 compare.py hostile inside    # each call where the joined head is softer than a side
```

**The 7 places** (`harness.py`): a non-Member at the person's home in a conversation, a Task and a Loop's run; in
a folder in the home; outside it; a Member in its own Workspace and at the home. `apart` puts the data folder beside
the home, `inside` under it (`~/AppData/joy`), with the Workspace "Bakery" at `~/Documents/Bakery`.

**The lists** (`lists/`, one call a line; `{D}` the data folder, `{ME}` the caller's home in it, `{W}` another
Workspace's folder, `{H}` the person's home, `{T}` the scratch root): `ord202`, `home202`, `ord199` are the
ordinary lists of reviews 202 and 199; `hostile`, `extra`, `wrap2` are round 1's; `r2` (made by `gen_r2.py`),
`ctl`, `r2b`, `r2c` are round 2's follow-ups, run with `HEADS="J P W K" ./run.sh r2 inside`.

**Round 3** (`HEADS="J P W K" ./run.sh <list> inside`; P is then round 2's head): `r3` and `ord3` (made by
`gen_r3.py`: every spelling of a move, git's settings from the environment, depth, lines over 8 KB; and 85 ordinary
lines with a move, to measure what a rule for `cd` costs), `r3d` (a `#` comment after the command), `r3e`, `r3f`.
The harness makes `{T}/ro.cfg`, a settings file made read-only.

**Round 4** (brief 230's head is J, P the round-3 head; `HEADS="J P W K" ./run.sh <list> inside`): `r4` (a move read
as certain that does not happen, a link to D, the bound of point 2 with new-file writes, the `#` change, git's five
roads, a line that may make a repository, the re-reading loop), `r4b` (ways back after a certain move; `cd` named by
a path or spelled around `_CD_DEFINED`), `ord4` (ordinary lost-move-then-write lines, to measure the cost), all
written by `gen_r4.py`. The harness makes `{T}/cdfn.sh`/`back.sh` (files that redefine `cd`), `{T}/bin/cd` (a program
named `cd`) and `~/links/l` (a link to D). `time5.tsv` gains loop/trap/function lines. `compare.py <list> inside
loosew|softer|looser` lists where J is softer than `main`, than the round-3 head, than either side.

**Round 5** (brief 233's head is J; P the round-4 passed head `ccac1ad8b2`, S the join before 233 `ded609c91a`, W
pre-join `origin/main`; `HEADS="J P S W" ./run.sh <list> inside`, `Z_OUT=/tmp/h221/out5`): `loop5` (a loop, `trap`,
function or `goto` after or around a move; exfil and delete shapes; the profile-`$p/.env` gap) and `loop5b` (the loop
form beside its plain neighbour, filled and unfilled paths). `cmp5.py <list…>` prints each call where J differs from
P, with S and W, and the counts (softer than P, softer than `main`, stricter than P). `Z_WINDOWS=1` on `run.sh`
forces the as-written reading (`system.is_windows`) to check it only ever adds strictness.

**Time.** `(ulimit -v 6000000; HEADS="J W" ./time.sh time3 62400 240)` gives the seconds one crafted line takes;
`lists/time*.tsv` hold a name and the Python expression that makes the line (`time4`: many folders; `time5`: the
slowest lines, for 199,000 characters).
