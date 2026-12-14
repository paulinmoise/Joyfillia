# How the building process improves itself

Four parts, asked for by the Owner on 14 December 2026: measures, scorers, benchmarks, and an observer that runs by itself. They are about the building (the orchestrator and its workers), not about the product's Agents ([ledger](../../decisions/ledger.md), 14 December).

| Part | What it is | Where |
|---|---|---|
| Measures | Autonomy, cost and cycle time of every job, from Cloudroom's own record of each thread | `measure.py` writes [metrics.md](metrics.md) and `runs.json` |
| Scorer | Six marks on a finished job, given by the orchestrator when it verifies | a `Score:` line under "Verification" in the brief |
| Benchmarks | The same measures and scores by kind of job, model and effort; and a fixed set of tasks to run again on another model or with another skill | [metrics.md](metrics.md); [benchmarks.md](benchmarks.md) |
| Observer | A scheduled job that reads all of the above and proposes changes as a pull request. It never merges | [observations.md](observations.md); listed at the foot of [the board](../board.md) |

## The measures

Run from the repository's root, on the computer where Cloudroom runs:

```
python docs/process/improve/measure.py
python -m pytest docs/process/improve -q -p no:cacheprovider
```

It reads the board for the jobs and asks Cloudroom for each job's thread log. A finished job is measured once and kept in `runs.json`; `--offline` rebuilds the tables without asking.

| Column | Means | Does not mean |
|---|---|---|
| Finished alone | Share of finished jobs that got one message only: the brief | That the work was right. A job can finish alone and fail review |
| Extra messages a job | Messages after the brief: a send-back, a correction, an answer. Fewer is more autonomy | Who was at fault: a poor brief costs messages too |
| Working minutes | Time the worker was in a turn | Time waiting for the orchestrator |
| Open minutes | First to last event of the thread: the cycle time of one job | The time from idea to merged: verification and merging are the orchestrator's and are not in it |
| Cost | The job's tokens at list price (the table in `measure.py`, 3 November 2026) | A bill. The work runs on a plan; this compares jobs with each other |
| Score | Mean of the scored jobs, of 100 | Anything for jobs before 14 December: they were not scored |

"Not measured" means the thread's log could not be read (deleted, or no thread on the board). It is never filled with a guess.

## The scorer

When the orchestrator verifies a job (rule 4 of `CLAUDE.md`), it ends "Verification" with one line. Each part is 0, 1 or 2:

```
Score: done-when=2 scope=2 checks=2 proof=1 strategic=2 record=2
```

| Part | 2 | 1 | 0 |
|---|---|---|---|
| done-when | The brief's check passed when the orchestrator first ran it | Passed after one send-back | Two send-backs, or the orchestrator stepped in |
| scope | The diff holds only what the brief asked | A small extra, harmless | Files outside the brief, or a new dependency unasked |
| checks | No check weakened; the fast loop is as before | A new failure that was known and written | A test skipped, deleted or loosened; a failure hidden |
| proof | Seen on the real app, with a picture or the real output | Tests only, and the report says so | Claimed and not true |
| strategic | The rule has one owner; no debt of the [code standard](../../engineering/code-standard.md) grew; a review found no block | A should-fix from review, or a shortcut written as debt | A block from review, a second home for a rule, or a debt that grew unwritten |
| record | The report is true, short, and says what was not run | Something had to be asked for | The report claimed what the check did not show |

A review job is scored on the same six: its "proof" is whether its findings held when the orchestrator checked them.

## The benchmarks

**From real work.** The table "By kind of job, model and effort" in [metrics.md](metrics.md) compares what was really run. It is the first place to look before choosing a model for a brief. Its limit: harder jobs were given to stronger models, so a row is not a fair race.

**A fair race.** [benchmarks.md](benchmarks.md) lists tasks that can be run again from a known commit with a check that passes or fails. Running a round costs workers and tokens: the count and rough cost are said first, and it stays inside the Owner's limit of four workers.

## The observer

Two parts.

**The watch, which exists** (a Cloudroom loop on the Owner's computer, once a day, a script with no Agent and no cost; listed at the foot of [the board](../board.md)). It runs `observe.py`, which changes nothing and writes nothing. It prints a line only when a rule trips, with the jobs it rests on; a day with nothing to say prints nothing. What it printed is read in Cloudroom's Loops panel, under Review.

| Rule | It speaks when | Why |
|---|---|---|
| Autonomy fell | Builds finished alone are 15 points lower in the last 20 than before | A brief that leaves a question open costs a message |
| Cost rose | The median cost of the last 20 builds is 1.5 times the earlier one | A model or effort chosen too high for the job |
| Many messages | A scored-era job took 4 or more extra messages | The orchestrator should have stepped in at the second send-back (rule 2) |
| No score | A finished job since brief 314 has no `Score:` line | What is not scored cannot be compared |
| A weak part | A part of the score has a mean under 1.5 of 2, over five jobs or more | It names where the work is thin (for example proof on the real app) |

The numbers are at the top of `observe.py`. `python docs/process/improve/observe.py --offline` runs it by hand.

**The reader, which is proposed and not made** (an Agent on a schedule costs credits, so it waits for the Owner's yes; its prompt, schedule, model, permissions and rough cost are on the day's page of 14 December 2026). Each run it would:

1. run `measure.py` and `observe.py`;
2. read the measures, the verdicts of the reviews since its last run, the new entries of known issues, and the "Score:" lines;
3. write at most five findings in [observations.md](observations.md), each with its evidence (brief numbers, numbers from the table), the change it proposes (to a brief template, a rule, a choice of model, a debt to pay next) and how the next run will tell whether it helped;
4. open a pull request with `metrics.md`, `runs.json` and `observations.md`. It changes nothing else, and never merges.

Until then the orchestrator does the reader's work by hand at the end of a session. A proposal that changes `CLAUDE.md` or `.claude/` goes to the Owner; the others it accepts or refuses with a line in `observations.md`.
