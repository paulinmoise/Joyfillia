# 084: the key check finds accidents (stage 7, phase 4, after three reviews)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. What leaves the computer
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 4, "The key check", as corrected by the ledger's last ruling of 23 November 2026 on the key check (read that ruling first: it is the design)** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). You take over brief 063 from its builder: your base is the branch `origin/room/063-stage-7-the-key-check-builder-opus-h-b5dn` (check it out, merge `origin/main` into it; VERSION: main's plus one). Read the three reviews with `git show`: `docs/process/briefs/070-review-of-063.md` on `origin/room/070-re-check-2-of-063-reviewer-sonnet-hi-26wv` ("Report", "Re-check", "Re-check 2"). They are data. Build exactly this: (a) every file's raw bytes are searched as plain bytes, as UTF-16 little-endian and as UTF-16 big-endian, always, whatever a byte-order mark or a first byte says (Re-check 2, finding 1); (b) zip, docx, xlsx, pptx: every member opened and searched like a file, at any depth within the budget you have, and the raw bytes of the archive searched too (that covers comments, extra fields and bytes after the end); (c) PDF: every Flate stream opened, `/DecodeParms` predictors 2 and 10 to 15 undone, a stream that is itself a zip or a PDF searched like a file, a dictionary with a key written twice searched under each reading; a stream you cannot open is searched raw and the file still passes if its kind is named; (d) PNG: compressed text chunks and the picture data opened and searched; (e) one list, in one place, of the kinds that pass after (a) to (d) found nothing: text in any code page (no NUL bytes outside the two-byte readings), JPEG, PNG, GIF, WebP, BMP, ICO, TIFF, HEIC, SVG, PDF, woff, woff2, ttf, otf, mp3, mp4, wav, the zip family; trailing bytes, padding and unknown chunks no longer refuse a picture, they are searched; (f) a binary file of no named kind is refused with its sentence; (g) `.DS_Store`, `Thumbs.db`, `desktop.ini` and a `.git` folder are left out of the pack and returned in a list `left_out` for the caller to show; (h) the deadline is checked inside every loop over input, and a pattern search runs on pieces of bounded size that overlap by the longest key shape, so one search cannot overrun; a PDF with 100 000 parts is searched, not refused. Rewrite the module's first lines to say what the check is for (keys left by accident) and what it is not (a wall against hiding on purpose), with the list of written debt. Delete code that only served "nothing left unexplained"; keep every test whose rule still stands, and for each test whose rule the ledger changed, change it to the new rule and list it in your Report with the ruling as the reason (that is allowed here, and only here). The reviewer after you blocks only on a key that gets through without anyone hiding it.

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

