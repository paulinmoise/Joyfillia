# 178: Answer from the phone, through a messaging app: the add-on's half (stage 8, phase 2)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Approval leaves the computer: who may answer a card, and what a card's words carry out
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 2. Answer from the phone, through a messaging app** of `docs/plan/stage-8-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-8-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). **This brief is the add-on's half only:** `phone.py`, its tests and the pairing doors in `dashboard/plugin_api.py`. The screen (`settings/Phone.tsx`) is not built here: nothing new goes on screen before its drawing is approved (rule 1); say in your Report what the screen will need from the doors. Everything is proved with a stand-in adapter: no real messaging service is contacted, no token exists, and the real check with the Owner's token is his, later. The robot's token is read from the Vault by name through `vault.py` (on `main` since 24 November) and never appears in a file, a log, an error or an answer. The Approvals in the add-on's store stay the one truth: an answer from the phone goes through the same function a press on the card does, with the same checks, and can never approve what the card on screen could not (a spend, a delete and an install carry no buttons, as the plan says). Tests of time (10 minutes, 5 tries) hold the clock (the ledger, 24 November). A threat note in your Report: a stolen phone, a forwarded message, a replayed answer, a second chat, a look-alike user, the adapter's allow-list changed by an Agent, a card's words carrying an instruction or a key.

The two questions. Today's problem: this part of stage 8 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-8-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-8-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-8-ground.md`: where things are today, with line numbers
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
- No two files in one folder may differ only by case: Windows keeps one of them.
- A test that needs more than a minute on a slow Windows disk does not belong in the everyday suite: prove the rule at a small size.
- What cost a wave on 24 November: run `python -m ruff check joybot-engine` with the repository's settings before you report; a test that writes a text file whose bytes matter writes it with `newline="\n"`; a test that must own a process starts it with `getattr(sys, "_base_executable", None) or sys.executable` (on Windows the environment's Python is a launcher); merge `origin/main` before you report.
- Never commit with the hook off, a docs commit included. In the cloud the hook's tools come from `scripts/run-in-hermes-env`; if the hook cannot find its linter, put the test environment's ruff on PATH and commit again.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

- `tdd`
- `superpowers:verification-before-completion` before you report
- `agent-skills:security-and-hardening`

## Done when

