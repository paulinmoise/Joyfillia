# GwizaBot: working in this fork

This repository is a fork of Hermes Agent at release `v0.23.1` (remote `upstream`), on branch `gwizabot`. GwizaBot is built on top of it. The design, plans and research notes live in the sibling repository `..\gwizabot` (`docs/`).

## 19 November 2026: GwizaBot grows into GwizaApp, and the lean build is stopped

Read this before the sections below. The Owner decided that this app becomes **GwizaApp**: one app that also does what Granular does, made for the public, with an online service of its own, and with a user's Claude or ChatGPT plan connected through the vendor's own program. The same day he stopped the lean build that was due on 29 November ("stop and let's fold everything in GwizaApp").

- **What to build is no longer in Plan 4 or the roadmap.** It is in `..\gwizabot\docs\superpowers\specs\2026-11-19-gwizaapp-features-and-requirements.md` (features, eight stages, requirements), with every decision in `..\gwizabot\docs\research\2026-11-19-gwizaapp-ledger.md`. Nothing of GwizaApp is built: no code is written until the Owner has approved that document and stage 1 has its own design.
- **What is built stays.** Stages A and B are the ground GwizaApp stands on, and the rules below (the engine is not edited, nothing runs on sample data, no key is printed) hold for GwizaApp too.
- **Where the open work went.** The nine open checks under "For the PC to check": the start of stage 1. Task 15: stage 3. Stage C (Loops): stage 5. Stage D: stage 2. "Not to be started without the Owner's word" below is answered for Stage D's direction; its four checks still come first.
- **The name.** The app is GwizaApp everywhere; GwizaBot is the name of the standing staff of Agents inside it. Nothing is renamed in this repository yet: that is the first work of stage 1.
- **Nothing of Granular's is copied**: no code, file, wording, drawing or name.

## Rules

