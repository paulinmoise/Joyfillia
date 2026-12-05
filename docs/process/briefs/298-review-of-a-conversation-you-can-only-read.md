# 298: review of a conversation you can only read, and a yes judged like a message (275 step 4 part B)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a review of what Joyfillia's main process lets run in a conversation's folder, and of when a yes to an Approval may leave the app
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/275-the-main-socket-measure-and-approach-kfw2` at `36d71bc2c3` or later. The diff to read is `origin/main...` that branch (part A is already on `main`)
- **Approach first:** no

## Goal

Part B, five slices. (1) Every conversation opened again is recorded with its folder, and what runs in a failing folder is refused. (2) The add-on tells the home folder (VERSION 161) and `startedInHome` says which conversations the drawing JF-32 covers. (3) Such a conversation shows a box that can only be read, in place of the message box. (4) "New Session" from it: an Agent's old chat is renamed "Earlier conversation with {name}" and a fresh chat is made in the Agent's own folder; a Workspace's Session opens the New Workspace dialog. (5) A yes to an Approval is judged like a message, from the window (`approval.respond`, and the window's answer to the engine's own approval request) and through `relay.mayRun` for main's Approval door; with no record, main asks the engine on its own connection.

Main does the refusing. The window's box is only what the person sees: say whether that holds, and whether "may this conversation run here" still has one owner.

## Read first

- `docs/process/briefs/275-the-main-socket.md` on the branch: the Report's part B sections (slices 1 to 5, the threat note)
- `docs/decisions/ledger.md` on `main`: the rulings of 30 November on what main judges and on old home-folder conversations, and the ruling of 5 December on a yes whose folder main cannot learn
- `docs/process/briefs/297-review-of-a-deleted-agent-folder-made-again.md`: its Report, so that nothing closed there is found again
- `apps/desktop/electron/socket-relay.ts`, `socket-door.ts`, `main.ts`, their tests; `apps/desktop/src/plugins/joybot/readOnly.ts`, `afresh.ts`, `chat/ReadOnlyBox*.tsx`, `shell/Sidebar.tsx`, `shell/Bar.tsx`; the `JOYBOT:` change in `apps/desktop/src/app/chat/composer/index.tsx`; `joybot-engine/addon/joybot/dashboard/plugin_api.py`

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch cut from `main`.

## Not in scope

Any change to code, tests or other documents. Known and recorded, not findings: a folder is not bound to its own Agent; `cli.exec` is not judged; a yes refused from the transcript's own card shows no words (known issues); the Approval window's Allow (brief 282 slice 3) is not built yet; an earlier home-folder chat cannot be found after New Session (known issues).

## Constraints

Look for, by name:

1. **A yes that passes unjudged.** Every road a yes takes from the window to the engine: `approval.respond`; the answer to the engine's own request; any other frame that allows (`always`, `session`, a batch, a resend, a frame with no conversation named, an id in another field). Show each is judged or refused. A no always passes: show nothing can dress a yes as a no.
2. **`mayRun` and main's own question to the engine.** Who can call it; where the folder comes from (never the window); what a record made this way allows afterwards, and whether the window can use it to get a folder recorded that it could not get recorded itself; the 10 seconds; many held yeses at once (a cap, memory); a reply that arrives after the timeout; the engine answering for another conversation than asked.
3. **Slice 1's record.** A resume, a branch, a reopen after a restart, a group room, a conversation the engine lists with no folder: is each recorded or refused, and can a frame slip between the resume and its judgement?
4. **The three older tests the builder changed** (the "never waits" test; two frame tests now answering "deny" instead of "once"). Read the before and after: was anything they proved lost? Say which assertion covers a yes on those paths now.
5. **Read only is drawn, not enforced, in the window.** With the box hidden by a driven window, does main still refuse every frame that would run something in the home folder? Which frames still pass for such a conversation, and should they (reading, a no, a rename, an archive)?
6. **New Session.** The rename then the create: what is left if the app dies between them; can a title be chosen that collides on purpose ("Earlier conversation with X #9") to block it; is the new chat always made in the Agent's own folder and never in the home folder; can the press be triggered without a person (a key, a route, a slash command)?
7. **The add-on's `home`.** What it reveals, to whom; whether a wrong or missing `home` makes every conversation read only or none.
8. **The tests.** Run them. Loosen ten rules; does a test fail each time? A dependency, a secret, debug code, a weakened or skipped test?

## Threat note (tier 3 only)

Wrong one way, a person cannot write in a conversation that is in order, or cannot allow anything. Wrong the other way, a window driven by a hostile page gets a command allowed or a turn run in a folder main did not judge: the home folder, or a Workspace folder that was swapped while a card waited.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 60 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown (a command you ran with its last lines, or "read, not run"), how sure, and the smallest fix; your answer to points 1, 2, 4 and 5 even when nothing is found; what you could not check (Windows and the real app are the orchestrator's). Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

## Verification
