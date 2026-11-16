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

## Stage 4, in progress (16 November 2026)

The plan is `..\gwizabot\docs\superpowers\plans\2026-11-16-plan-4-setup-and-missions.md`; its ledger is `..\gwizabot\docs\research\2026-11-16-plan-4-ledger.md`. Built so far:

- **Customise an Agent.** The Owner gives any Agent a name (any script) and one of the eight characters; both live in the Agent's own record, `ui_meta.gwizabot`, written with `profiles.configure`. GwizaBot's screens read them through `agents.ts` and `looks.ts`; Hermes's kept screens through `hermes-bots/first-agent.ts` (`ownerGivenName`) and `gwizabot/face.tsx`. The first Agent is "Gwiza" until renamed; its tag is `@gbot` until then.
- **Settings.** `attach.py` now also writes, for every Agent, `auth.adopt_external_logins: false` (no borrowed Claude Code or Codex sign-ins), an answered "no" to the usage-statistics question and `onboarding.profile_build: off`; and for the Company, in the first Agent's folder, `onboarding.run: false` and `kanban.max_in_progress` from the PC's memory.

Known gaps of what is built so far:

1. **A renamed Agent still introduces itself with its old name.** Its instructions (`SOUL.md`) are written in the plan's Task 3. A standing conversation keeps old instructions until `hermes -p <agent> sessions refresh-prompts` is run.
2. **Colours cannot be chosen apart from characters**, and there are no pets: the drawings carry their own colours.
3. **Two test files stop at their 60-second start-up limit in a full run on the development PC** (`hermes-bots/bot-delete.test.ts`, `hidden-bots.test.ts`); alone they pass.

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