1. **The engine is not edited.** Nothing under the Python folders (`agent/`, `gateway/`, `tui_gateway/`, `hermes_cli/`, `tools/`, `plugins/`, `cron/`, and the `.py` files at the root) is changed. Check with:
   `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` (must print nothing; `:(top,glob)` keeps the match to the fork's root, so `gwizabot-engine/` is not counted).
2. **GwizaBot's own code lives in `apps/desktop/src/plugins/gwizabot/`.** It is found automatically as a bundled plugin.
3. **GwizaBot's code for the engine lives in `gwizabot-engine/`**, which is not an engine folder. It is installed by copying it into the data folder: `python gwizabot-engine/install.py`, then `python -m hermes_cli.main gateway restart --detach`. Run both again after changing it. See `gwizabot-engine/README.md`.
4. **Every edit to a Hermes desktop file carries a comment starting `GWIZABOT:`** saying why, so Hermes updates can be merged later. List them with `git grep -n "GWIZABOT:"`.
5. **Nothing runs on sample data.** A part with no real source shows an empty state or is not shown.
6. **No password, key or token** is printed, logged or written to a file by GwizaBot's code.

## Start the app from source (Windows, PowerShell)

```powershell
$env:HERMES_HOME = 'D:\VIBE CODING\GwizaBot\gwizabot-dev-home'
$env:HERMES_RUNTIME_DIR = Join-Path $env:HERMES_HOME 'tools'
Set-Location 'D:\VIBE CODING\GwizaBot\gwizabot-desktop'
. .\activate.ps1
# The checkout has no .venv, so the app must be told which Python runs the engine.
$env:HERMES_DESKTOP_PYTHON = (Get-Command python).Source
pnpm install --frozen-lockfile        # first time only, about 9 minutes
pnpm --dir apps/desktop run dev
```

`activate.ps1` supplies Hermes's pinned tools (node 26.12.1, pnpm 12.15.0, python 3.14.9). Any other pnpm is refused.

## Checks

Run from `apps/desktop` with the tools active:

```powershell
pnpm run typecheck
pnpm run lint
pnpm run test:ui
pnpm run test:desktop:platforms
```

The results on the untouched release are recorded in `..\gwizabot\docs\research\2026-11-16-fork-first-run.md`. A failure listed there is not a GwizaBot regression.

## The paper and its glows (17 November 2026)

GwizaBot's screens sit on the dotted cream paper with the six blurred glows, as drawn on the Paper board "01 Mission Control · final". The values are in `apps/desktop/src/plugins/gwizabot/ui/tokens.css` (`canvas` `#eae4da`, `canvas-dot` `#b9b1a2`) and the glows in `ui/canvas-glows.svg` beside it.

- **Every GwizaBot surface paints the paper itself** with the class `canvas-paper` (the sidebar and each page). It is pinned to the window (`background-attachment: fixed`), so the sidebar and the page show two parts of one picture. Nothing in Hermes's pane frame was changed for it.
- **Why not one layer behind the panes:** Hermes's panes are see-through only while its "window glass" setting is on. With it off they paint over anything behind them, and with it on a layer behind them also shows through Hermes's own conversation screen.
- **Hermes's own screens, its title strip and its status bar stay flat**, in the skin's colours. The skin (`src/themes/presets.ts`) was re-drawn round the lighter paper.
- **The glass tokens were not changed.** They matched the drawing; they looked flat because there was nothing behind them to frost.

## The mascots move (17 November 2026)

A mascot moves to say something. The rules are in `apps/desktop/src/plugins/gwizabot/ui/mascots/`: `mascot.css` holds every movement, `antics.ts` decides which move is made and when, and `<Mascot mood>` picks the mood.

- **A mood goes on all the time.** `idle` breathes, `working` bops, `waiting` breathes faster (the Agent needs the Owner). The sidebar gives each Agent the mood of its real state; Mission Control and the Approvals screen do the same for the request on show. A mascot given no mood stays still: long lists, and the lines of a conversation.
- **On top of it, a move of its own every few seconds**, picked by chance from what suits the mood: dance, look down, look about, nod, shake its head, stretch, wiggle, lean, hop, jump twice. An idle mascot looks about and stretches; a working one keeps its head down and nods, and dances now and then; a waiting one hops, wiggles and shakes its head to be seen. One clock (`antics.ts`) serves every mascot: it writes `data-act` on the drawing while a move lasts and the stylesheet does the rest, so nothing is rendered again. To add a move: a name in `ACTS`, a place in `REPERTOIRE`, and a `mascot-act-<name>` animation; a test holds the three together.
- **Every move faces the front** (the Owner's ruling, 17 November 2026). The drawings are flat, with no back and no depth: turning round, spinning and a somersault were built, looked wrong and were taken out. A move is a slide, a lean of a few degrees, a squash or a stretch, and a test refuses anything turned in depth or leaned past 20 degrees.
- **A click makes it show off** (a dance, a jump, a wiggle, a hop), on the mascot or on the button it sits in, mood or no mood. Under the pointer it wobbles, and it squashes while pressed.
- **What a mascot looks with moves when it looks.** Eyes drawn open are grouped as `mascot-eyes` in `art.tsx` and also blink (Keza, Shema, Ganza, Kagabo, the Helper); Gwiza's glasses and Teta's and Mutoni's shut eyes are grouped as `mascot-face`.
- **In a conversation** the Agent's mascot pops in as its reply starts and bops while the reply is being written. This is CSS alone, hung on the `data-status="running"` Hermes's own text block carries. It was checked by setting that mark by hand: no reply could be made to stream, the Company's Budget being used up.
- **Nothing moves while the window is hidden or minimised** (Hermes's `data-renderer-animations-paused`), and people who ask Windows for less motion get still mascots.
- **Not done:** the other three moods on the character sheet (thinking, blocked, done), eyes that follow the pointer, and limbs: the drawings are one piece, so a mascot cannot wave or point.

## A conversation in GwizaBot's look (17 November 2026)

Hermes's conversation screen wears GwizaBot's look while GwizaBot's skin is on, after the Room drawing: one sheet of hero glass on the paper, what the Owner said as an ink bubble on the right, a white field to type in, round corners, and the Approval card with pill buttons.

- **It is one stylesheet**, `apps/desktop/src/plugins/gwizabot/ui/chat.css`, loaded from `src/styles.css`. It changes no Hermes component: every rule hangs on Hermes's own `data-slot` names and on `html[data-hermes-theme='gwizabot']`, so any other skin shows Hermes's own look. After a Hermes update, check those names still exist (the command is at the top of the file).
- **Each reply opens with its Agent's mascot and name** (`plugins/gwizabot/chat/ReplyHeading.tsx`). This is the one marked edit to a Hermes component: `components/assistant-ui/thread/assistant-message.tsx`. It shows only in an Agent's standing conversation, which GwizaBot's sidebar tells it about through `plugins/gwizabot/conversations.ts`; a side conversation has no heading.
- **Left as Hermes's:** the message box's one-row layout and its controls, tool and thinking rows, code blocks, the title strip and the status bar. A reply still streaming was not seen, because the Company's Budget was used up.

## The Mission screens (17 November 2026)

The Missions card, the "New Mission" dialog and a Mission's page have no drawing in Paper. They were put together from existing parts in the cloud and then given Mission Control's look on the PC, with nothing changed in what they say or do.

- **A Mission's page** (`screens/Mission.tsx`): the way back is a glass chip on the paper. One hero glass holds the sentence and the finish line and, beside them, the Lead, one segment per Task (`SegmentBar`: ink when done, the Agent's colour while it works, yellow while it waits for a Budget) and the cost; under 860px of page width that column moves below. The Tasks are one glass panel with a line between them, not a blurred panel each. From 900px, what a Task was asked sits beside what it handed back, which is in a `glass-group` box because it is the part the Owner reads. Running text is held to about 72 characters a line.
- **The Missions card** (`MissionRow` in `screens/MissionControl.tsx`): the Lead's face, the sentence, the line of state, a `SegmentBar` while the Mission is not finished, and the sidebar's marks: "!" for what waits on the Owner, a dot in the colour of the Agent at work, a tick for an accepted one. A failed Mission's row never carries an Agent's colour (there is a test). A row cut off by the card's foot fades out.
- **The dialog** (`screens/NewMissionDialog.tsx`): the Workspace and the Lead are picked from chips (`ChoiceChips` in `ui/components/Controls.tsx`, radio buttons underneath) with the Workspace's badge and the Agent's mascot.
- Shared, so nothing is drawn twice: `WorkspaceBadge` (`ui/components/Badge.tsx`, used by the sidebar too) and `workspaceTint` (`agents.ts`).

Seen on the real app at 1440 x 900 and 1080 x 700 with one Mission (Mission 11) taken through planning, working, review, "Yours to decide" and Stop, and with the note after Accept on Mission 10.

## Stage 4: Stage A is built (17 November 2026)

The plan is `..\gwizabot\docs\superpowers\plans\2026-11-16-plan-4-setup-and-missions.md`; its ledger, with every decision as a `Ruling:` line, is `..\gwizabot\.superpowers\sdd\2026-11-16-plan-4-setup-and-missions\progress.md`; what was run on the real app is in `..\gwizabot\docs\research\2026-11-17-plan-4-checks.md`. Stage A (a Company that works from nothing) is built. It is **done** only when the Owner has started GwizaBot on a new data folder with his own key, hired an Agent and approved a test email. Stage B (Missions) is built and has run on the real app; see the next section, which has the state of the whole stage.

Known gaps, first:

1. **A first run with a real key has not been seen.** On a new data folder the three steps were walked with a made-up key: everything up to the model's first answer is real, the answer is not.
2. **A key is not tested when it is typed.** Hermes's readiness check does not try a key. A wrong one shows as Hermes's own card "… rejected your API key" in the Chief of Staff's conversation, one screen after the step.
3. **An engine restart while a request waits for Approval loses the request**, and that conversation holds every new message behind "Turn lost during restart" until Discard is pressed. Seen again on 17 November.
4. **An Agent's email tools follow its conversation, not the save.** A conversation that is awake keeps the tools it started with; it has new ones (or loses removed ones) when it next wakes. Closing the app does not restart the engine. Seen on 17 November.
5. **The Approval card's lines for copies of an email and for a reply are proved by tests only.** AgentMail's own names for those arguments (`cc`, `bcc`, `replyAll`) were not read from its tools.
6. **An Agent that called itself "Hermes Agent" many times in one conversation may keep saying so there** (keza, on the development data folder). Its instructions carry its name. A new install's Agents are told who they are before their first message.
7. **Colours cannot be chosen apart from characters**, and there are no pets: the drawings carry their own colours.
8. **Mission Control greets without the Owner's name**, which the first run now knows. More small things the review of 17 November found and left are in the ledger as `Final: minor (deferred)`.
9. **Hermes's Providers settings page still says "the recommended way to run Hermes"** beside Nous Portal. GwizaBot's first run no longer sends anyone there first.
10. **In a full run on the development PC two test files stop at their 60-second start-up limit** (`hermes-bots/bot-delete.test.ts`, `hidden-bots.test.ts`), and on 17 November one test of Hermes's task-board plugin timed out as well (`kanban/drawer.test.tsx`). Alone, all three pass. The full run of 17 November: 2,291 passed, 19 skipped.

What is built:

- **Settings every Agent and the Company get** (`attach.py`): no borrowed Claude Code or Codex sign-ins (`auth.adopt_external_logins: false`), no Nous free tier, no Hermes setup chat (`onboarding.run: false`), no offer to build a profile of the user, and a limit on Tasks at once from the PC's memory.
- **Customise an Agent.** A name in any script, a role and one of the eight characters, kept in the Agent's own record (`ui_meta.gwizabot`, written with `profiles.configure`). GwizaBot's screens read them through `agents.ts` and `looks.ts`; Hermes's kept screens through `hermes-bots/first-agent.ts` and `gwizabot/face.tsx`.
- **Who an Agent is.** `identity.py` writes each Agent's text about itself (name, role, Company, Owner); the desktop hands it to Hermes (`staff/identity.ts`) and asks standing conversations to take it up. A text the Owner wrote is never replaced. Settings has "Your Company".
- **Hire an Agent** (`hiring/`): GwizaBot's own dialog. A new Agent is created already told who it is, joins the Brain and its Workspace, and says hello once. A hire that breaks off shows as "Not finished" with one button.
- **Plan usage.** A call on a subscription plan reads "on your plan", never `$0.00`, and is in no Budget. The Claude plan sign-in rows are not offered.
- **The first run** (`setup/`): `/welcome`, three steps worked out from what the engine holds (`steps.ts`): your name and your Company's name; one OpenRouter key, handed to Hermes's own key store, with the Company started on `STARTER_MODEL` (`settings/keys.ts`); meet the Chief of Staff. The sidebar sends an Owner who is not set up from Mission Control to it (`useSetup.ts`). Web API: `GET /setup`, `PUT /setup {done}`. A Company in use before the first run existed counts as through it; `PUT /setup {"done": false}` asks for it again.
- **An Agent's email** (`attach.py`, `settings/email.ts`): AgentMail as a connected app in the Agent's own settings (`mcp_servers.agentmail`), the key named as `${AGENTMAIL_API_KEY}` and never written; eleven tools, reading and sending. Settings gives the tools when a key is saved and has "Send a test email". Web API: `GET /agents/email`, `PUT /agents/{id}/email {connected}`.

Marked edits to Hermes's desktop files added in this stage (`git grep -n "GWIZABOT:"` lists all):

- `app/contrib/wiring.tsx`: Hermes's provider picker is not put on screen until GwizaBot's first run is done, unless it is asked for. On a new data folder it covered the whole window.
- `app/chat/composer/status-stack/index.tsx`: the question "Share usage stats? … Share with Nous" is never put to the Owner. Hermes drops a stored "no" whenever its settings are saved and asked again.
- `api/config.ts`: the Claude plan sign-in rows are left out of the lists both of Hermes's screens read.

To try a first run: prepare a new data folder with `python gwizabot-engine/install.py` (with `HERMES_HOME` pointing at it) **before** the first start, and give the app new storage of its own with `HERMES_DESKTOP_USER_DATA_DIR`, or Hermes's browser storage from earlier use is seen.

## State after stage 4 (17 November 2026)

Stages A and B of the plan are built. **Stage A is done only when the Owner has walked the first run himself** (previous section). **Stage B has run on the real app; what was changed after that run is proved by tests only** and is listed below for the PC to check. Not started, and not to be started without the Owner's word: Stage C (Loops) and Stage D (an Agent on the Owner's Claude or ChatGPT plan). Not run: Task 15, the test workflow on two models, which needs the real app and a second key.

Where things are written down, all in the docs repository: what was run and seen, in one place, `docs/research/2026-11-17-missions-first-run.md`; each check, `docs/research/2026-11-17-plan-4-checks.md`; every `Ruling:`, `docs/research/2026-11-16-plan-4-ledger.md`; the fresh review of Stage B, `docs/research/2026-11-17-stage-b-review.md`; two letters for the Owner to send, not sent, `docs/letters/`.

Known gaps, first:

1. **Almost nothing changed in add-on versions 27 to 29 has been tried on the real app.** They are installed on the PC with version 30 (17 November) and the app runs on them; of the list under "For the PC to check" below, only check 1 was done.
2. **The test workflow has not been run on either model**, so GLM's quality on a real Mission is not measured, and "install to a first Mission in under 15 minutes" has not been timed. A new Company cannot run a Mission until a second Agent is hired.
3. **After Stop, a Task that is still running can make a few more paid calls.** The guard refuses every tool call, but a refused tool call goes back to the model as that tool's answer, which is one more call, until the turn ends or Hermes ends the Task's program. Hermes's hook before a model call can only watch. On the real run no call was recorded after Stop; a call in flight was not tried.
4. **No hand-off has started on the real app.** Only the card for a hand-off with a web tool was seen, and declined. Hand-offs are judged by the command the Agent writes: one written so that `outside.py` cannot read it is not seen, and Claude Code's own settings on the PC can allow commands or web tools for every run, whatever a hand-off's list says. Every hand-off to Codex waits for the Owner. **Nothing switches hand-offs off for a user other than the Owner**, which the plan's decision 4 and the design (section 12, item 5) ask for until Anthropic confirms: on any PC where Claude Code is installed and signed in, an Agent can start a file-only hand-off unasked.
5. **What a Mission "cost so far" counts of its Lead is rough.** It counts the Lead's calls in its conversation from Start until the Plan is accepted. After Send back that takes in whatever was said there between the two rounds; two Missions planned in one conversation count the same calls twice; a Mission with no Plan goes on counting. Hermes's own "self-improvement review" after a planning turn is in the day's spending and in no Mission. Budgets are not touched by any of this: they count every call.
6. **A Lead on GLM can use up its five tries at a Plan.** One Plan in four took four calls on the real run. Since then a refusal names everything wrong at once and an Agent may be named by its name; whether that is enough is not measured.
7. **A Mission is started from a dialog, not from the box** at the bottom of Mission Control, which still sends a message to the Chief of Staff. The plan had the box. No model can be chosen for a Mission on screen; the web API takes one.
8. **The Mission screens follow no drawing of the Owner's.** They were given Mission Control's look on the PC ("The Mission screens" above) and seen on the real app, but there is no Paper drawing to hold them to, and the Owner has not said yes to them.
9. **The Lead is told "You will be told when they are done", and nothing tells it.** It next hears of its Mission when the Owner accepts it or sends it back.
10. **A Task that cannot run for want of a model reads "Failed: it broke off and was not finished"**: the board records it as a run that died. The dialog does not start a Mission whose Lead has no model; an Agent of a Task is not checked.
11. **A Mission's first Task starts up to a minute after its Plan is accepted**: GwizaBot never asks Hermes to "dispatch now". Seen: 13 to 51 seconds.
12. **The reason a Plan was refused is shown to the Owner in the words written for the Lead**, with ids in it ("default has a Task…" where the Owner knows "Gwiza"). "Task board" and "engine" are in what the Owner reads and not in the glossary. A file a Task handed back is shown by name and cannot be opened from the page.
13. **Not looked into:** whether an Agent can call GwizaBot's web API from its own terminal and so start a Mission unasked; whether Hermes ending a Task's program ends its run on Windows in every case; closing the app in the middle of a Mission.
14. **One more Hermes part is used that Hermes does not publish for add-ons**: its task-board functions, in `board.py` only. Check it after every Hermes update.

### Stage B on the real app


**It has now run on the Owner's PC** (17 November, Windows, his key, `z-ai/glm-5.3-flash`, the add-on at version 25): nine Missions, 148 model calls, $0.22. What was done and seen for each check is in the docs repository, `docs/research/2026-11-17-plan-4-checks.md`, under "Stage B on the real app". In short: the install, checks A, B, C and D, a Mission from the screens, Send back, Stop, and an engine restart in the middle all pass. Four things were found, **fixed the same day in add-on version 26, and run again on the real app** (same note, "The four findings, fixed and run again"):

1. **A Budget raised in the minute before Hermes parks a refused Task left that Task "Failed".** Now only a Task that Hermes has parked is set going and loses its note (`_release` in `mission_books.py`); until then the note stays and the Task is read as it is. Seen: Budget raised inside the third refused try's minute, Task set going one second after Hermes gave up.
2. **After Accept the Lead asked the Owner itself and sent nothing.** `accept_brief` (`missions.py`) now tells it to call its send tool at once and that GwizaBot holds the email for the Owner. Seen: on GwizaBot's card eleven seconds after Accept.
3. **The Chief of Staff, as Lead or reviewer, could not see the Workspace's Memories.** A Lead that is neither a Member nor a Reader of the Mission's Workspace is now made a Reader of it when the Mission is opened (`POST /missions`), and the "New Mission" dialog says so before Start. The Owner can take it off on the Brain screen. Seen: Gwiza reviewed with the Workspace's entry in front of it and passed work it had called wrong before.
4. **Two reviews in eight gave no verdict that could be read.** `verdict` (`missions.py`) now also reads a verdict named in the reasons and the words they open with ("Mission 5 passes", "Review of Mission 1: pass"); a pass taken back in the same sentence is still none. The reviewer is asked to begin its summary with PASS or CHANGES.

Also seen: one Plan in four took four calls of `mission_plan` to be accepted (five refusals stop the planning). Not run: a hand-off that would start Claude Code or Codex on the PC (only the card for a hand-off with a web tool was seen, and declined), and closing the app in the middle of a Mission.

### Changed since the real run, in the cloud, tests only

Add-on versions 27 to 29 and the screens. None of this has run on the real app.

- **A send refused inside a Task is listed as "asked from inside a Task"**, not "asked from a schedule" (`guard.py`, outcome `in_task`), and the Agent is told to name in its summary what it wanted to send. (27)
- **A Lead's five tries are not wasted** (`missions.py`): a refused Plan is told everything wrong with it at once, up to six things; an Agent may be named by its id or by the name the Owner gave it, when only one Agent has that name; the Agents that are not Members are all named in one sentence. The Lead is told when its next try is its last. (28)
- **A fresh review of Stage B** (a second session, reading only) found eleven things. Fixed (29, and the screens):
  - An Agent in a Mission's Task cannot make, schedule, link or send for review a Task of its own on Hermes's board (`guard.py`), and Stop also ends every unfinished Task under the Mission's label (`board.py`). Before, such a Task was outside Stop.
  - A hand-off started in the background still counts towards "two at once", for two hours (`guard.py`, `handoff.py`).
  - Only `-p`, `--print`, `--output-format`, `--model`, `--max-turns`, `--permission-mode default|plan` and the list of allowed tools may be on a hand-off that starts unasked. Any other flag makes it wait for the Owner.
  - A Task its Agent put off reads "Failed", never "Waiting". A Member whose Agent no longer exists cannot be given a Task and does not count as somebody to do the work.
  - A Mission with no Plan after five minutes reads "No Plan yet", is listed under "Needs you", and offers the Lead's conversation and Stop. A Mission stopped before it had a Plan says so. A Plan refused after Send back shows on the page.
  - After Accept the page says what happens next. While the Lead plans, the cost reads "Not counted yet", not "Nothing spent yet". A failed Start says the message "may not have reached" the Lead.
- Left, with a `Ruling:` or `Final: minor (deferred)` line each in the ledger: gaps 3, 5 and 12 above.

### Found on the PC after that: a Task took its Agent's waiting request off the Owner's list

Fixed in add-on version 30 and run again on the real app (docs repository, `2026-11-17-plan-4-checks.md`, "A Task took its Agent's waiting request off the Owner's list"). Hermes runs a Task in a program of its own, which loads the add-on for the same Agent. `on_agent_loaded` (`guard.py`) took that young program for an engine that had restarted and marked every waiting request of the Agent "lost", while the engine still held it: the Owner could no longer answer it from GwizaBot. A Task's program now leaves waiting requests alone. **Not looked into:** any other program that loads the add-on and is not the engine (an Agent started from a terminal; a Loop, if Hermes runs one apart) would do the same. Check it when Stage C is built.

### For the PC to check

All of it is tests only until then. **Check 1 was done on 17 November, on version 30, and holds.** Of check 9, the note after Accept was seen in a window; the other three states were not.

1. Install: `GET /api/plugins/gwizabot/health` answers version 29; the store stays at step 10; spending, Budgets and Approvals read as before.
2. Check C again: a send from a Task is refused, and Approvals lists it as "Refused: asked from inside a Task".
3. Start three Missions from the dialog and count the Lead's calls of `mission_plan` for each. Before: one in four took four.
4. A Plan that names an Agent by its name ("Keza") is accepted.
5. Stop a Mission after a Task's second model call; then count the rows in `spend` for that Task after the moment of Stop. This measures gap 3.
6. In a Mission's Task, ask the Agent to make a Task of its own on the board: it is refused in GwizaBot's words. Stop then leaves nothing of the Mission running.
7. From an Agent's terminal, `curl` `POST /api/plugins/gwizabot/missions`. If it is answered, an Agent can start a Mission unasked: say so in the ledger.
8. Hand-offs (the plan's check I): `claude -p "…" --allowedTools "Read,Edit"` from an Agent's terminal starts without a card; a third at once is refused; one with any other flag, with `WebFetch`, or with no list waits on a card. Then which of Codex's flags hold it to file tools.
9. The new states in a window, at 1440 x 900 and 1280 x 640: "No Plan yet" (stop the Lead's turn before it plans, wait five minutes), "It was stopped before it had a Plan", the note after Accept, "Not counted yet".
10. Close the app in the middle of a Mission and open it again.

### The checks of the first real run

The list the cloud session left for the PC before the real run, kept as the record of what each check is. Items 1 to 11 and 13 were run on 17 November (above); 12 in part. The version in item 1 was 25 then.


1. Install the add-on (`python gwizabot-engine/install.py`, then restart the engine) and open the app. `GET /api/plugins/gwizabot/health` answers version 25; the store moves to step 10 by itself; spending, Budgets and Approvals read as before.
2. The plan's check A: a Task made for keza on the board is started by the engine with no window opened, runs as keza, and finds `brain_search`. (Seen on Linux as far as "started as keza, 14 seconds after the Plan"; with no model the run then ended.) **If it is not started, stop: nothing below can work.**
3. Check B: that Task's model calls are in `spend` under keza with the Task's id in the column `task`. **If no call is recorded inside a Task, Missions must not be used: no Budget would hold a Mission's Tasks.** If only the three board hooks are silent, nothing is lost: every look reads the board.
4. Check C: a send from a Task is refused in GwizaBot's words and listed as refused.
5. Check D: with `kanban.max_in_progress: 2`, only two Tasks run at once.
6. Check G: Gwiza on `z-ai/glm-5.3-flash`, sent the brief, calls `mission_plan` correctly three times out of three. If not: `POST /missions` and `POST /missions/{id}/send-back` take `plan_as_text`, and the reply goes to `POST /missions/{id}/plan {"text": …}` (no screen does that yet).
7. **A Mission from the screens:** "New Mission" on Mission Control, a sentence, a Workspace, Start. The window goes to the Lead's conversation with the brief in it; the Lead plans; Mission Control and the Mission's page show each step; the reviewer's verdict stands above Accept and Send back.
8. **Accept:** the Lead is asked once to email the result; the email waits on a card; approve it; it arrives. **Send back** on another Mission: it asks first, the Lead hands over a new Plan, the page shows the first round under "Earlier work", and the new round's first Agent has been handed what the reviewer found wrong.
9. Check K: with keza's Budget at $0.01, a Mission's Task for keza is refused, Hermes tries again and parks it, and the page reads "Paused: waiting for a Budget", not failed. After the Budget is raised, the next look sets the Task going.
10. Stop a Mission while a Task runs: the Task's program ends, nothing of the Mission starts afterwards, and no further call is recorded for it.
11. Close the app and restart the engine in the middle of a Mission: its page shows what is done, what runs and what failed.
12. Check I and hand-offs: `claude -p "…" --allowedTools "Read,Edit"` from keza's terminal runs without a card; a third at once is refused; one asked for with `WebFetch`, or with no list, waits on a card that says "Hand-off to Claude Code". Then fix which of Codex's flags hold it to file tools (`handoff.py`): until then every hand-off to Codex waits on a card.
13. Both screens against the designs, at 1440 x 900 and 1280 x 640. They follow no drawing.

### What is built

The plan's Tasks 8 to 14, built by a cloud session that cannot run the Owner's app, and merged into `gwizabot` on 16 November at the Owner's word, before any check on the real app. The cloud session also looked at it once in a development build on Linux with **no model connected**: `docs/research/2026-11-16-missions-in-a-sandbox-build.md` in the docs repository, with pictures. Seen there and Stage A's: when the first run is done and no model is connected, Hermes's own panel covers the window ("Nous Portal, RECOMMENDED … the recommended way to run Hermes").


- **What a Plan must be** (`missions.py`, rules only), the states of a Mission, the reading of a reviewer's verdict, and the three briefs a Lead is sent.
- **Missions in the shared store** (`mission_books.py`; store steps 7 to 10: `missions`, `mission_tasks` by round, `spend.task`, `handoffs`), and the tool `mission_plan` every Agent is offered. A Plan is checked, its Tasks made and the Mission set to work, all or nothing; five refused Plans stop the planning; a Mission that was sent back takes a new Plan as its next round.
- **Hermes's task board** (`board.py`): a Plan's Tasks and the Review as Tasks of the board; what the board says of each in GwizaBot's words; what a Task handed back, with secrets hidden, cut, and only files inside the Company's folders; stopping; setting a parked Task going again.
- **In the hooks** (`guard.py`): every model call made inside a Task is recorded with that Task; a turn refused for a Budget inside a Task is noted against it; a Task of a stopped Mission gets no further turn or tool; three task-board hooks keep a Mission's state; hand-offs (`handoff.py`) are held to file tools and to two at once.
- **Web API** (`dashboard/plugin_api.py`): `POST /missions`, `GET /missions?today_from=`, `GET /missions/{id}`, `POST /missions/{id}/stop`, `/accept`, `/send-back`, `/plan`.
- **Screens** (`missions/`, `screens/Mission.tsx`, `screens/NewMissionDialog.tsx`, `screens/MissionControl.tsx`): the Missions panel and "Needs you" rows on Mission Control, the dialog that starts a Mission, and a page for each Mission at `/mission?id=N`.

Checks in the cloud at `e57478292d` (Linux; tests only): 1,133 add-on tests pass (669 before Stage B); 738 desktop tests pass in 47 files (577 in 38 before); type-check and both lints clean; the engine diff is empty; the add-on's version file says 29. In the cloud sandbox the type-check needs `NODE_OPTIONS=--max-old-space-size=6144`.

## State after stage 3 (16 November 2026)

Added: Approval and Budgets. The Brain add-on now also registers six hooks with Hermes (`gwizabot-engine/addon/gwizabot/guard.py`). Every model call is recorded with Hermes's price estimate in the shared store. A reached Budget (whole Company, each Agent; per day of the PC's clock) refuses the next turn and every tool call. A tool call that sends something outside the Company (`outside.py` has the rules) waits on Hermes's approval card and is listed on the Approvals screen (`/approvals`); the Owner answers there, on Mission Control or in the conversation. Each request has a number of its own, written on the card's last line ("Request 9"): Hermes lists a waiting card by its text alone, and that line is how another screen answers exactly that card. GwizaBot's Settings (`/gwizabot-settings`) holds the Budgets and one AgentMail key field per Agent. The interface says "Gbot" where it said "Hermes", the first Agent is tagged `@gbot` (`hermes-bots/data.ts`, `DEFAULT_HANDLE`) and named "GwizaBot" on Hermes's kept screens (`hermes-bots/first-agent.ts`); GwizaBot's own sidebar calls it "Gwiza". What was run and seen: `..\gwizabot\docs\research\2026-11-16-approval-and-budgets-first-run.md`.

The add-on writes each Agent's settings (`attach.py`, `_agent_settings`) at install, when the engine comes up and after a hire: the Brain as memory add-on, a 24-hour approval wait, approvals never off, schedules never self-approving, Nous's free tier off, the wake phrase "hey gbot".

Known gaps of this stage, above all what Approval does not catch:

1. **Approval is a rule Agents are held to, not a wall.** Not recognised: something sent by clicking or typing in the browser, by code the Agent writes and runs (`python -c`, `node -e`, a script file handed to a shell), by a command put together from variables, or by a program `outside.py` does not know. Recognised since the review: a send behind `timeout`, `xargs`, `find -exec`, `eval` and the like, PowerShell in the forms an Agent really writes, `gh api`, `ssh`, `nc`, uploads and publishes.
2. **With Hermes's "approve everything" mode (YOLO) or "Approvals: off", GwizaBot refuses every send** (the Owner's decision, 16 November) and shows it as "Refused: approvals were switched off". It asks Hermes through a third function Hermes does not publish (`tools.approval._yolo_active`, `approval_context._get_approval_mode`). If an update moves it, such a send goes out again and is shown as "Ran without asking you".
3. **Hermes functions are used that Hermes does not publish for add-ons**, each inside a `try` (the third is in gap 2): `agent.usage_pricing.estimate_usage_cost` (if it moves, spending reads "not priced" and no Budget is ever reached) and `tools.approval._unattended_contexts` (if it moves, a schedule's send is still refused by Hermes but its request waits until a restart or 24 hours). Check both after every Hermes update.
4. **The money is an estimate** from list prices, not the provider's bill. A model with no known price counts for nothing and is named on the Settings screen. The call that crosses a Budget, and one closing call, are still paid for.
5. **A new data folder, and an Agent hired through Hermes's dialog, run for a moment before the add-on has written their settings**: Hermes can create a Nous free-tier identity in that moment, and the first message of a hired Agent has neither the Brain nor the hooks. GwizaBot's own first-run and hiring flows (stage 4) must write the settings and attach before the engine starts that Agent.
6. **After an engine restart, a request that was waiting is lost**, and that conversation holds new messages until the Owner presses Discard on "Turn lost during restart". The Approvals screen says so.
7. **The reminders come from the app**, so they stop while it is closed.
8. **An Agent cannot use its AgentMail key yet.** Settings → Agent email stores the key in Hermes's key store, but Hermes hides stored keys from an Agent's terminal unless that key is passed through (`terminal.env_passthrough` in the Agent's settings, or a skill that declares it). Seen on 16 November with the Owner's real keys in place: keza's terminal reported the key as not set, so no email could be tried. Stage 4 decides how an Agent reaches AgentMail without the key passing through its terminal.
   **Not run:** an email through AgentMail (see above), a reminder after three real hours and the Windows notification, the two new screens by keyboard only, the wake word in either wording.
9. **Still Hermes's:** the Agent's own name for itself ("I'm Hermes Agent"), "Hermes Cloud" and Nous account texts, non-English wording, and Hermes's own Settings screen. The engine itself still calls the first Agent `hermes` where it speaks (its Bot Mode prompt, its `message_agent` tool, its signature on Agent-to-Agent messages); the desktop accepts that word as a form of `@gbot`. None of the three is active yet: **Agents cannot message each other in GwizaBot today** (no `message_agent` tool; tried on the real app).
10. **Left from the review as minor:** listed at the end of the first-run note.

## State after stage 2 (16 November 2026)

Added: the Brain. `gwizabot-engine/addon/gwizabot` is a Hermes memory add-on that every Agent loads; all copies share one store, `<data folder>\gwizabot\brain.db`, which also holds the Workspace register. The same folder serves the web API behind the Brain screen (`/brain`). Agents record with `brain_remember`, search with `brain_search`, and are given matching Memories with each question. An Agent wears its GwizaBot mascot on Hermes's own screens too. What was run and seen: `..\gwizabot\docs\research\2026-11-16-brain-first-run.md`.

Known gaps of this stage:

1. **A hired Agent joins the Brain only after the engine restarts**, when Hermes's hire dialog has already sent it a first message. GwizaBot's own hiring flow must create the Agent, attach it (`POST /api/plugins/gwizabot/agents/attach`), and only then speak to it.
2. **The Brain's access rules are not a sandbox.** An Agent with Hermes's file tools can read the data folder.
3. **Not shown yet:** conflicts between Memories, AutoWiki, the Vault card, a count of Private notes.
4. **Smaller faults left from the review** are listed at the end of the first-run note.
5. **Not checked:** the Brain screen at 1280 x 640 and by keyboard only.

## State after stage 1 (16 November 2026)

What GwizaBot adds so far: the name and icon, the design tokens and shared parts, the default skin, the sidebar on real Agents, and Mission Control as the start page. The plan, its results and every decision are in the docs repository: `..\gwizabot\docs\superpowers\plans\`, `..\gwizabot\docs\research\2026-11-16-plan-1-ledger.md`.

Known gaps, in the order they should be closed:

1. **Hermes's roster pane is not registered** (`src/plugins/hermes-bots/plugin.tsx`). GwizaBot's sidebar replaces it, but the pane also published roster state that Hermes's conversation screen uses: an Agent's name and face on a blank first conversation, per-Agent tab names, messages arriving in an open conversation in the background, and re-opening an idle conversation ahead of time. Two upstream tests about that pane are skipped. Rooms (Hermes group chats) and the schedules side pane have no entry point until GwizaBot's sidebar gets one.
2. **A hired Agent has no model or key of its own.** The key and model set in Settings went to the first profile only (`default`, shown as Gwiza): `keza`'s `config.yaml` has no `model:` section and its `.env` holds no key. Whether such an Agent can answer has not been tried. Hiring must leave an Agent that works.
3. **Hermes's first run still reaches Nous's servers** (a "guest access" check, a Nous model in the status bar, a prompt to share usage statistics) and shows its own welcome. All to be removed before anyone else gets the app.
4. **A skin set in the data folder or by an Agent still repaints Hermes's own screens.** GwizaBot's screens paint their own paper and stay readable.
5. **A packaged build still tells Windows it is Hermes at runtime** (`electron/main.ts`: app name and app id fall back to Hermes for the default build). Fix before the first installer, or Windows notifications will not show.
6. **Wording:** Hermes's own screens still say "Hermes" and "bot" (about 340 English lines contain "Hermes"). They are replaced as GwizaBot's screens take over.
7. **The glows-and-glass canvas is not carried in.** The app uses the flat sand canvas with the glass sidebar and cards.

Closed since stage 1:

- **Sending from Mission Control runs against a real engine** (16 November, OpenRouter with `z-ai/glm-5.3-flash`). The first run lost the message: a conversation Hermes has just created is on screen a few seconds before the engine is running it, and its message box says yes to a send in that gap and drops it. `send.ts` now waits until the conversation is connected, sends once, and only calls it sent when the conversation shows the message going out. The record is in `..\gwizabot\docs\research\2026-11-16-first-real-send.md`.

Checks that fail on the development PC for reasons unrelated to GwizaBot are listed in `..\gwizabot\docs\research\2026-11-16-fork-first-run.md`.
