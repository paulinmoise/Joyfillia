# 388: no key goes online unseen with "Share them"

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3 (keys; what leaves the computer cannot be taken back)
- **Way of working:** turn-based
- **Runs on:** Opus 5.6 (`claude-opus-5-6`), high effort, cloud (why: no Windows needed to build; the computer is held by the whole suite)
- **Base:** `origin/joint-191` (everything built on 1 January with brief 386, joined, not merged to `main` yet)
- **Approach first:** yes: write it under "Approach" (files, slices, risks, the tests you will see fail first, a picture of the question beside JF-11), push, and stop until it is approved

## Goal

"Share them" in Save and share sends every save to the folder's online copy, and no file in them is looked at. A Save, and the first save Joyfillia makes, take in `.env` and key files like any other. So a person's keys go online at the first Share without a word. After this job the person is told before anything is sent, by file, and nothing goes unless they say so.

The rule belongs in `history_online.py` (what goes online, and when); what looks like a key is `secretscan.py`'s alone, as `publish.py` already asks it. Does it solve today's problem; does it make the next change easier.

## Read first

- `joybot-engine/addon/joybot/history_online.py` (`share`, lines 200 to 250), `history._run`; `secretscan.py`; how `publish.py` asks it and says what it found, and its dialog (drawings JF-26 to JF-30, "Share to the web with the key check's finding")
- `apps/desktop/src/plugins/joybot/shell/SaveAndShare.tsx`, `history.ts`, `design/screens/JF-11-save-and-share.png`
- The card of an Agent's own `git push` (`outside.py`, `handoff.py`, `approvals.ts`)
- [The code standard](../../engineering/code-standard.md), parts 1 to 4

## In scope

- `history_online.py`, its door, a new pure file if the rule needs one, `SaveAndShare.tsx` and its words, tests
- One proposal picture in `docs/process/daily/`

## Not in scope

`secretscan.py`'s own rules (a fault in them is reported). `history.py`, Undo all, bringing back a save, copies (briefs 384 and 385 change them now). Taking a key out of saves already made. The engine's folders, existing tests, CI config, "Done when", `VERSION`.

## Constraints

- **Ruling of the orchestrator, to build by:** everything that would go is looked at: each version of each file in every save that is not online yet, not only the files as they are now, for a key saved and then deleted goes online too. What is found is said by the file's name, the kind and the save, never by the key itself, on no screen, in no log, in no error. The person may go on knowing it ("Share anyway"); the yes holds only for what was shown: a later save, or another finding, asks again. Names that are nearly always keys (`.env`, `id_rsa`, `*.pem`, `*.pfx` and their kin) are said even when nothing in them could be read as one.
- What cannot be looked at (too large, packed, not text, out of time) is said as not looked at; it never passes in silence and never blocks for ever.
- git is run only through the add-on's own way of running it. No walk or look happens on the 4-second reading of the panel; only at the press.
- Say what it costs on 200 saves of 5,000 files, and how long the press waits (`LONG_WAIT_MS`, `long_acts.py`).
- Plain, true sentences; never the word git. No new dependency. The documents name no other product.
- An Agent's own push raises a card today. Say in the approach whether the same answer can stand on that card from the same function, and do it if it is small; else write the words for known issues.

## Threat note

An honest person who never heard of `.env`; an Agent that saved a key into a file with an ordinary name; a key in an older version only; a key in the save's own line, in a file's name, in a branch's name; a file that changed between the look and the push (the saves looked at are the ones pushed: prove it by their ids); a history with thousands of saves; a binary that holds a key; a copy's saves merged in. The look must not itself spread the key: no temporary file left, nothing in the store, nothing in the log.

## Your machine

A Linux sandbox. The add-on's tests need Python 3.12 or later with SQLite 3.42 or later; the screens' tests need the pinned node and pnpm, then `pnpm install --frozen-lockfile` at the root. Such tools go into your own sandbox, never into the project. Run only the test files of what you change, `ruff`, types and lint; the whole suite runs on Windows afterwards. Keys in tests are made up and put together in the test, as the existing ones do, so no scanner finds one in the files.

## Skills to load

`agent-skills:test-driven-development`, `agent-skills:security-and-hardening` (work on if your machine lacks them)

## Done when

- New tests, each seen failing first: each row of the threat note; nothing is sent when something is found and no yes came; the yes for one finding does not serve for another; the key never appears in an answer, a log or an error.
- The tests of `history_online.py`, its doors and the panel pass; `ruff check joybot-engine`, `pnpm run typecheck` and eslint on the changed files give no error; the engine diff (`git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"`) prints nothing.
- "Report", 30 lines at most. Push your own branch; never `main`.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change, or something outside the scope must be touched
- a secret or a permission is needed

## Approach

