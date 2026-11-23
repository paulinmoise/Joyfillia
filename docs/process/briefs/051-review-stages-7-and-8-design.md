# 051: a second reading of stage 7 (and 8)'s design and plan

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You read and you write findings; you change no design, plan or code.

- **Tier:** 3. The design it reads handles what tier 3 names
- **Way of working:** turn-based
- **Runs on:** Fable 5.2 (`claude-fable-5-2`), high effort, in the cloud. A different model from the one that wrote the design
- **Base:** `main`
- **Approach first:** no

## Goal

Stage 7 (and 8)'s design and plan were written by one worker and read by the orchestrator. Builders start from them the same day. Find what is wrong with them before it is built: a wall that does not hold, a rule with two owners, a phase that cannot pass its own check, a claim about the engine that the engine's code does not bear out, two phases that will collide, a choice made for the Owner that he alone should make.

The two questions. Today's problem: a design read once by its own side. The next change: every finding names the one place in the design or plan to change, so the fix is one edit and the builders are told once.

## Read first

- `CLAUDE.md` (the security bar; the tiers), `docs/GLOSSARY.md`
- ``docs/engineering/stage-7-ground.md``, ``docs/plan/stage-7-design.md``, ``docs/plan/stage-7-plan.md``, ``docs/plan/stage-8-design.md``, ``docs/plan/stage-8-plan.md``; ``docs/product/free-and-pro.md``; ``docs/decisions/0003-a-product-for-the-public-with-its-own-online-service.md``
- The engine's and the add-on's files the ground names, wherever a claim decides the design: read the code, do not trust the ground
- `docs/decisions/ledger.md` from 20 November 2026 to its end, for rulings the design must not contradict

## What to look for

- The line between `built and proved on this computer` and `ready to switch on`: is anything on the first list that in truth needs the Owner, an account, money or an outward step; is anything on the second that could be built and proved now?
- The interface between the app and the online service: does any call carry a key, a sign-in or the Brain; can the stand-in service let sample data reach a screen; can the service's address be changed by an Agent or a setting in the data folder?
- Free and Pro held in the app: can the limits or the Pro code be got round by editing a file, the clock or the store, and does it matter?
- Updates and the installer: a forged feed, a downgrade, the release identity fixes (publisher, link scheme, feed address).
- The key check before publishing, published and live links, sync: what leaks.
- Each item under `Needs the Owner`: is it truly his, and is the order right?

Also, for every stage: a threat the threat model leaves out; a check that would pass while the wall is open; something that would run on sample data; a new dependency not named; another product's name or work; a phase whose "waits on" is wrong, so that it starts too early or needlessly late.

## In scope

"Report" in this file, and nothing else.

## Not in scope

Every other file. Running the app. The data folder.

## Done when

"Report" holds a verdict (build as written; build, with the should-fix findings sent to the builders; or stop these phases until fixed, naming them) and the findings, most serious first. Each finding: the file and line of the design or plan; what is wrong; the code that shows it (path and line) where it rests on the engine; how serious (blocks, should fix, note); how sure (certain, likely, unsure, and what would settle it); the one edit that would fix it. 60 lines at most. Commit the brief on your branch and push the branch.

## Stop and report if

- the documents named are not on your base

## Report

**Verdict: stop phases 7a, 7d and 12 until the findings named for them are fixed (1, 2, 3, 5); build everything else with the should-fix findings sent to the builders** (phase 1: 11, 12; phase 4: 9; phase 5: 10; phases 2, 3c, 13: 6, 7, 8; phase 1 and 7*: 8). Read from the code, nothing run. Design = `docs/plan/stage-7-design.md`, plan = `docs/plan/stage-7-plan.md`; stage 8 named in full.

