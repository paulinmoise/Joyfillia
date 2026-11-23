# 063: the key check before anything is published (stage 7, phase 4)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. The last wall before something leaves the computer
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 4, "The key check", as corrected after the second reading (it runs on the packed bytes that are sent)** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Stage 5's Vault is not built: take "does this text hold a Vault value" as a function handed in, as stage 7's design names it under "What it stands on".

The two questions. Today's problem: this part of stage 7 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-7-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-7-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-7-ground.md`: where things are today, with line numbers
- The files your phase names

## In scope

The files your phase names in the plan, their tests, and "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment and only where the plan says so.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings. Files of other phases.

## Constraints

- You run in the cloud, on Linux, in a fresh copy of the repository. There is no real app, no data folder and no Windows here. Set up the add-on's tests the way brief 057 proved (52 seconds, writes nothing into the repository): `HERMES_HOME=/tmp/hh HERMES_RUNTIME_DIR=/tmp/hrt scripts/run-in-hermes-env python -c "import sys;print(sys.executable)"`, then `HERMES_HOME=/tmp/hh <that python> -m pytest joybot-engine/tests/<files> -q -p no:cacheprovider`. The whole add-on suite takes about three minutes there: run it before you report, and compare its failures with `origin/main`'s in the same place (some git, junction and Windows-path tests fail on Linux on main too; say which failures are yours, which are not).
- What only Windows can prove (paths, junctions, short names, labels, a program at Low): write the test, let it skip off Windows with a reason, and list every such test under "Not done" so the orchestrator runs it on Windows. Never delete or weaken a test.
- If your phase has a part in the app or the plugin (TypeScript), build the add-on part only, and say under "Not done" exactly what is left, unless `pnpm install --frozen-lockfile` and the joybot vitest project run for you in under 15 minutes: then build it all.
- Commit on your branch and push the branch. Never push to `main`.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`

## Done when

- The phase's "Check", its test part: the key check's test file, with a test for every case the "Check" lists; show the last lines.
- The whole add-on suite, compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase 4 as written: one module, `secretscan.py`, owns packing and the check; no departure from its owner, files or check. Where the plan is silent:

- **The Vault's match call** is handed in as `vault_match(text: str) -> iterable of (start, end)`: where a Vault value stands in the text, never the value. If it raises, the file is not checked and the pack is refused (fails closed). `None` until stage 5 lands.
- **What "packed" is:** a zip, stored, fixed timestamps, built in memory from bytes read once (no link followed, `(dev, inode)` compared before and after opening). The check then reopens that zip and checks its members, so what is checked is what is sent. `Packed.data` is `None` while any finding stands, so a caller cannot send unchecked bytes.
- **Waving a finding through** (design, choice 11): each finding carries an `id`, a keyed hash (key made per process) of its place, kind and the matched bytes; never the value. `pack(..., waived=ids)` lets through findings that only look like a key. A Vault value, a link, an unreadable file and a failed Vault call are never waivable.
- **Alternate data streams:** a chosen path naming a stream (`a.txt:hidden`, any `:` in a name) is refused; only the main stream is ever read. Refusing every file that carries a stream would refuse every downloaded file (Windows keeps a stream on each).
- **25 MB** (the contract's limit for a publish) is the default most a pack holds; decompression is capped per stream so an archive or PNG cannot blow up memory.
- **`check_text(name, text, vault_match)`** is exposed for phase 5's log lines.
- Pictures read to their end mark with the standard library: PNG (chunks, CRC, IEND), GIF (blocks to the trailer), JPEG (segments to EOI), WebP (RIFF sizes). Any other binary, BMP and TIFF included, is refused.

## Report

- **Commits:** `9cbbc3f363` (module, tests, VERSION), `926b1de7b8` (VERSION 68, one above main's 67 now). Branch `room/063-stage-7-the-key-check-builder-opus-h-b5dn`.
- **Today's problem:** solved. `secretscan.py` packs, checks the packed bytes, and hands back bytes only when nothing stands in the way. **Next change:** easier. One owner, one small interface, and no store or door touched, so phases 5, 10, 14a and 14b build on it without reading its insides.
- **The interface:** `pack(folder, chosen=None, *, vault_match=None, waived=(), most_bytes=MOST_BYTES) -> Packed`. `Packed.data` is a stored zip, or `None` while any finding stands. Also `.findings`, `.files`, `.size`, `.ok`. `unpacked(data) -> {path: bytes}`. `check_text(name, text, vault_match=None) -> findings`, for phase 5's log lines. `Finding(path, inside, line, kind, waivable, id)` with `.sentence` and `.as_dict()`. Kinds are the keys of `SENTENCES`. `VaultMatch = Callable[[str], Iterable[(start, end)]]`. A chosen path out of the folder, through a link, or naming a stream raises `ValueError` with a sentence.
- **Check, test part:** `pytest joybot-engine/tests/test_secretscan.py -q` -> `53 passed, 2 skipped in 1.71s`. It passed 25 runs in a row after I fixed two flaky value rules. Every case in the plan's Check has its own test: key shapes in html, js, json and md; a PNG header followed by a key; a zip holding `.env`; a link to a folder outside (and a junction, Windows only); a file changed after packing; a JWT and a sign-in token; an unknown binary; no value in any finding or log line; a Vault value with no key shape; a 25 MB folder in under 5 s (the whole test takes 0.74 s here). Beyond the plan: a hard link, `..`, a stream name, a docx, a PDF stream, a PNG zTXt chunk, a decompression bomb, too many archive members, a folder swapped for a link while packing, a key in a file name, waivers (a Vault value is never waivable), and a failing Vault call (the pack is refused).
- **Mutation check:** I broke seven rules one at a time (zip not opened, links followed, hard links taken, unknown binary passed, PNG trailing bytes allowed, Vault ignored, data given despite findings). Each broke at least one test.
- **Whole add-on suite:** branch `20 failed, 2543 passed, 45 skipped`; `origin/main` in the same place `13 failed, 2497 passed, 43 skipped`. All the failures are in git-merge tests (`test_history_copies`, `test_history_online`, `test_team_api`, `test_team_hold`), plus junction and Windows-path tests. Their names change from run to run on **both** sides. Run alone, those files fail 2+1(or 2)+6 on each side, with different names each time. None imports `secretscan`. **None of the failures is mine.**
- **Engine:** `git diff --stat v0.23.1 -- agent gateway ... ":(top,glob)*.py"` printed nothing. Ruff on both files: all checks passed.
- **Not run:** typecheck, lint and vitest. No TypeScript is touched.
- **Not done (for Windows):** `test_a_junction_to_the_data_folder_is_refused` and `test_only_the_main_stream_is_packed_on_windows` skip off Windows. Please run them there.
- **Limits (for the security review), named not hidden:**
  - Text in a PDF hex string or a custom font encoding is not decoded.
  - A secret encoded by hand (base64, split) is not found. "Matched exactly", as the design says.
  - PNG pixels over 64 MB unpacked are refused. So are BMP, TIFF and ICO.
  - Data URIs inside HTML are not opened.
  - The packing race is narrowed, not closed. Links are refused at lstat, the `(dev, inode)` is compared after open, and the folder is checked again after each read. An Agent that swaps a junction in and out inside that window could still win: Windows has no `dir_fd`. The owner is `secretscan.py`; revisit it in phase 10's review.
  - Debt for the orchestrator: none taken.
- **Surprising:** `scripts/run-in-hermes-env python` prints the base Python, which has no pytest. The test interpreter is `$__HERMES_TEST_PYTHON` inside that environment (`/tmp/hh/installs/.../test-environment/.../venv/bin/python`). Brief 057's set-up line skips that step. `pytest -n` is not installed.

**After the review (brief 070), commit `350c42bcde`.** Every finding got a failing test first, and I saw it fail. No existing test was changed. Then I broke each fix again to check its test fails (all did).
- **1, keys after a letter, `\n`, `\t` or `%20`:** the boundary skip is gone. All 16 shapes × 6 preceding characters are tested through `json.dumps`, and the reviewer's JSON example is found.
- **2, PDF streams:** the PDF is now walked once, skipping its strings and comments, and every `stream` is opened through the dictionary right before it. `(obj)` in a string, 5000 bytes of padding and inner dictionaries no longer hide a stream. A stream with no end, a wrong `/Length`, a `5 0 R` filter or an unknown filter refuses the file.
- **3, linear time:** every repeat that something follows is bounded and does not give back. JWTs are found from their middle dot. Overlaps and line numbers are worked out in one sorted pass. Findings are listed up to 1000, then one non-waivable `many`. Picture and PDF parts are capped at 100,000, archive members at 10,000 in all, and everything unpacked at 100 MB. A 30 s deadline (`too-slow`, refuses the pack) is only the backstop. The reviewer's `"pass"*25000` now takes 0.08 s; it took 39 s before.
- **Worst-input test:** 25 MB of the worst input I could build for each of 38 rules is checked in under 5 s each. The slowest takes about 2 s here.
- **Should-fix, references:** a value is a reference only when it is the whole of `${..}`, `$NAME`, `$(..)`, `%NAME%`, `{{..}}` or `<placeholder>`. A password with symbols is a finding.
- **Should-fix, shapes added:** PGP and any `BEGIN … PRIVATE KEY` (also with six dashes), `npm_`, `pypi-`, `SG.`, `GOCSPX-`, and a bot's `digits:AA…` token.
- **Should-fix, stream test:** a real file named `notes.txt:hidden` exists on Linux, so the test fails without the stream rule.
- **Should-fix, pictures and zips:** a PNG chunk outside the known list refuses the picture, and the frames of an animated PNG are opened. A zip holding bytes its own list does not name is refused.
- **Also from the notes:** `chosen` given as one string is one name. A swapped-in pipe cannot block, because files open with `O_NONBLOCK`. A lone surrogate does not crash `check_text`. Junctions are still found on Python 3.11, without `isjunction`.
- **Not done:** the reviewer's Windows list (names ending in dots or spaces, short names, `CON`/`NUL`, a real stream, a junction swapped mid-pack). The race in note 8 stays as named above. `check_text` gives a finding instead of raising, but phase 5 must still refuse on any finding. Waiver ids must never reach a door an Agent can call; that is for phase 10.
- **Checks:** `test_secretscan.py` gives `213 passed, 2 skipped in 58.30s`. Whole add-on suite: `15 failed, 2708 passed, 45 skipped`. All 15 are in the same git-merge and junction files that flip from run to run on `main`, and none is in `secretscan`. Ruff: all checks passed.
- **After the Windows run, commit `04168dd2aa`:** the three timing tests now measure the process's own CPU time (`time.process_time`). A case over its limit is measured once more, and the smaller time counts. The limits are unchanged: 5 s, and 1 s for the repeated word. Two rules are faster. The JWT search now starts on its own letters `.eyJ` (0.61 s less on repeated words), and a secret's name is read at most 32 characters past its word. Slowest case here: `pass`, 1.85 s of CPU, down from about 2.0. `213 passed, 2 skipped`.

**After the re-check (brief 070), commits `0dffb5d713` and `15cd2bdf1e`.** The rule now opens `secretscan.py`: *a file not read to its end, with nothing left unexplained, is refused; refusing is always allowed, passing must be earned.* Below it is the list of refusing kinds, which phases 5, 10 and 14 must show in plain words. A test keeps that list in step with `SENTENCES`. Every new test failed first, I saw it fail, and each fix was broken again on purpose to check its test fails (all did).
- **1, what a file is:** decided by its first bytes and its name together. `%PDF-` or `.pdf` goes to the PDF reader, even when the file is all ASCII. A name and bytes that disagree refuse the file.
- **2, PDF:** each stream's dictionary is parsed to its end, at most 64 KB. A `#` in any name, a comment or brace, an unclosed array, or a key with no value refuses the file. The filters opened are FlateDecode, ASCIIHexDecode and ASCII85Decode, plus DCTDecode last in a chain, walked as a JPEG. Any other filter refuses. Every stream is opened or the file is refused.
- **3, pictures:** no pattern search over picture bytes. A JPEG is walked by its segment lengths, at most 64 fill bytes, against a list of known segments. The end of a scan's coded data is found in one copy where stuffed bytes and restart markers are blanked. GIF extensions, WebP chunks and PNG chunks outside their known lists refuse the picture. Compressed data with anything after its end refuses the file, which also closes "a second zlib stream in IDAT".
- **4, time:** every loop over input checks the deadline. The re-check's two inputs take 0.015 s and 0.019 s at 320 KB, and 1.2 s and 1.4 s at 25 MB, so they grow linearly. Both are in the worst-input test now. Slowest of all 40 cases: 1.76 s of CPU.
- **5:** a zip entry named like a folder is read like a file. An address written with `\/` is read with plain slashes (a second address pattern, so line numbers stay right).
- **Also found:** a PDF stream without `/Length` whose compressed bytes end in `\r` was cut short and refused, about 1 run in 256. It is fixed, with a test that builds that byte on purpose.
- **Debt, as the design accepts (keys hidden by hand):** a key in a PDF hex string or a font's code; a base64 data address in a page; deflated bytes in a picture's metadata (`eXIf`, APPn); a key split by an invisible character.
- **Checks:** `test_secretscan.py` gives `236 passed, 2 skipped`, and 30 repeat runs of the non-timing tests stayed green. Whole add-on suite: `14 failed, 2732 passed, 45 skipped`, all in the git-merge and junction files that fail on `main` too, none in `secretscan`. Ruff passes. The engine diff prints nothing.

## Verification

(The orchestrator writes this.)