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

## Report

## Verification