**State: approved 1 January 2027, with eight conditions (below).** Written 1 January 2027 on `90d0e9d078` (`joint-191`). Picture beside JF-11: [the proposal](../daily/2027-01-01-388-proposal.png). "Seen" was run here (Linux, git 2.56, Python 3.14) in throwaway folders; no product code is written.

**What I found**

- **Today's count can miss a save that goes (seen).** `share` counts what is not on any remote this computer remembers (`--not --remotes`). A mark left by another remote, or written by an Agent, hides a save: it said 2 where the online copy lacked 3. So the look asks the online copy itself what it has, at the address the push goes to (`pushurl` first).
- **Other ways a save hides from a walk (seen):** a replaced save shows other files than the ones sent (the walk turns replacing off); a false line of parents (`info/grafts`) hides older saves (the online copy turned that push down here, but that is its choice, not ours). For that one the parents are read from the saves themselves, and a save that is neither looked at nor online stops the press in words.
- **Pushing by id works (seen).** The save looked at went, a newer one made meanwhile did not.

**How it works.** One door, one press. `share(folder, yes=None)`:

1. Takes the tip's id, asks the online copy what it has, and lists what is missing there.
2. Looks at each missing save's own text (line, maker), the branch's name, every file name, and each version of each file once. A merge gives the files that are in neither side, so a copy's saves are covered.
3. Nothing found, everything looked at: pushes `<that id>:refs/heads/<branch>`, never the branch by its name. No question.
4. Otherwise sends nothing and answers with the question and a random id, held in memory for 10 minutes.
5. "Share anyway" sends that id back. It counts once, for the same folder, address, branch and tip. Anything else, a later save included, is looked at anew and asks again.

**Files**

- `share_look.py` (new, about 250 lines): what goes, what is said, which yes counts. The deciding is pure; git is handed in.
- `history_online.py`: `share` only; the ask and the push through `_run` and `_reach`, which takes a time limit.
- `secretscan.py`, **one public function, please approve:** `check_files(files, seconds)`, the same search and opening `pack` does, on bytes in memory. No rule changes. Without it the versions must be written to a folder for `pack` (spreads the key), a private name read (standard, rule 3), or archives and documents left unopened (`check_text`).
- Key-like names: `history.holds_secrets`, the one list, called and not edited. On this project's 25,144 files it names 12. Its cost: `.env.example` and `id_rsa.pub` are said too.
- `plugin_api.py` (the door takes `yes`), `history.ts`, `SaveAndShare.tsx`, `ShareQuestion.tsx` (new), words in `i18n/en/shell.ts`, tests.

**What is never repeated.** The key check gives a kind and a line, no value. A file name or save line that itself holds a key is not shown: "A file's name, in notes", "the save of 1 Jan, 11:42". Names pass `shown.visible`. Nothing goes to the disk, the store or a log.

**Not looked at, and said:** over 25 MB, a kind the key check cannot read, a file missing on this computer, out of time. Names and lines come first, then the smallest files, so what runs out is the largest.

**What it costs (measured here; Windows not measured)**

- 200 saves of 5,000 files, 9,975 versions, 37 MB: **3.7 s**, of which the key check 3.0 s. 3,000 saves, 30,490 versions, 114 MB: 10.7 s and about 260 MB of memory with everything read at once; the build reads in parts of at most 25 MB.
- This project's own last 209 saves, pictures among them, 13 MB: 8.5 s (1.6 MB a second). 11 findings, so a code project will be asked now and then.
- The press: asking at most 30 s, looking at most 30 s, the push what is left of 150 s (120 at most), 20 s to end it: 170 s, inside `LONG_WAIT_MS` (180 s). So no `long_acts.py`. Nothing is added to the 4-second reading.

**Slices, each with its test seen failing first**

1. `check_files`: the same findings as `pack` for text, two-byte text, a document, an archive; a time limit; no value in the answer.
2. What goes: a key in an older version only; in a merged copy; in the merge itself; behind another remote's mark; behind a replaced save; behind a false parent; 3,000 saves.
3. What is said: `.env` and `id_rsa` with nothing readable in them; a key in an ordinary file, a save's line, a file's name, the branch's name; a binary with a key; too large, unreadable, out of time.
4. `share` and the door: nothing sent without a yes; a yes used twice, for another finding, after a later save, for another folder, or made up does not serve; a save made between the look and the push stays here, proved by ids; the key is in no answer, log, error or new file.
5. The question on screen: "Do not share" is the solid button and takes the focus; Escape sends nothing; a second question replaces the first.

**An Agent's own push: not small, so for known issues.** Its card is made from the command's words before it runs; the push runs later, can name any branch, tag or address, and cannot be held to the ids looked at. Words: "An Agent's own push raises a card that does not say whether the saves hold a key. The Owner sees the command, not the files. Owner: `outside.py`. Revisit: when an Agent shares through a tool of Joyfillia's, which can call `share_look`."

