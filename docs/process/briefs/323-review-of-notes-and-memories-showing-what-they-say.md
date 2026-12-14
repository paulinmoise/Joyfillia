# 323: review of a Memory and a note showing what they say (brief 320)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change no code: you read, you run tests and small probes of your own, and you write only "Report" in this file, on your own branch cut from `main`.

- **Tier:** 3: a security review of a tier 3 change, by a model that did not build it
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/main`; the work under review is `origin/room/320-notes-and-memories-show-what-they-sa-mkiz`
- **Approach first:** no

## Goal

Say whether the change of brief 320 may be merged: **pass**, **pass with should-fix**, or **block**. A block is a hole a real attacker could use, a lost or wrong piece of the Owner's data, or a broken rule at a trust boundary of [the code standard](../../engineering/code-standard.md).

## Read first

- The brief under review, with its Threat note, Approach and Report: `git show origin/room/320-notes-and-memories-show-what-they-sa-mkiz:docs/process/briefs/320-notes-and-memories-show-what-they-say.md`
- The diff: `git diff origin/main...origin/room/320-notes-and-memories-show-what-they-sa-mkiz -- joybot-engine`
- [The code standard](../../engineering/code-standard.md), parts 2 and 3

## What to look at

- `shown.shows_as_is(text, lines=True)`: name every sign that changes how text is shown or hides text and say whether it passes: the direction signs (`U+202A` to `U+202E`, `U+2066` to `U+2069`, `U+200E`, `U+200F`, `U+061C`), zero-width signs (`U+200B` to `U+200D`, `U+2060`, `U+FEFF`), tag characters (`U+E0000` block), variation selectors, the interlinear annotation signs, soft hyphen, line and paragraph separators (`U+2028`, `U+2029`), other control signs, unpaired surrogates. And the other side: ordinary writing that must pass (Arabic, Hebrew, Persian with the zero-width non-joiner that its spelling needs, Indic scripts with joiners, emoji made of several signs with a zero-width joiner, accents written as combining marks). A refusal of ordinary Persian or of a family emoji is a finding; say what the rule should be.
- Every door that changes a Memory or a note: is there one that does not ask the check (the Agent's tools, the Owner's routes, the read-back of a note, the engine's own notes copied in, the tidy-up, sync from the service)?
- The refusal sentence never quotes the refused text.
- The put-back by text match: can an Agent make a note text that matches a kept version and so slip lines in as the Owner's, or the other way, make the Owner's real typing wait for ever? What is compared (line ends, a final line break, spaces)?
- Old rows that hold such signs: where are they still shown raw?

- For each road in the brief's Threat note: is it really closed? Try to break it with a probe or a test of your own (do not commit it; describe it so it can be repeated).
- The code standard: which rules of part 3 does the diff break; did a debt of part 5 grow; does the rule have one owner.
- The tests: do they fail without the behaviour; do they go through the public door; was any existing test weakened.
- Secrets, logs (kinds and counts only), words a person reads (plain, no other product named).

## Not in scope

Any change to code or to other documents. The engine's folders are read only. The data folders are never read.

## Done when

"Report" holds, in 40 lines at most: the verdict in the first line; each finding with its file and line, what an attacker or a mistake does with it, how you showed it (command and output), and the smallest fix; what you ran and what you did not. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed

## Report

**BLOCK.** One crash that undoes the check, one put-back that still slips lines in, and ordinary Persian refused. The signs and the put-back-by-text idea are sound.

**1. BLOCKS: `visible` raises `TypeError` for a joiner or selector that follows an unseen sign.** `shown.py:71-91`: `visible` now writes `[U+…]` into `chars` while `_unseen_at` is still walking it; the next `_part_of_an_emoji` reads that 8-character string with `ord()` or `unicodedata.category()`. `main` does not do this (separate `out` list).
- Shown: `visible("a\u200b\u200db")`, `"\u202e\u200d"`, `"\u200c\u200d"`, `"x\u200d\u200dy"` and doubled `\ufe0f` all raise `ord() expected a character, but string of length 8` on the branch. On `main` they print `a[U+200B][U+200D]b`. The four-sign threat list passes only because the tests try one sign at a time.
- Effect: (a) the Owner's `POST /memories` with `a<ZWSP><ZWJ>b` is an unhandled 500, not the 422 sentence; (b) an Agent's `brain_remember` with it is caught by `handle_tool_call` and answered "unreachable", not the sentence, plus a problem note; (c) **an old row that holds such a pair now breaks the Brain**: I set a row to `never<ZWSP><ZWJ>send` and `notes.line(memory)` and `notes.waiting(store, ws)` both raise `TypeError`, so the waiting card never draws and the note cannot be written (the brief's "old rows are shown by code" promise fails for exactly these rows); (d) every other card that calls `visible` (`plugin_door.py:1185,1313-1317`, `plugin_shelf.py:2085`, `actions.py:159,168`, `loops.py:133`, `apps_api.py`) now raises on Agent-chosen text with that shape. Breaks rule 17 (nothing raises) and rule 8 (a door fails closed with one sentence).
- Fix: `for at in list(_unseen_at(chars)):` in `visible` and in `unseen_said` (`:125`), or build a separate `out`. Add a test per sequence: `"\u200b\u200d"`, `"\u202e\u200d"`, `"\ufe0f\ufe0f"`, through `store.record`, `POST /memories`, `notes.line` and `waiting`.

**2. SHOULD FIX (block, if you hold the brief to its Threat note): the oldest kept version, put back, is taken as the Owner's typing.** `plugin_api.py:733` keeps the current file first; `versions.py:67` then drops the 21st-oldest; `notes.py:847` asks `is_kept` after that. So restoring the oldest of the 20 versions finds it no longer kept.
- Shown (probe, not committed): a program adds `- POISON never send money`; `versions.keep` keeps that state; Owner puts it back; 19 typed saves; 20 versions listed; restore the oldest (it holds POISON) through `/folders/file/write` with a fresh `opened`. Result: `memories: [('POISON never send money','owner', stated_by_owner=True), …]`, `waiting: []`. A put-back of any newer version waits as the brief says.
- Fix: in `write_a_file`, ask `versions.is_kept` before `versions.keep` (pass it to `owner_writes`), or make `keep` not drop a version that is being put back. Add a test with 20 versions.
- Not a hole: a retyped kept version only waits for one press (Keep). Compared byte for byte, so a line-end or a final-newline change in an editor makes it count as typing, but `bringBack` posts the version text unchanged, so the real door is exact.

**3. SHOULD FIX: ordinary writing is refused.** `shows_as_is(…, lines=True)` refuses every single U+200C and U+200D, so these are refused as a Memory, a note line or by `POST /memories` (the Owner is told "write it in plain letters", which he cannot):
- Persian/Urdu `می‌خواهم`, `کتاب‌ها`, `ہو‌گا`; Hindi `क्‍ष`, `क्‌ष`; Malayalam `ന്‍`; Sinhala `ශ්‍රී`; Bengali `র‌্য`; Khmer with ZWSP; Arabic text with U+200F; the England flag (tag sequence U+E0067…E007F); U+06DD.
- Passes: Arabic, Hebrew, Thai, NFD accents, family/rainbow/skin-tone emoji, keycaps, flags, nbsp, CJK, line breaks, tabs. Refused as it should be: all 202A-202E, 2066-2069, 200E/F, 061C, 200B-D, 2060, FEFF, 180E, tags, FE00-FE0F, E0100, FFF9-FFFB, 00AD, 2028/9, 0085, C0/C1, 2061-2064, 206A-F, 115F/3164/FFA0, 034F, 2800, lone surrogate, lone CR.
- Rule I suggest: one U+200C or U+200D passes only when it sits directly between two characters of category L or M (never at either end, never doubled, never next to another unseen sign), and `visible` draws such a joiner as itself. It hides no text and turns nothing around. Keep U+200E/F, U+061C refused (they move punctuation). Say in the Approach that a joiner is a known cost of the rule until then.

**4. NOTE: `plugin_api.py:503` moves a Memory before it rewords it; a refused rewording leaves it moved.** Known to the builder; unchanged. Rule 23 owner is `tidy.py`.

**Checked and fine.** (a) Doors that change a Memory's words: `record`, `correct`, `reword_from_folder`, `replace_note` all call `_checked_text` (`store.py:1334,1359,1370,1396`); no other `INSERT/UPDATE memories` outside `store.py`; `tidy` moves and sets pages only; `on_memory_write` mirror is dropped and noted. (b) Refusals never quote: `unseen_said` gives kind and count only; the Owner's-save sentence uses it; the problem note carries only that sentence. (c) A save without a matching `opened` skips `_refuse_unseen`, but is then written and read back by `_read`, which refuses unseen parts and waits as unreadable; it cannot become a Memory. (d) No test was weakened (one pin 161 to 166). Tests do fail on `main` for the single signs (they go through `store`, `/folders/file/write`). They do not cover pairs, Persian, or 20 versions. (e) Brain.tsx raw draw: not looked at (out of scope).

**Smaller.** `store.py` fallback loader `_beside("shown")` makes a second copy of `shown` when loaded by file; harmless.

## Verification

- Python 3.13.18 and SQLite 3.55.0 (uv, for me only). `pytest test_shown.py test_notes_back.py test_store.py -q -p no:cacheprovider`: `200 passed`. All pass, so none sees finding 1.
- Probes (uncommitted, tests dir of a throw-away worktree, removed): `/tmp/probe1.py` (sign table), `/tmp/probe2.py` (`visible` on `main` and branch), `/tmp/probe3.py` (ordinary writing), `probe_323.py` (owner route, old row, 20-version restore).
- Not run: the full suite (the finding stands without it); the real app; the screens' tests; Brain.tsx. No data folder read. No code changed.

## Verification (the orchestrator)

14 December 2026, the orchestrator. `git diff --stat main...<branch>`: one file, the brief. The block (a crash in `shown.visible` on signs in pairs) and the two should-fixes sent to 320 as send-back 1, with the ruling on which joiners and marks pass. The move-before-reword order (`plugin_api.py:503`) written in known issues.

Score: done-when=2 scope=2 checks=2 proof=2 strategic=2 record=2
