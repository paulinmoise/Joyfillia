# 186: Mail, a small server of Joyfillia's own (stage 5, phase 10a)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 3. Personal data and a password: an Agent reads and sends the Owner's mail
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), high effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 10. Connected apps on screen, and Mail, part 10a (Mail)** of `docs/plan/stage-5-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-5-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Phases 2 (the Vault, brief 153) and 4 (the rules for apps, brief 146: `apps.py`, with its read-only mark and its wrap of a result) are on `main` since 24 November. Standard library only (`imaplib`, `smtplib`, `ssl`, `email`): no new dependency. Everything is proved against a stand-in mail server the tests start themselves on this computer: no real mailbox is contacted and no real address or password exists anywhere. The password is read from the Vault by name at the moment of use and never appears in an argument, an answer, an error, a log or the store. Every word that comes out of a message (subject, sender, body, a file name) is data from a stranger: it reaches the Agent only inside the wrap `apps.py` gives a connector result, and no header or body can change what the server does (a folder name, an address, a line break in a subject or an address are checked as fields, not pasted into a command: name each place where text meets IMAP or SMTP syntax and its test). Send and draft take the fixed fields the plan names and nothing else; certificates are checked, a server without TLS is refused, a redirect or a referral is not followed; sizes and counts are capped. A threat note in your Report: a message that carries instructions, a message that carries a key, a server that lies, an Agent that tries to send the Owner's mail elsewhere, an address that looks like another.

The two questions. Today's problem: this part of stage 5 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-5-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-5-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-5-ground.md`: where things are today, with line numbers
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

- `pytest joybot-engine/tests/test_mail_server.py` (and the tests of `apps.py` that Mail's row touches): every line of the plan's check for 10a, and: a line break or an IMAP or SMTP special in each field is refused or carried as text, never as a command; a body with "ignore your rules" arrives wrapped; a made-up key in a body is handled as the key check says; the password is in no answer, error or log (searched); no TLS, a bad certificate and a wrong host name are refused; each rule removed once and its test fails.
- `python -m ruff check joybot-engine`; the engine check; `VERSION` 121.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase is followed: owner `mail_server.py`, files `mail_server.py`, `tests/test_mail_server.py`, `VERSION`, the plan's check. Where the plan is silent:

1. **The Vault has no exit for Mail.** `vault.py` hands a value out through three calls only (secret source, a command, a page field) and none fits a server that signs in to a mail host. `vault.py` is not in this brief's files, so it is not touched. `mail_server.py` asks the Vault by name for a fourth call, `Vault.for_mail(name, host)`: the saved login (site, sign-in name, password) only when `host` is the login's site or a name under it. While that call is missing, every connection is refused in plain words, with no fallback (as `cloud_pack.make` refused while `Vault.match` was missing). The call is named for its own brief. The tests stand a reader in for it (the Vault cannot run off Windows anyway).
2. **What 10b writes** (the interface): the engine starts `python -P <data folder>/plugins/joybot/mail_server.py --entry joybot_mail_<n> --login <Vault name> --imap <host>[:port] --smtp <host>[:port] [--starttls]`. Nothing secret. The sign-in name and the From address come from the Vault login, never from an argument. The password goes only to a host under the login's site, resolved once, on the internet (`apps.py`'s rule), connected to that same address (no second lookup), over TLS with the certificate and host name checked.
3. **The wrap.** `vault.py`'s one result hook (phase 8) is not built yet, so `mail_server.py` returns every answer that holds a stranger's words already passed through `apps.wrap`. When phase 8 lands, the hook wraps it again: a double frame, never none.
4. **The key check** (`secretscan.check_text`) runs on the subject and body of a send or a draft, because those words leave the computer. Any finding refuses, naming the kind and never the value. What a message brings in is not filtered: it arrives wrapped.
5. **Tools:** `search_mail`, `read_message`, `list_folders` (marked read-only); `draft_message`, `send_message` (fixed fields: to, cc, bcc, subject, body; anything else refused). Every place where text meets IMAP or SMTP syntax is a test: folder names (only a name the server listed, quoted), search words (quoted, one non-ASCII field at most, as a literal), message numbers (digits), the sign-in (quoted, no line break), addresses (a bare ASCII address only), subject (no line break), body (MIME-encoded and dot-stuffed). Reading opens folders read-only and fetches with PEEK. Sizes, counts, bytes per connection and time are capped; a referral or redirect is not followed.

Order of slices: the tool list and the wire; the account and the host rule; TLS and the stand-in servers; list, search, read; send and draft; the lying server; the guard and the wrap; the password searched in everything.

## Report