**Risks**

- One more call to the online copy for each press that has something to send.
- A key hidden on purpose still passes: the key check's own written limit. Values in the Vault are not matched here, as in publish (known issues, "Not wired yet").
- An online copy that changes between the look and the push: the push is never forced, so it is refused as today.

**Base tests here:** `test_history`, `test_long_acts` 75 passed; `test_secretscan` 361 passed, 2 skipped; `test_history_online` 130 passed, 2 skipped, **1 failed before any change**: `…finding_6_a_push_the_online_copy_declines…` writes a hook without the run permission Linux needs. I leave it as it is. Screen tests not run: they need Node 26, which I set up for slice 5.

**Two questions.** Today's problem: yes, no key goes online unsaid. The next change: easier, since "what would go online" gets one owner that an Agent's share can call later.

**To approve:** the new function in `secretscan.py`; the question and its words as drawn; the known-issues words in place of the card.

### Conditions of the approval (the Boss, 1 January 2027)

1. `origin/joint-191` merged in first (385 changed the same panel). 2. Everyday kinds (pictures, films, fonts, documents) with no key share without a question; packed things that stay unread are said. 3. `.env.example` and its kin, and `*.pub`, are not said for the name alone when read and clean. 4. After a push by id the folder stands as after a push by name. 5. The number told is the number that went. 6. "No key was found in the rest" only when the rest was read. 7. A long list must be opened before "Share anyway". 8. The yes's id is never logged and is dropped once used or old.

## Report

- **Built:** "Share them" looks at every save the online copy lacks (each version of each file, file names, the saves' own text, a new branch's name). Nothing found: it shares, no question. Else nothing goes and it asks; "Share anyway" sends exactly the saves looked at, by id, once. Pictures of the real component: [built](../daily/2027-01-01-388-built.png).
- **Commands run** (Linux, Python 3.14, git 2.56): `test_share_look` 64 passed (new); `test_secretscan` 365 passed, 2 skipped; `test_publish` 86 passed after slice 1; `test_history_online` 130 passed, 2 skipped, 1 failed (also before my change: the hook without run permission); `test_history_plants` 1607 passed, 23 xfailed; `test_history` passed before the last commit, which does not touch what it tests; `test_import_cycles`, `test_long_acts`, `test_history_back` pass. Screens: `shell/` and `history.test.ts` 454 passed. `ruff`: all checks passed. Types: exit 0, its four parts run one by one (together they ran out of memory here). eslint: 0 errors, 1 warning. Engine diff: nothing.
- **Seen failing first:** 53 of the first 62 look tests fail on the old Share; each of the 9 that guard "no question" or "as before" fails when its rule is broken. I wrote the look before I ran them; the runs on the old Share came after.
- **Looked at, no question by kind alone:** png, jpg, webp, gif, svg, pdf, docx, xlsx, woff2, mp3, mp4, zip, sqlite, and mov, webm, avi, ogg, flac, wav, ttf, woff, ico. Opened: zip, docx, xlsx, pdf, png. Bytes searched only: the rest. **Said as not looked at:** rar, 7z, a locked zip, docx or pdf, old Office files (.doc, .xls), programs, unknown kinds, over 25 MB, a file not whole here, out of time.
- **Its limits, in silence:** a PDF whose words are in a font's own codes (as a browser prints them) counts as looked at, though those words are not read; a rar or 7z inside a zip is searched, not opened.
- **Cost:** 200 saves of 5,000 files 4.8 s, 3,000 saves 17.2 s, 75 MB of memory. Windows not measured. The folder is held during the look, so a merge pressed meanwhile is told to wait.
- **How often it asks:** this project's last 174 saves gave 11 findings, most in tests and the key check's own code. `sk-` inside a word ("desk-", "task-", "risk-", then 20 letters and a digit) read as a key: mended in the last slice, below. Names already online are not asked about again.
- **`shared` keeps its old meaning** (what this computer counted): two existing tests hold it and no screen says it. The question carries the true number, `saves`.
- **Files:** `share_look.py` (new, 510 lines), `history_online.py`, `secretscan.py` (`check_files`, one search with `pack`), `plugin_api.py`, `history.ts`, `SaveAndShare.tsx`, `ShareQuestion.tsx` (new), `shell.ts`, tests.
- **The standard:** owners: `share_look.py` what goes and which yes counts, `secretscan.py` what looks like a key. Rules touched: 1 to 5, 7, 8, 13, 16, 19, 20, 29, 30, 32. `history_online.py` reads private names of `history.py` as before (debt 6), and a few tests patch a clock or a limit (debt 15). `VERSION` not raised (yours). Today's problem: solved. The next change: easier, an Agent's share can call the same look.
- **Known issues, words 1:** "The panel's count of saves only on this computer can be too low: it counts by what this computer remembers of every online copy. Share asks the online copy itself. Owner: `history.py`, `_saves`. Revisit: when the count is next touched."
- **Known issues, words 2:** "An Agent's own push raises a card that does not say whether the saves hold a key. The Owner sees the command, not the files. Owner: `outside.py`. Revisit: when an Agent shares through a tool of Joyfillia's, which can call `share_look`."
- **Known issues, words 3:** "Share does not match values kept in the Vault, and does not say that a PDF's words in a font's own codes were not read. Owner: `share_look.py`. Revisit: with 'Not wired yet'."
- **Not done:** not seen in the real app, on Windows, or against a real online service.
- **Last slice, a name is not a key:** `_a_name` in `secretscan.py` joins the old rule and the new one with an "or". What follows `sk-` is a name when it holds no digit at all (the old rule whole, so capitals still pass), or when every part between hyphens is small letters only or at most four digits only. All else is a key, a double hyphen too. What stands before is not asked.
- **Its tests:** ten names failed before the rule and pass now. 2,000 made-up keys in 12 forms, after a letter and after an escape, are all found; they passed before the rule too, so I broke it five ways in a copy, and each break failed a test. `test_secretscan` 379 passed, 2 skipped, 2 failed (next line); `test_publish` and `test_unpack` 161 passed; `test_share_look`, `test_phone`, `test_vault_match` 272 passed; `test_cloud_pack`, `test_sync` 230 passed; `test_health`, `test_library`, `test_mail_server`, `test_shelf` 511 passed. `ruff` passes, engine diff empty.
- **One old test needs your yes:** `test_a_pdf_dictionary_with_a_key_written_twice_is_searched_under_each_reading` (both cases) fails, because its made-up key is words and four digits, a name by your rule. I did not touch it. One more zero at the end of that key (line 1065, `0000` to `00000`) passes both cases; tried in a copy only.
- **The chance that a real key falls through** (worked out for random letters, 20 after `sk-`): the new half adds none when the key has letters and digits only, and about 1 in 600 million when `-` and `_` may stand in it. The old half, which you asked to keep, already lets through about 3 in 100 at 20 letters, because a random key may hold no digit, and about 1 in 4,000 at 48. That is not new, and it is the larger hole.
- **Of the 11 findings 10 are left** (same saves, old rule and new). The one that went was "desk-" in `test_share_look.py`. None of the 10 is an `sk-` name: with that shape switched off the same 10 stand. Six are files named as a key's place, four are other shapes of key, in tests and in brief 378. So on this project the question will still come.
- **Branch and commit:** `room/388-no-key-goes-online-unseen-bydv`, code up to `d5d0a5271b`; the last slice `0b7749a451`, on `origin/joint-191`.