1. **Blocks · certain.** A forged update is not stopped by Windows. Design l.232 (threat row) and l.115 say Windows installs an update only if signed by Joyfillia's publisher. In the plain path the app builds the descriptor address from `config.yaml` `updates.desktop_feed_base_url` (`apps/desktop/electron/updater/app-installer.ts:121-160`), downloads it, quits, and opens it in App Installer with no check of its Name or Publisher (`app-installer.ts:188` `feed?.verifyPrepared` is empty here; `app-installer-file.ts:5-10` "Windows verifies the referenced package, not this file"; `feed-config.ts:13-14`). App Installer then offers any MSIX signed by any trusted certificate. Plan 7e only asks before an Agent writes it, and `folder.py:1-14` says that hold is a tripwire, not a wall, and does not cover work outside a Workspace. Same override feeds the Mac updater (`main.ts:3492`, stage 8 l.61). **Edit:** design Part 8 and plan 7a: a release build ignores `updates.desktop_feed_base_url` (one `JOYBOT:` change in `resolveDesktopFeedBaseUrl`), or pins Name, Publisher and origin as `updater/channel-windows-host.ts:9-60` does; the loopback feed is for non-release builds only; rewrite the threat row to name that as the stop, and 7e as a second layer.
2. **Should fix (blocks 7d passing) · likely.** 7d's "second test certificate refused" (plan l.138-143) passes for the wrong reason if that certificate is not trusted: Windows then refuses for trust, not identity. **Edit:** 7d trusts both certificates for the trial, gives the second a different subject, and adds a descriptor naming a package of another Name; records the refusal word for word.
3. **Blocks 7a · certain.** The link scheme is changed only in the build config (plan l.117). The running app registers `hermes:` itself: `electron/main.ts:17357-17359`, `deep-link-protocol.ts:2` ("every launch rewrites the OS handler"), and `scripts/before-build.mjs:123` (`hermes://copilot-key`). A Joyfillia build would take over the engine maker's links on a computer with both, and `joyfillia:` would go unhandled. **Edit:** add those three files, marked and tested, to 7a's Files; `check-identity.mjs` greps the built main bundle too.
4. **Should fix · certain.** The publisher is a one-way door missing from "Needs the Owner". `OUT_OF_STORE_PUBLISHER` is the engine maker's (`scripts/msix-shared.mjs:44`, imported at `electron-builder.config.cjs:54,252`; `scripts/` is not ours). The package identity derives from Name plus Publisher, and the real subject is known only once the signing identity exists (Needs 12). 7a "day one, no Owner" cannot set it, and a changed publisher after release orphans every install. **Edit:** a Needs row "the package's Name and Publisher, fixed once, from the signing identity", ahead of 12; 7a builds with a placeholder that fails a release build; test builds use a different Name. Start the identity check (12) first: it is the slowest item and gates everything signed.
5. **Blocks 12 · certain.** Credits break two claims. The engine calls the model provider itself, so "every call goes through `online.py`" (design l.187, choice 1) is false for `/v1/models`, and the provider address sits in the engine's own settings (ledger 20 Nov, custom provider), which an Agent can write: the credits token then goes to any address. And the Budgets price a turn from the token counts the engine reports (`guard.py:149,203`); no field carries "credits charged", so "priced from what the service charged" (l.90, plan l.190) has no path. **Edit:** Part 3 and plan 12 name the path: the add-on writes the provider address from the release constant at every load and holds changes to it; the token comes through stage 5's secret source; the credits charged are read back from the service by call id into `books.py`.
6. **Should fix · certain.** "No install stamp" (design l.187, plan 2) cannot be read by the add-on: the stamp is compiled into the app's main bundle (`install-stamp.ts:1-10`). The add-on itself runs from a writable copy in `<data folder>/plugins/joybot` (`install.py:1-8`), so the address, the public keys and every signature check are in files that any program running as the person can change. **Edit:** the app hands the add-on the release flag, address and public keys in the environment at spawn, from its stamp; `online.py` refuses an override unless the flag says non-release; the threat rows say signatures defend against the network and the service, not against a writer of the data folder.
7. **Should fix · certain.** Signature checking has three owners and one key. Pro tokens (`licence.py`), notices (`online.py`) and store packages (`shelf.py`) each verify; the plan's owner table has none. One key signs all three (l.86, 126), with no key id, rotation, expiry or serial. A replayed old notice undoes a vendor "off" or forces "lowest version served"; a Pro token can pass for a notice. **Edit:** plan table row `signing.py` (keys by purpose, key ids, expiry, serial, rotation by the next key shipped in a release); the store key is not the Pro key; phase 13 waits on `signing.py`, not 3c.
8. **Should fix · certain.** Two rules from the ledger of 23 Nov are broken. (a) Using the engine's bundled cryptography is not a dependency and needs no yes (ledger l.369; it is a core pin, `pyproject.toml:105-116`), yet Needs row 3, choice 20 and the "waits on" of 3c and 13 (plan l.79, 204, 270) wait for his yes. (b) Until his yes the two new top folders are built inside `joybot-engine/` and `docs/` (ledger l.369 (4)); the plan writes `joyfillia-online/` and `joyfillia-release/` from day one (phases 1, 7a-7d, 15), and Needs row 2 is not before them. **Edit:** delete Needs 3 and the waits; plan header "until Needs 2, `joyfillia-online/x` is `joybot-engine/online/x`, `joyfillia-release/x` is `joybot-engine/release/x`".
9. **Should fix · certain.** The key check passes while the wall is open (design l.136, plan 4 l.83). Binary files "skipped by their first bytes": a file that starts with PNG bytes, or a zip, docx or pdf, carries anything. The files are read before they are packed, so an Agent writing meanwhile changes what is sent. A junction or link in the folder packs files from outside it. The Vault match is exact, and a plan's sign-in (not in the Vault; stage 5 gives the plan none) is not matched. **Edit:** the check runs on the packed bytes that are sent; refuse links, junctions, hard links and streams; open archives; refuse unknown binary types, accept only images that decode; add the plan sign-in tokens and the JWT shape; tests: PNG header plus key, zip holding `.env`, junction to the data folder.
10. **Should fix · certain.** The report cannot promise "no words of a conversation" (design l.140). Logs hold tool results (`agent/tool_executor.py:1101`), and the engine's redactor is switched off by config (`agent/redact.py:104-111`) unless called with `force`. **Edit:** the report is built from named fields; log lines are left out unless shown to the person first; redaction called with `force=True`; a test with a tool error holding a sentence.
11. **Should fix · likely.** The sign-in email "names the computer that asked" (l.226): the computer's name is chosen by the caller, and the email goes from Joyfillia's own sender to any address. It is a phishing line. The limits have no numbers, so the contract tests cannot test them. **Edit:** contract: name 40 characters, letters, digits and `-_. ` only, or left out of the email; write the numbers (codes per email per hour, tries per email per day).
12. **Should fix · likely.** A leaked Pro code lets anyone throw the buyer off by asking to move it (l.227; "the oldest loses it"), again and again. The lifetime price ($199) falls to Free after 30 days offline (choice 6), which is the Owner's to accept, not made for him. **Edit:** a move at most once in 7 days per code, the evicted computer told why, the buyer able to renew the code from the purchase email; list the lifetime rule under Needs the Owner.
13. **Should fix · likely.** Stage 8 part 2b (l.35) says the live-link relay can carry a phone's connection to the app. That is the one thing stage 7's wall forbids (design l.231: the preview's port only, never the engine). In stage 7, who checks the live password is not said (the service gets a hash of a three-word password), nor what "the preview's one address" is (an Agent's dev server). **Edit:** delete that sentence; Part 5 says the service holds a slow salted hash with a tries limit, and the card shows the port and program.
14. **Should fix · likely.** Phone approvals (stage 8 l.30, 57). The pairing code has no lifetime or tries; a bot is public. The answer must match the sender's user id in a private chat, not only a chat. "Each card carries its full words" sends command lines, which can hold secrets, to the messaging company. Using the engine's adapter (`plugins/platforms/telegram`, allow-list in `gateway/run.py:2235-2246`) makes the chat a command line for Agents outside the one-chat rule. Choice 2 (every Approval, spends and deletes included, from a phone) is a risk trade he should hold. **Edit:** code 10 minutes and 5 tries; user id plus private chat; words pass redaction and the key check, long ones cut with "see in the app"; adapter takes only the paired id; move choice 2 to Needs the Owner.
15. **Should fix · certain.** "Nothing leaves the computer" (stage 8 l.40) is false by default: the engine auto-picks local, then Groq, then OpenAI (`tools/transcription_tools.py:202-212,251`, log "No local STT available, using Groq Whisper API"). With a provider key in the data folder and the local model not yet downloaded, the first microphone press sends audio out. **Edit:** Part 3 and stage 8 plan 1 pin the local provider; test: key present, model absent, no network, a plain message.
16. **Note · certain.** "Free's limits are held in the add-on" (design l.85) holds for Workspaces and teams only; Sessions and Agents are checked in the plugin (`hiring/hire.ts`, ground section 1). Fine under choice 5; say it. 3a's check tests only Workspaces.
17. **Waits wrong · certain.** Phases 9 and 12 "wait on stage 5's Vault" (plan l.168, 195) but the diagram builds them against its interface (l.259, 276): choose the diagram. Stage 8 phase 7 waits on "the store live" (l.76) but builds on the stand-in: it needs stage 7 phase 1 only. Stage 8 phase 3 seams the Vault, which is stage 5's file: say stage 5's brief does that one. `plugin_api.py` and `VERSION` are on nine day-one phases (l.29): they run one after another, not side by side as "day one" suggests.

## Verification

(The orchestrator writes this.)