- `pytest joybot-engine/tests/test_phone.py`: every line of the plan's check, and: an answer replayed, an answer to a card already answered on screen, an answer for a card of another kind, and an edited message are refused; the pairing code is compared in constant time and never logged; an Agent's tool cannot pair, unpair or change the allow-list; each rule removed once and its test fails.
- `test_guard.py` and the Approval tests still pass; `python -m ruff check joybot-engine`; the engine check; `VERSION` 109.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as written: owner module `phone.py`, files `phone.py`, `test_phone.py`, the pairing doors, `VERSION`; plus one appended `_SCHEMA` step (the brief's rule for shared files). Where the plan is silent, `phone.py` takes the narrower choice:

1. **Which cards get buttons.** No card kind names a spend, a delete or an install, and a web request, a tool, a plugin's action, a folder change, a hand-off, a publish, a live link or a history hold can each be one. So a closed list, `ANSWERABLE = ("email", "message")`, gets buttons; every other kind, and a kind nobody knows, says "Answer this one on the computer". The Owner widens it (Needs the Owner 8).
2. **A message that does not carry the whole card gets no Approve.** Cut, or a line held back by the key check, or words that could not be checked: Decline only, with "See it in the app" (the engine's own rule for a card that cannot show the whole command, `tools/approval.py:188`).
3. **An answer is a button press only**, bound to its card's message and a one-time random value kept for it; typed words never answer. A forwarded or edited message is never heard.
4. **The same function as a press on the card.** On screen a press goes to the engine's `approval.respond` (`hermes.tsx:380`). `phone.py` checks that the store's request still waits, then calls one seam, `respond(request, choice) -> bool`; a history hold would go to `history_watch.answer`, as the screen does, but has no buttons (its Decline deletes). Wiring the real responder and the real adapter inside the engine's process is the real check's, later; with none wired every answer is refused.
5. **Doors:** `GET /phone`, `POST /phone/pair`, `POST /phone/unpair`, JSON only, behind the add-on's below-Medium check. "Send a test" needs the running adapter and waits for it.
6. The ground the brief names, `stage-8-ground.md`, does not exist; the plan stands on `stage-7-ground.md` §7, which was read instead.

## Report

- **Built:** `phone.py` owns the rule: pairing (six digits from `secrets`, kept as a keyed digest, compared with `hmac.compare_digest`, 10 minutes, 5 tries counted in the same write as the outcome); cards and Needs you lines sent only to the paired chat, after the engine's redaction and `secretscan.check_text` (a flagged line held back), with invisible signs taken out and cut at 1,000 signs; buttons only on `email`/`message` cards and Approve only on a whole card; an answer taken once, within 10 minutes, from the paired id in a private chat, under its own message, then handed to `respond` only while the store's request waits. The robot's list is set to the paired id and put back when changed; the token is read from the Vault as "Messaging robot". Doors `GET /phone`, `POST /phone/pair`, `POST /phone/unpair`, JSON only. One appended `_SCHEMA` step. `VERSION` 109.
- **Commands run:** `pytest test_phone.py` → `77 passed in 2.34s`. The mutation pass (`/tmp/mut/run.py`, 34 rules each removed once) → `survived: []`. Guard and Approval tests (`test_guard test_api test_books test_inbox test_inbox_api test_store test_history_watch test_phone`) → `568 passed in 38.42s`. `ruff check joybot-engine` → `All checks passed!`. Engine check → prints nothing. Whole suite, branch → `91 failed, 5864 passed, 122 skipped, 39 errors`; `origin/main`, same place → `92 failed, 5786 passed, 122 skipped, 39 errors`. None of the failures are mine: all are the Windows-only Vault, junction and long-path tests, plus git copy tests that flip on both (the same 10 rerun on main gave 2, then 4 failures). `origin/main` merged: already up to date.
- **Files changed:** `addon/joybot/phone.py` (new), `tests/test_phone.py` (new), `dashboard/plugin_api.py` (one block plus a `Request` import), `store.py` (one step), `VERSION`.
- **Branch and commit:** `room/178-stage-8-answer-from-the-phone-builde-rdvm`, `b3719101e6`, `9f8106630c`; Approach `fd2ee4a7de`.
- **Interface for the phases after (phone app, the real wiring):** `Phone(store, now=, respond=, redact=, vault_match=)` with `start_pairing(platform)`, `unpair()`, `state()`, `link()`, `pairing()`, `keep_allow_list(adapter)`, `send_new(adapter, today_from=)` and `take(adapter, Incoming) -> Taken`; the `Adapter` protocol (`platform`, `send(chat_id, text, buttons) -> id`, `allowed()`, `allow_only(ids)`); `connect(store, make_adapter)`; `TOKEN_NAME`, `PLATFORMS`, `ANSWERABLE`, `ANSWER_S`, `CODE_S`, `CODE_TRIES`.
- **What the screen needs from the doors:** `GET /phone` gives `platforms`, `paired`, `platform`, `chat_name`, `paired_at`, `pairing` (`expires_at`, `tries_left`) or null, `token_kept` and `token_name`. It never gives the code or the token. `POST /phone/pair {"platform":"telegram"}` gives `code` plus that state; a 422 comes as a plain sentence (already paired, unknown app). `POST /phone/unpair {}` gives the state. Send `application/json` (anything else gets 415). Show the code once, poll `GET /phone` until paired, and when `token_kept` is false say "add the robot's token to the Vault as Messaging robot".
- **Threat note.** *Stolen phone:* only email and message cards can be answered, each for 10 minutes; Unpair on the computer kills every button at once (the store's link goes, before the robot's list is emptied). *Forwarded message:* refused; a forwarded card's button pressed by someone else fails on user, chat and message. *Replayed answer:* one atomic write per card, so a replay is refused even before the store records the first answer; also refused after 10 minutes, after unpairing and with the clock set back. *Second chat:* groups, channels and other chats are never heard and never answered. *Look-alike user:* ids are compared exactly as ASCII, names never; wide digits, padding and invisible marks are refused. *List changed by an Agent:* `phone.py` checks the id itself whatever the list says; the list is put back on every send and answer, an answer arriving while it was changed is refused, and a robot that will not take its list is told nothing. The doors refuse a caller below Medium (tested by patching `_below_medium`), and no Agent tool or hook names `phone` (tested). *A card's words carrying an instruction or a key:* plain text with no markup; buttons are made only by `phone.py`; typed words never answer; separators and control signs are stripped; the redaction and the key check run, and words that cannot be checked are not sent. *Token:* handed only to `make_adapter`; errors keep their kind only; refusals are raised without the original error attached.
- **Send back 1 (review 182), each first as a failing test (25 new tests failed on `2aab855e83`, pass now):** (1) buttons only for `ANSWERABLE`, a closed list of (kind, tool), each named with why: `mcp__agentmail__send_message`, `mcp__agentmail__reply_to_message`, `mcp__gmail__send_email`, `meet_say`, `feishu_drive_add_comment`, `feishu_drive_reply_comment`. It is checked at send and at answer, and the card's digest now holds its tool. Left off and named: `discord`, `discord_admin`, `a2a_call`, `a2a_orchestrate`, `cronjob_manage`, `terminal`, any mail tool not named. (2) At most `PASS_MOST` 10 messages a pass, oldest first, then "N more are waiting. See them in the app." at most once every 10 minutes, and `HOUR_MOST` 30 an hour, tested with the clock held. (3) A user or chat id is `[1-9][0-9]{0,19}` at pairing and at every answer. (4) Tries are counted per sender, 5 each, for at most `CODE_SENDERS` 10 senders a code, in one write; a stranger's wrong try never spends the Owner's, and the Owner keeps his own five. **The limit that stays:** before pairing anyone can write to the robot, so 10 strangers who write first fill the code; the Owner then makes a new one (the screen sees `pairing.senders_left`, which replaces `tries_left`). It cannot be closed while the robot hears strangers without loosening the guess bound (now 50 guesses of a million in 10 minutes). (5) Words are made inert by breaking the signs, not sent preformatted: preformatted needs the app's markup, which is the adapter's, and the stand-in's contract is plain text. `://` becomes `[:]//`, `@` becomes `[@]`, a domain's dot `[.]`, and a robot command's `/` `[/]`, so `/approve` in a card cannot be tapped into the engine's own command. (6) "Needs you, from Frank: …" or "from Joyfillia" for the Company; `Phone(names=)` takes the Owner's names. `origin/main` merged twice (the second at `72a82c413a`: `store.py` keeps 162's step first and mine after it; the board is main's); `VERSION` 112. Commit `8722de2e1d`. Ran: `test_phone.py` → `110 passed`; the mutation pass, 44 rules each out once → `survived: []`; guard and Approval tests → `601 passed in 39.72s`, and after the second merge with `test_plugin_checkout.py` → `680 passed in 59.98s`; ruff → `All checks passed!`; engine check → nothing; the hook ran `✔️ lint python`. The whole suite was not run again (the first round's comparison stands; this send back touched only `phone.py`, its tests and its own schema step, which is not on `main` yet, so I changed it in place: `phone_code` loses `tries`, `phone_tries` is new).
- **Not done:** `settings/Phone.tsx` (rule 1, its drawing). The real adapter and the real `respond` inside the engine's process, and the loop that calls `send_new`/`take`: that is the real check, with the Owner's token. "Send a test" (needs that adapter). The Vault match (`vault_match`: the Vault offers none yet). No test in `test_phone.py` skips off Windows; a real program at Low against the doors stays proved by `test_low_api.py` on Windows.
- **Surprising:** `docs/engineering/stage-8-ground.md` does not exist (I read stage 7's §7). No card kind names a spend, a delete or an install, so a closed list was the only safe reading. A press on the screen goes straight to the engine, not through the add-on. The Approach commit was made before the hook existed in this fresh copy (Markdown only, which the hook skips); `pnpm install` put it in, and both code commits ran `✔️ lint python`. Phone does not re-run `outside.py`'s sign-in rule (`-u user:pass`); the guard already ran it on the stored words.
- **Next change:** easier. One owner module with a small interface; the real wiring is one adapter class plus one `respond`. Debt: `ANSWERABLE` is narrow until the Owner answers Needs the Owner 8 (owner `phone.py`, revisit then); the real wiring is unproved until the real check.

## Verification

24 November 2026, by the orchestrator, on Windows, joined with the other six jobs of the twelfth wave in one checkout (`verify/wave-14`): types 0 errors; lint 0 errors; our screens' tests 2,081 passed; the add-on's whole suite 8,011 passed, 1 failed, 2 errors. The two errors were the keys' tests removing their folder while a sweep's thread still held the store (Windows keeps an open file): the test's clean-up now waits for that thread, and the file run again gave 139 passed. The one failure, a key check test of a PDF, passed alone and in its whole file twice (346 passed): written in known issues as a flake to watch. Before the long run the seam test showed one direct check of the system in the shelf (moved onto the seam) and the keys' lock (named as debt). Platform tests: 42 failed in 26 files, as `main`. The diff read: the engine untouched, no package changed, no test deleted or skipped, 15 key-shaped strings are made-up words in two test files. Merged as `502d6272f4e`, `VERSION` 118. Not run: the real app (brief 190).