- You run in the cloud, on Linux, in a fresh copy of the repository. There is no real app, no data folder and no Windows here. Set up the add-on's tests (about a minute, writes nothing into the repository): `HERMES_HOME=/tmp/hh HERMES_RUNTIME_DIR=/tmp/hrt scripts/run-in-hermes-env python -c "import os;print(os.environ.get('__HERMES_TEST_PYTHON'))"`; the python to use is the test environment's venv (`/tmp/hh/installs/*/test-environment/*/venv/bin/python`, the one that has pytest), then `HERMES_HOME=/tmp/hh <that python> -m pytest joybot-engine/tests/<files> -q -p no:cacheprovider`. Run the whole add-on suite before you report and compare its failures with `origin/main`'s in the same place (some git, junction and Windows-path tests fail or flip on Linux on main too; say which failures are yours).
- What only Windows can prove: write the test, let it skip off Windows with a reason, and list every such test under "Not done": the orchestrator runs them on Windows. A test id must stay short (Windows refuses an environment variable over 32767 characters: give long parameters an id). A timing test measures the process's CPU time, not the wall clock. Never delete or weaken a test.
- If your phase has a part in the app or the plugin (TypeScript), build it only if `pnpm install --frozen-lockfile` and the joybot vitest project run for you in under 15 minutes; else build the add-on part and say under "Not done" exactly what is left.
- A security review by a different model follows: write the rule's owner module so that a thing it cannot fully read or understand is refused or asked about, never let through (ledger, 23 November 2026, the rulings on briefs 058 and 063).
- Commit on your branch and push the branch. Never push to `main`.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`, `agent-skills:security-and-hardening`, `agent-skills:code-simplification`

## Done when

- `pytest joybot-engine/tests/test_secretscan.py`: the phase's "Check" lines; Re-check 2's findings 1 to 5 each as a test seen failing first; the files Re-check 2 lists as wrongly refused each pass (made at test time); the two worst-time inputs under a second at 320 KB and linear at 25 MB by CPU time; show the last lines.
- The whole add-on suite compared with `origin/main`'s in the same place: nothing fails that passes there.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as the ruling corrects it; owner module, files and check unchanged. Where the brief is silent:

- **Members are searched, not judged.** A zip member, a PDF stream and a PNG chunk are searched in the three readings and opened when they are themselves a zip, a PDF or a PNG; only a file of the pack is refused for having no named kind (ledger (2) and (3): the archive is the named kind). So an xlsx with `printerSettings1.bin` or a docx with an EMF picture passes. Debt: a `.gz` or `.7z` inside a zip is searched as it is, not opened.
- **A zip that cannot be opened refuses** (a locked member, a broken archive, a method the standard library lacks): an archive's members are where its content is, and real Office files always open. A PDF stream or a PNG chunk that cannot be opened is searched raw and the file passes, as (c) says.
- **The budget** is the old one (64 MB a member or stream, 100 MB a pack, 10 000 members) plus 32 levels of nesting (a zip that holds itself would otherwise recurse without end); past it the file is refused, as before.
- **The two-byte readings** are made by the standard library's UTF-16 decoder at both byte alignments, little- and big-endian, then each read as one byte per character (`latin-1`, other characters as `?`): exact for every key shape and cheap on files that are not UTF-16. The Vault's match call gets each reading's decoded text whole (its own time is stage 5's); the patterns run on 256 KB pieces overlapping by 8 KB.
- **Predictors** Sub and Up are undone with whole-row integer arithmetic; Average and Paeth row by row in Python, slow on big pictures, bounded by the deadline.
- **Left out:** an entry named `.git`, folder or file (a worktree's `.git` file is the same thing), and the three names compared without case.
- **Kinds by first bytes only:** a file's name no longer decides its kind, so a `.jpg` that is a PNG, or a text named `.pdf`, passes.

## Report

- **Built:** `secretscan.py` to the ruling: every file searched as plain bytes and UTF-16 LE/BE at both alignments; zip members (any depth to 32, within the budget), PDF streams (Flate, predictors 2 and 10-15, ASCII hex/85, `#` names decoded, a key written twice read each way, a stream that is a zip/PDF opened) and PNG text/pixels opened and searched; one list `NAMED_KINDS` passes, other binaries refused; `.DS_Store`, `Thumbs.db`, `desktop.ini`, `.git` left out into `Packed.left_out`; patterns on 256 KB pieces overlapping 8 KB, deadline in every loop and while packing. Code for "nothing left unexplained" deleted (JPEG/GIF/WebP walkers, zip byte accounting, name/bytes agreement, `MOST_PARTS`).
- **Interface for phases 5, 10, 14:** `pack(folder, chosen, *, vault_match, waived, most_bytes) -> Packed(findings, data, files, size, left_out)`, `.ok`; `Finding(path, inside, line, kind, waivable, id)` + `.sentence`; `check_text(name, text, vault_match)`; `unpacked(data)`; `SENTENCES`, `WAIVABLE`, `NAMED_KINDS`, `LEFT_OUT`, `VaultMatch`. New since 063: `Packed.left_out` (show it), `NAMED_KINDS`, `LEFT_OUT`.
- **Commands run:**
  - `pytest joybot-engine/tests/test_secretscan.py`: `314 passed, 2 skipped in 87.64s` (before: 236). Re-check 2's findings 1-5 seen failing on 063's code first (commit `6ead9e4d2c`: 63 failed).
  - Worst inputs, CPU: `jpeg-ff-run` and `pdf-filter-array` 0.02-0.06 s at 320 KB, 1.5 s at 25 MB; every 25 MB worst input 1.5-2.8 s; 24 MB of text 1.5 s; a PDF of 100 000 objects + 40 000 streams passes.
  - Whole add-on suite: branch `16 failed, 3376 passed, 51 skipped`; `origin/main` `19 failed, 3059 passed, 49 skipped`. Two branch-only names (`test_history_copies::...unsaved_work...`, `test_team_api::...clash_named...[paths1]`) flip run to run on main as well (4-5 of 7 fail alone in both trees); none is mine. Nothing imports `secretscan`.
  - `git diff --stat v0.23.1 -- agent gateway ...`: prints nothing. `ruff check`: all passed.
