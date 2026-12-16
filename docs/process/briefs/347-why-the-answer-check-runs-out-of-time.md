# 347: why the check of an answer's files runs out of its time

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3: the guard (what leaves in an answer)
- **Way of working:** goal-based, 3 rounds at most: one cause, measured
- **Runs on:** Opus 5.5, high, cloud (the Owner's yes of 16 December; a diagnosis by reading and measuring work, which needs neither Windows nor the real app, and leaves this computer's processor to brief 343's builder and its checks)
- **Base:** `main` (add-on `VERSION` 183)
- **Approach first:** this job is the diagnosis and the proposed mend. No product code is changed

## Goal

Find why `joybot-engine/tests/test_guard_hooks.py::test_answer_a_file_of_joyfillias_own_places_the_vault_or_anothers_workspace_is_taken_out[the store]` now and then gets "JoyBot could not check the files named in this answer…" where it expects "JoyBot did not send the file brain.db". On Windows under load it failed 4 of 4 and 1 of 2 runs. The safe side holds (nothing is sent), but a person on a slow computer may read the vaguer sentence in ordinary use, and nobody knows.

The limit itself is known: `guard._answer_in_time` (`joybot-engine/addon/joybot/guard.py:2329`) gives the hook half of 2 seconds (`in_time.LIMIT_S`). What is not known is what work fills a second for this one case and not for its neighbours.

The two questions: it solves today's problem if the cause is named with numbers; it makes the next change easier if the mend you propose measures work, not time, where the rule is about work (brief 340 is the model: `docs/process/briefs/340-*.md`).

## Read first

- `docs/process/known-issues.md`: the section titled '"JoyBot could not check the files named in this answer" comes now and then in a test', and the older entry that names `_answer_in_time` and brief 244's promise.
- `joybot-engine/addon/joybot/guard.py:2290-2360`, `in_time.py`, `sent_files.py`, `sent_rules.py`, and whatever they call for "the store" case (follow the test's parameters).
- The test and its fixtures in `joybot-engine/tests/test_guard_hooks.py`.
- Brief 340 and its report, for how a time limit was replaced by a bound on work.

## In scope

"Approach" and "Report" in this file. Measuring scripts you write stay outside the repository.

## Not in scope

Any product code, any test, any check. The engine's folders.

## Constraints

- You are on Linux; the failure was seen on Windows. Do not claim to have reproduced it unless you did. What you can do: count the work of the case (files opened, bytes read, processes started, imports done on the first call, locks waited on) against its neighbours in the same parametrised test, and slow the machine on purpose (other processes at work) to see which step grows.
- Say for each finding whether it is measured, read in the code, or a guess.
- Never run a line that could reach the network.
- Load `diagnosing-bugs` and follow it: one cause shown, not a list of maybes.

## Threat note

The limit exists so the engine never sends an answer unchecked when the guard is late. A mend that lengthens the time, or answers before the check is done, opens that hole again. The proposal must keep: late means nothing is sent.

## Skills to load

`diagnosing-bugs`.

## Done when

"Approach" holds, in one page:

1. The step that takes the time for "the store" and not for the other cases, with its numbers (work counted, and time with and without load), and how it was measured.
2. Whether an ordinary person's first answer after starting the app does the same work (read in the code: is it first-call work, or every call).
3. The mend proposed: which module owns it, the failing test that would be written first (bound to work, not to a clock), and what it costs if wrong.
4. What must be tried on Windows to confirm, as exact commands the orchestrator can run.

## Stop and report if

- two rounds bring no progress
- a secret or a permission is needed

## Approach

Worker, 16 December 2026, Opus 5.5 high, Linux cloud (4 cores). Measured with probes kept outside the repository, every run with the network cut (`unshare -n`). Each finding is marked **measured**, **read** (in the code) or **guess**. Not reproduced on Windows.

**1. The step that takes the time: the engine's check of a path with an extension it does not know.**
- **Read.** `brain.db` ends in `.db`, which is not in the engine's `MEDIA_DELIVERY_EXTS` (`gateway/platforms/base.py:1172`). `.json` (the Vault file) and `.pdf` (the menu) are. So when the engine's readers read this answer, a `MEDIA:` mark with a `.db` path goes down the engine's second road: `_extensionless_media_matches` → `validate_media_delivery_path` (`base.py:1051`). That check resolves the engine's whole list of places it never sends from: 18 fixed paths, plus about 25 credential paths for each Agent home (`_credential_home_roots`, `_ROOT_CREDENTIAL_PATHS`), plus every Kanban board. The neighbours never call it.
- **Measured, work per answer** (in one `transform_llm_output`): the store 6 validations, 1,512 path resolves, 30 directory scans, 5 file opens. The Vault and the menu: 0 validations, 11–13 resolves, 2 opens. The 6 come from the guard: the answer goes to the engine's readers 5 times. Only 3 of those texts are different, and 2 are read twice (`before_answer_sent`'s first `found`, then `rewrite`'s first `found`). Each reading validates twice inside `extract_media`, and `_cut` validates 2 more times.
- **Measured, first call in a process:** the first validation imports 213 more modules (`requests`, `tools.terminal_tool`, 40 provider catalogs), on top of the 196 of `gateway.platforms.base` that every case pays when it runs first.
- **Measured, time of the whole hook (1 s is the half the hook gets):**
  - Store first, idle: 0.28–0.30 s.
  - Store first, 16 busy processes: 1.40–1.43 s, **failed 3 of 3** (5 of 5 in a second set).
  - Store first, bytecode cold (`PYTHONPYCACHEPREFIX` empty): 1.12–1.14 s, **failed 3 of 3, with no load at all**. This was also the very first run here.
  - Vault first, then the store, 16 busy: the Vault pays the shared import (0.92 s), the store 0.59–0.63 s, **passed 5 of 5**.
  - Everything already imported (whole file, or warmed): store 0.062 s against 0.006 s (idle), 0.26–0.30 s against 0.02–0.06 s (16 busy), 0.51–0.56 s against 0.04–0.09 s (32 busy). That is 10 times its neighbours on every call.
- **The one cause:** a `.db` path makes the guard run the engine's per-Agent denylist check 6 times per answer, and the first time it also imports 213 modules. In the test process the import is the larger share. On a slow or cold computer the two together pass the 1 s half.

**2. A person's first answer after starting the app.**
- **Read and measured:** the first-call imports are already paid before any answer. `gateway/run.py:2193` imports `gateway.platforms.base` at start, and building an Agent loads `tools`. After `import gateway.run, run_agent, model_tools`, the first validation took 0.002 s with 2 new modules. So the first-call part is a test-process effect only.
- **Measured, the every-call part is real and grows with the Company.** For one `.db`/`.py`/`.log`/`.sqlite`/extensionless file in an answer: 69 resolves per validation with no Agent, 221 with 4 Agents, 829 with 20, 1,969 with 50. Idle cost per answer (6 validations): 10, 36, 139 and 336 ms.
- **Guess:** at the 5 to 9 times slow-down measured under load here, a Company of 20 or more Agents on a busy computer passes 1 s, and the person reads "could not check" in ordinary use. On Windows a resolve of a path that does not exist (most of the denylist) is likely dearer than on Linux. Section 4 measures that.

**3. The proposed mend. Owner: `sent_files.py` (how the guard reads an answer with the engine's readers).**
- **Rule (work, not time):** in one hook, a text goes to the engine's readers at most once. `found` keeps what it read in a per-hook context variable, set by `guard._answer_in_time` beside `UNTIL` and copied into the step's thread. A text already read gets the same paths back. Result: 5 readings become 3, and 6 validations become 4 (a third less work on every answer that names a file).
- **The failing test, written first,** in `test_sent_files.py` with its existing `reads(monkeypatch)` counter (line 501): "an answer naming the store's `brain.db` gives no text to the engine's readers twice" (`len(read) == len(set(read))`). **Measured red today:** 5 readings, 3 different texts.
- **Second slice, test side only. Owner: the add-on's tests (`conftest.py`):** load the engine's readers and their delivery check once per session, as the running engine has them loaded (section 2). Then no test pays 0.3–1.4 s of imports because of where it happens to run in the order. This mirrors the engine as it runs. It changes no clock and no limit.
- **Kept (threat note):** `in_time.LIMIT_S`, the halves and `HELD` do not change. Late still means nothing is sent.
- **What it costs if wrong:** the memory holds only for one hook and is keyed on the exact text. The worst case is that a file appearing on disk within those milliseconds is judged on the earlier reading. The engine reads again at the send anyway, so this adds no new gap. If the cut is not enough on Windows (section 4), what is left is the engine's own per-Agent cost, which Joyfillia cannot change. Then the honest next step is an Owner's decision: a larger budget for this hook, or a known-issue line. That is not for this brief.
- **Not proposed:** patching the engine's validator in the running process. That would change real sends in other threads.

**4. To confirm on Windows** (PowerShell, from the root, tools active, one at a time, the same load as on 16 December):
```
$T = "joybot-engine/tests/test_guard_hooks.py::test_answer_a_file_of_joyfillias_own_places_the_vault_or_anothers_workspace_is_taken_out"
1..5 | % { & $env:__HERMES_TEST_PYTHON -m pytest "$T[the store]" "$T[a Vault file]" -q -p no:cacheprovider | Select -Last 1 }
1..5 | % { & $env:__HERMES_TEST_PYTHON -m pytest "$T[a Vault file]" "$T[the store]" -q -p no:cacheprovider | Select -Last 1 }
1..3 | % { & $env:__HERMES_TEST_PYTHON -m pytest joybot-engine/tests/test_guard_hooks.py -q -p no:cacheprovider | Select -Last 1 }
```
- **Reading the results:** if the first loop fails more often than the second, the first-call import dominates (slice 2). If the whole file still fails, the every-call work dominates (slice 1, and maybe the Owner's decision).
- **The per-Agent cost on Windows.** This makes and reads only a temporary folder of its own, with `HERMES_HOME` set to it, and reaches no network. Run it with 4 and with 20 Agents:
```
@'
import os, sys, time, tempfile, pathlib
n = int(sys.argv[1]); root = pathlib.Path(tempfile.mkdtemp(prefix="j347_"))
for i in range(n): (root / "profiles" / f"a{i}").mkdir(parents=True)
os.environ["HERMES_HOME"] = str(root); (root / "joybot").mkdir(); f = root / "joybot" / "brain.db"; f.write_text("x")
k = len(sys.modules); t = time.perf_counter(); from gateway.platforms import base; a = time.perf_counter() - t
m = len(sys.modules); t = time.perf_counter(); base.validate_media_delivery_path(str(f)); b = time.perf_counter() - t
c = len(sys.modules); t = time.perf_counter()
for _ in range(20): base.validate_media_delivery_path(str(f))
print(f"agents={n} import_base={a:.3f}s/{m-k}mod first_validate={b:.3f}s/{c-m}mod next_validate={(time.perf_counter()-t)/20*1000:.1f}ms")
'@ | & $env:__HERMES_TEST_PYTHON - 20
```
For comparison, Linux idle gave: `agents=20 import_base=0.206s/453mod first_validate=0.104s/228mod next_validate=23.2ms` (4 Agents: 5.9 ms each). If Windows' `next_validate` is many times that, the every-call work is the Windows cause.

## Report

- **Built:** no product code, test or check changed. The diagnosis and the proposed mend are under "Approach". The probes stayed in this sandbox's `/tmp/m347` and are not committed.
- **Commands run** (Linux, the network cut, the engine's pinned dependencies set up with `uv sync --frozen --group dev` into `/tmp/venv347`, outside the repository):
  - The three cases, first run here: `1 failed, 2 passed in 2.66s` (`[the store]`).
  - Store then Vault, bytecode cold: `1 failed, 1 passed in 2.40s`, `2.49s`, `2.38s`. The hook took 1.12–1.14 s; the Vault's 0.02 s.
  - The same, 16 busy processes: store first `1 failed, 1 passed` 5 of 5 (hook 1.40–1.43 s); Vault first `2 passed` 5 of 5.
  - Whole `test_guard_hooks.py`, idle: `297 passed, 3 skipped, 1 xfailed in 37.35s`. Store hook 0.0725 s against 0.0061/0.0062 s.
  - Work counter on the three cases: `the store: engine readings=5 distinct texts=3 read twice=2 validations=6`. The Vault and the menu: `validations=0`.
  - Per-Agent cost: `agents=4 … 221 resolves, 5.96 ms per validation`; `agents=20 … 829, 23.16 ms`; `agents=50 … 1969, 55.91 ms`.
- **Files changed:** `docs/process/briefs/347-why-the-answer-check-runs-out-of-time.md` (Approach, Report).
- **The standard:** the owner of the mend is `sent_files.py`, with a second slice in the tests' `conftest.py`. Today: the cause is named with numbers. Next change: easier, because the proposed test counts readings, not seconds, so it holds on any computer.
- **Branch and commit:** `room/347-why-the-answer-check-runs-out-of-tim-azp3`. The commit is in the thread's last message.
- **Not done:** nothing reproduced on Windows (Approach, section 4). Not measured: Windows' cost per path resolve, or the work on a real Company's data folder.
- **Surprising:**
  - The engine's denylist check grows with every Agent: about 38 path resolves per Agent per check. A Company with many Agents makes every answer naming a `.db`, `.py` or `.log` file slower, under the guard and also in the engine's own send.
  - Here bytecode that is not yet compiled was enough to fail the test with no load. A first run after an update, or a cleaned folder, can be what Windows met.
  - Installing the test dependencies needed PyPI (the pinned lock file). That was the only network use; every measurement ran with no network.
- **Next change:** the orchestrator runs section 4 on Windows, then decides on slice 1 (`sent_files`, test first) and slice 2 (`conftest`). New debt: none. Debt still open: the engine's per-Agent cost, owned by the engine and not editable. It goes in known issues only if Windows shows it over 1 s.

## Verification

16 December 2026, the orchestrator, on this computer (Windows 11, `main` at `VERSION` 183, while brief 343's builder worked). The diff is this file only. Ran section 4 (`D:\jf-r5\kit\check347.ps1`, result `check347.txt`):

- The timing script, one path check after the first: 0 Agents 18.8 ms, 4 Agents 62.5 ms, 20 Agents 287.1 ms, 50 Agents 632.4 ms. Linux gave 23.2 ms at 20: Windows is about twelve times dearer.
- The store's case first: failed 2 of 4. The Vault's case first: passed 4 of 4. So in the test the first-call loading decides, as the worker said.
- **What follows for a person, by arithmetic and not seen on the real app:** the guard makes six path checks for an answer that names a `.db`, `.py`, `.log` or extension-less file. At 62.5 ms that is 0.4 s with 4 Agents, and at 287 ms it is 1.7 s with 20 Agents, over the 1 s the check has, on an idle computer. The proposed mend (six checks to four) is not enough at 20 Agents. Brief 348 owns the mend, with a bar that counts work.
- Not run: the whole file three times (35 minutes each; brief 348's check covers it).

Score: done-when=2 scope=2 checks=2 proof=2 strategic=2 record=2