## Verification

1 January 2027, the Boss.

- Read, whole: the add-on's diff, the screen's code, the Report, the picture of the built question. In scope; no new dependency, no key, no test changed. What goes is asked of the online copy itself; the saves sent are the ones looked at, by id; the yes is used up by one press; no row can hold a key's value. The eight conditions are met.
- Joined on `joint-191` (`09ac011d914`), no conflict.
- Sent on, in the same brief: the false alarm on "desk-…" in `secretscan.py`.
- **Not run here:** every test, types, screens, the real app (the computer is held by the whole suite of 190). Owed: my Windows run, a share to a real online copy on the walk.
- Waits for: review by another model (392).
- The last slice read and joined (`2745640a21c`). The old PDF test's made-up key ended in four noughts, so by the new rule it was a name; I gave it a fifth. What the test checks is the same.

**On Windows, night of 1 to 2 January 2027, the orchestrator; code `93eade8474b`, and `80b8a804248` for what was mended.** Every file of this work was run alone: `test_history` 129, `_undo` 54, `_back` 52, `_line_ends` 138, `_holds` 48, `_copies` with `copies_found` 190, `_online` 152, `_lock` 28, `_plants` 1,448 (19 xfailed), `share_look` 137, `secretscan` 387, `team_api` 117, `team_reports` 101, `session_copies` 46, `unsaved` 155, `api` 138, `notes` 116, `system` 83: no failure is left. The first run had 16 failures: one was a fault of the app (a copy that holds a folder with its own history could not be thrown away, mended), fifteen were the tests’ own, all mended; the mended tests were run again, not their whole files where the file is long. Types 0, lint 0 errors, 2,765 screen tests, build 0. Merged as `e1572d6a719`, `VERSION` 191. The whole suite over it runs the same night: see [what is built](../../engineering/what-is-built.md).
- **On the real app, 2 January,** with an online copy on this computer: a made-up key in two saves. "Share them" sent nothing, named file, line and both saves, with "Do not share" in front. "Share anyway" sent it; "Get the latest" brought in another person's save.
- **Not run:** a real online service and its sign-in.