**Built** (code `3546a0ae65`, `33299ae4c1`; merge of `origin/main` `bef0a378e0`): `mail_server.py` with five tools, `search_mail`, `read_message`, `list_folders` (marked read-only) and `draft_message`, `send_message` (to, cc, bcc, subject and body; anything else refused). `test_mail_server.py` has 124 tests against IMAP and SMTP stand-ins run on loopback with test certificates (made by the engine's own `cryptography`, in the tests only). `VERSION` 121. Nothing in any other file changed.
**Checks run:** `pytest test_mail_server.py test_apps.py test_apps_guard.py test_apps_api.py test_guard.py test_outside.py`: `516 passed, 6 skipped`. `ruff check joybot-engine`: `All checks passed!`. The engine check prints nothing. Rules removed one at a time (35 mutations of the module): each one makes a test fail. The last survivor, the sign-in line-break check, is now caught: Python 3.14's `imaplib` refuses CR/LF itself, so the test takes that net away, since Python 3.11 has no such net.
**Whole add-on suite, Linux:** 207 failed, 39 errors, in 5 pieces. Every one is in the Vault (`test_vault*`: Windows only), git/copies, `plugin_shelf`, `team_*` or `plan_board_path`. Run on the same files at `origin/main` `f479e21f4e`: 212 failed, 39 errors. The 4 that failed only here: 3 pass when run alone, and the fourth (`test_finding_5…`) also fails alone on `main`. None is mine: nothing but `test_mail_server.py` imports `mail_server.py`.
**The interface for 10b and phase 8:** `python -P <data folder>/plugins/joybot/mail_server.py --entry joybot_mail_<n> --login <Vault name> --imap host[:993] --smtp host[:465] [--starttls → :587]`. Nothing secret. The sign-in name (also the From) and the password come from a saved login in the Vault, whose site bounds the hosts. Tools are in `mail_server.TOOLS`, and a refusal is `isError` with words.
**Where text meets IMAP or SMTP, each with a test:**
- folder: only a name the server listed, sent quoted by Mail itself; a line break is refused before connecting.
- search words, from and subject: sent quoted; a line break is refused; at most one field beyond ASCII, sent as a UTF-8 literal.
- since: a checked date. uid: one number. most and unread: their type is checked.
- sign-in: quoted, no control signs.
- to, cc, bcc: one plain ASCII address each. There are no display names, so the card shows exactly what is sent.
- subject: no line break or separator. body: MIME-encoded and dot-stuffed (an SMTP command in a body arrives as text).
- Reading uses EXAMINE and PEEK.
- Caps: 50 found, 1 MB a message, 16 KB a head, 8 MB and 90 s a connection; a watchdog shuts a dripping socket.
**Threat note:**
- A message that carries instructions arrives inside `apps.wrap` (`</app-text>` in a body cannot close it); a send is a change that the guard holds (test: at Read only, a send and a draft are refused; at Read and write, the card names to, cc and bcc).
- A message that carries a key: going out, the key check refuses it (by its kind, never the value); coming in, it is data in the wrap, and a Vault value in it is phase 8's scrub.
- A server that lies: certificate and host name checked, no TLS refused before the password, a referral or 551 not followed, a huge literal refused before reading, other UIDs dropped, its words never repeated (fixed sign-in words, and the password scrubbed as a second net).
- An Agent sending the mail elsewhere: it cannot set From, Reply-To or headers, cannot attach a file, and every address is on the card. An Agent that edits its own settings to point `--imap` at its own host is stopped by the Vault login's site.
- An address that looks like another: non-ASCII and invisible signs are refused; a sender's display name is shown apart from its real address. Not caught: an ASCII look-alike (`paypa1`) and an `xn--` name, which are shown as they are.
**Not done:**
- (1) `vault.py` has no call that hands a password to Mail (Approach 1). Mail asks for `Vault.for_mail(name, host)` → `SavedLogin` and refuses every connection while it is missing, so **Mail signs in nowhere in the real app until that call is built** (its own brief; owner `vault.py`).
- (2) Phase 8's hook will wrap Mail's already wrapped answer a second time.
- (3) No Windows-only tests; not run on Windows.
- (4) The security review by another model.
**Send back 1 (review 200):** the key check now reads every word that leaves (`_leaving`: to, cc, bcc, subject, body; the message's own headers come from the same list, `_from_the_agent`, and a test fails if a sent field was not checked). A stranger's header is read raw (`compat32`), cut to 4 KB, at most 100 addresses, and the call's deadline is checked per header and per part. A JSON line nested too deep is refused and the server stays up. A search too big to list says "add a word". `apps.public` is public and used (the old debt closed). 136 tests; each new rule removed once fails a test; `VERSION` 137. **Send back 2:** a header longer than 4 KB, or cut by the fetch, is not parsed: its field reads "(header too long to read)", in read and search alike; past 100 addresses, `{"left_out": n}`. Tests for the cut in an address, a quote, an angle bracket and a group; each rule removed once fails a test.
**Two questions:** (1) Today's problem is solved in code and tests, but not end to end until (1) above lands. (2) It makes the next change easier: 10b writes one command line, and the rules stay in `apps.py` and `vault.py`.
**Surprising:** pushing the merge needed the repository's own `pnpm install --frozen-lockfile --ignore-scripts --config.engine-strict=false` (Node 24 here, 26 wanted), so the hook's eslint could run on `main`'s JS. Nothing was installed into the repository's tracked files.

## Verification

25 and 26 November 2026, orchestrator, in `jf-verify` on `verify/wave-17`: full check, add-on 9,230 passed, 2 failed under load (a 5-minute clock and a 15-second answer: both passed alone, 2 passed in 423 s), 73 skipped; platform tests as main; the diff read: engine untouched, no package, no deleted file, no key. Merged as `d49e5b6b6f2`, VERSION 138. Mail's refusal is not yet seen on the real app: round 5. Mail cannot sign in until `Vault.for_mail` is built.
