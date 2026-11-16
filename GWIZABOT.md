# GwizaBot: working in this fork

This repository is a fork of Hermes Agent at release `v0.23.1` (remote `upstream`), on branch `gwizabot`. GwizaBot is built on top of it. The design, plans and research notes live in the sibling repository `..\gwizabot` (`docs/`).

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

## Stage 4: Stage A is built (17 November 2026)

The plan is `..\gwizabot\docs\superpowers\plans\2026-11-16-plan-4-setup-and-missions.md`; its ledger, with every decision as a `Ruling:` line, is `..\gwizabot\.superpowers\sdd\2026-11-16-plan-4-setup-and-missions\progress.md`; what was run on the real app is in `..\gwizabot\docs\research\2026-11-17-plan-4-checks.md`. Stage A (a Company that works from nothing) is built. It is **done** only when the Owner has started GwizaBot on a new data folder with his own key, hired an Agent and approved a test email. Stage B (Missions): its engine side is built, tests only; see the next section.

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

## Stage 4: Stage B's engine side is built in the cloud (16 November 2026). TESTS ONLY

Built by a cloud session that cannot run the app, on branch `room/stage-b-missions-ajmy26p5v4` (commits `915dffa3ba`, `6bbbe80afc`, `babb6ec777`, `ac543d0fc1`): the plan's Tasks 8 to 11. **None of it has run on the real app.** It is proved by 318 tests, the board's against a temporary `kanban.db` made by Hermes's own functions. The ledger (`docs/research/2026-11-16-plan-4-ledger.md` in the docs repository, same branch name) has every `Ruling:`. Tasks 12 to 16 (the screens, Review end to end, hand-offs, the test workflow, the record) are not started. No screen calls any of this yet.

Before this branch is merged, on the PC, in this order:

1. Install the add-on (`python gwizabot-engine/install.py`, then restart the engine) and open the app. `GET /api/plugins/gwizabot/health` answers version 22; the store moves to step 7 by itself; spending, Budgets and Approvals read as before.
2. The plan's check A: a Task made for keza on the board is started by the engine with no window opened, runs as keza, and finds `brain_search`. **If it is not started, stop: nothing below can work**, and Missions need another way to run Tasks, which is not built.
3. Check B: that Task's model calls are in `spend` under keza with the Task's id in the new column `task`; the hooks `kanban_task_claimed`, `kanban_task_completed` and `kanban_task_blocked` reach the add-on. **If no call is recorded inside a Task, do not merge: no Budget would hold a Mission's Tasks.** If only the three board hooks are silent, nothing is lost: every look reads the board.
4. Check C: a send from a Task is refused in GwizaBot's words and listed as refused.
5. Check D: with `kanban.max_in_progress: 2`, only two Tasks run at once.
6. Check G: Gwiza on `z-ai/glm-5.3-flash`, sent the brief from `POST /missions`, calls `mission_plan` correctly three times out of three. If not, `POST /missions` with `"plan_as_text": true` asks for a fixed layout, and the reply goes to `POST /missions/{id}/plan {"text": …}`.
7. A two-Task Mission for keza and shema with teta as reviewer, from `POST /missions` to the reviewer's verdict: `GET /missions/1` shows each step (ready, running, done; then in Review; then the Owner's to decide), what each Task handed back, and what it cost.
8. Check K: with keza's Budget set to $0.01, a Mission's Task for keza is refused, Hermes tries again and parks it, and `GET /missions/{id}` reads "paused" and `waiting_reason: "budget"`, not failed. After the Budget is raised, the next `GET` sets the Task going and Hermes starts it.
9. Stop a Mission while a Task runs (`POST /missions/{id}/stop`): the Task's program ends, nothing of the Mission starts afterwards, and no further call is recorded for it.
10. Close the app and restart the engine in the middle of a Mission: its page shows what is done, what runs and what failed.

Known gaps of this part, first:

1. **Nothing here has met the real engine.** Each item above is something the tests could not show.
2. **The Lead is told "You will be told when they are done", and nothing tells it.** It next hears of its Mission when the Owner accepts it or sends it back.
3. **A Mission whose Lead never hands over a Plan stays "planning"** until the Owner stops it. A Lead whose Plan is refused again and again is held only by its Budget.
4. **A Mission that was sent back takes no new Plan yet.** That is the plan's Task 13.
5. **A Mission's cost leaves out what its Lead says after planning** (being told of results, emailing the report). Those calls are in the day's spending and the Budgets as always.
6. **A Mission's first Task starts up to a minute after its Plan is accepted**: GwizaBot never asks Hermes to "dispatch now", which the research note reads as ignoring the limit on Tasks at once.
7. **One more Hermes part is used that Hermes does not publish for add-ons**: its task-board functions, in `board.py` only. Check it after every Hermes update: if it moves, Missions say the task board cannot be reached and nothing else breaks.

What is built:

- **What a Plan must be** (`missions.py`, rules only): two to six Tasks, each for a Member of the Mission's Workspace or the Lead itself, a reviewer with no Task, Tasks waiting only for earlier ones. A refused Plan gets one sentence the Lead can act on. The eight states of a Mission and the reading of a reviewer's verdict are here too.
- **Missions in the shared store** (`mission_books.py`, store step 7: `missions`, `mission_tasks`, `spend.task`), and the tool `mission_plan` every Agent is offered (`__init__.py`). A Plan is checked, its Tasks made and the Mission set to work, all or nothing.
- **Hermes's task board** (`board.py`): a Plan's Tasks and the Review as Tasks of the board; what the board says of each in GwizaBot's words; what a Task handed back, with secrets hidden, cut to 4,000 characters, and only files inside the Company's folders; stopping; setting a parked Task going again.
- **In the hooks** (`guard.py`): every model call made inside a Task is recorded with that Task; a turn refused for a Budget inside a Task is noted against it; a Task of a stopped Mission gets no further turn or tool; three task-board hooks keep a Mission's state.
- **Web API** (`dashboard/plugin_api.py`): `POST /missions`, `GET /missions?today_from=`, `GET /missions/{id}`, `POST /missions/{id}/stop`, `/accept`, `/send-back`, `/plan`.

Checks in the cloud at `ac543d0fc1`: 987 add-on tests pass (669 before); the 38 desktop files pass as before (577; no desktop file was changed); type-check, both lints clean; the engine diff is empty; the add-on's version file says 22. In the cloud sandbox the type-check needs `NODE_OPTIONS=--max-old-space-size=6144`.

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