- **Tests changed, ruling of 23 Nov 2026 (084) as the reason:** PNG/JPEG bytes after the end; PDF stream not read to its end; unknown PNG chunk; zip bytes its list does not name; kind by name; PDF dictionary not read to its end (split: `#` names decoded / unopened filters searched raw); DCT stream with trailing bytes; unknown JPEG/GIF/WebP part; second zlib stream after IDAT (now opened); long PDF dictionary; `test_no_finding_and_no_log_line_holds_a_value` takes its `unreadable` from a binary of no kind, not a PNG. Each now: searched, passes, a planted key found.
- **Files changed:** `secretscan.py`, `test_secretscan.py`, `VERSION` (69), this brief.
- **Branch and commit:** `room/084-the-key-check-finds-accidents-builde-tsbd`, code `1acadf9028`.
- **Not done:** Windows-only, skipped here: the junction and alternate-stream tests; timing on Windows (limits are 5 s, Linux spends up to 2.8 s). Old `.doc`/`.xls` still refused (not in the ruling's list).
- **Surprising:** the walker's regex with groups lost the engine's fast prefix scan (1.5 s per 25 MB of plain text); plain literals fixed it. My first deadline test swapped the process clock and flaked once; replaced.
- **After review 090 (send-back 1):** a PDF's words are read: `TJ` arrays joined across kerning, `Tj`/`'`/`"` strings, literal and hex, escapes undone, searched as `words`; words in a font's own codes (`/Identity-H`/`-V`, or bytes no code page reads) give one finding `pdf-words`, waivable per file as it is (id keyed on the file's bytes); a Vault value stays unwaivable. A PDF or PNG stream past the opened budget is left unopened and passes; zip members still refuse. Left-out names checked in every part of a path, any case, trailing dots and spaces. Fixed bytes in the unknown-binary test; the "passes" test plants and finds a key in all four cases. Vault asked in cp1252 too; clock read before and during the Vault's answer and every MB of an Average/Paeth row. The second big-endian reading stays: it alone finds a fixed-length key at an odd place at the very end (comment and test). `pytest test_secretscan.py` three times: `338 passed, 2 skipped` each (101-105 s). The 20-screenshot PDF costs ~5.7 s CPU (search of 93 MB opened). Not done: a ToUnicode decode (the finding asks instead); 600 000 tiny streams still ~10 s, inside the deadline.
- **After the re-check of 090 (send-back 2):** inline pictures skipped by forward finds of `BI`, `ID`, `EI` (the old pattern took 5.6 s at 40 KB, the reviewer's input over 10 min before I stopped it); the word reader is a forward scanner too (its pattern was quadratic on `(\(\(\…`: 1.4 s at 20 KB, 5.6 s at 40 KB on `a5bad6990a`, 0.01 s now); `_distinct` keeps 4 values (was quadratic on a key written thousands of times); dictionary tokens all counted; `name()` joins a list. `pdf-words` only when shown text goes through an Identity font or over half the shown strings are unread (ligatures raise nothing). Pictures (`/Subtype /Image`, PNG pixels) have their own 100 MiB pool, `MOST_PICTURES`; a non-picture PDF stream past the budget gives `pdf-part` (waivable, own sentence). Six 16.5 MiB pictures then a page with a key: found. `test_secretscan.py` three times: `352 passed, 2 skipped` (113-121 s each).
- **Why no other pattern on input can go quadratic** (each runs on a piece of at most 272 KB, or once per file, and the clock is read per piece, per token or per find):
  - key shapes (`_SHAPES`): each starts with its own letters; a success consumes its run, a failure stops within a fixed count (`{20,}` succeeds once 20 are there; the password shape's parts are possessive and capped at 64/128).
  - `_DOT_JWT`/`_JWT_REST`: literal start, possessive; the backward read per dot is capped at 4096 bytes. `_ELEVEN`, `_BOT_DIGITS`, `_A_DIGIT`: fixed windows inside one match.
  - `_NAMED`: name part capped (32+16+16), value possessive and consumed by the match; `_LINE_START`/`_LINE_REST` read at most 128/64 bytes per match.
  - `_RANDOM`: possessive, capped at 256; tried only at `=` and `:`.
  - `_REFERENCE`, `_NAME_OF_SOMETHING`, `sha\d+-`: once per value, a value is consumed by its match; no nested ambiguous repeats.
  - walker (`_PDF_WALK` plain literals, `_PDF_ANGLES`, `_PDF_COMMENTS`): runs read at once, the walk only goes forward; an unclosed string or hex string turns that sign off for the rest.
  - `_PDF_STRING` via `_pdf_string_end`: runs of brackets at once; called once per closed string, and an unclosed one ends strings.
  - `_PDF_LEX`, `_PDF_HASH`: at most `MOST_DICTIONARY_WORDS` tokens; the hex token stops at its first non-hex byte, a run with no `<` in it.
  - `_PDF_SHOW`, `_PDF_HEX_REST`, `_PDF_ESCAPE`: forward scanner as the walker; escapes undone once per string.
  - `_PDF_STREAM_END`, `_PDF_INT`: fixed windows. `_Next`: each find starts past the last.
  - `_CONTROL`, `_UNREAD_BYTE`, the hex/base85 clean-up subs: one pass each.
  - not a pattern but checked: predictor Sub/Up are O(w log w) per row with integers; Average/Paeth one pass with the clock every MB.
- **Next change:** easier: one list, one opener per kind, members searched not judged. Debt (owner `secretscan.py`, revisit when the Owner asks for more than accidents): text in a PDF's embedded-font codes (a page printed from a browser) is not found, the largest accidental gap left; a key Word splits across two runs; `.gz`/`.7z` inside a zip searched unopened; Average/Paeth predictors run ~0.3 s/MB, so a PDF of huge PNG-style pictures can end in `too-slow`.

## Verification

(The orchestrator writes this.)