# Stage 2, your own plan: the ground

What was measured before any design or code of stage 2, on 20 November 2026. This page answers the four checks the [roadmap](../plan/roadmap.md) puts in front of stage 2, as far as they could be answered without changing the Owner's own settings. It names the engine and the vendors' programs, as this folder may.

## What is on this computer

| Program | Found | Signed in |
|---|---|---|
| Claude Code | `claude`, version 2.1.329, installed with npm | Yes, on the Owner's plan: a one-word request was answered in 19 seconds |
| Codex | `codex`, version 0.170.0, installed with npm and as a Windows program | Yes, "Logged in using ChatGPT" |

## What the engine already has

- **A runtime that hands whole turns to the Codex program** (`agent/codex_runtime.py`, `agent/transports/codex_app_server*.py`, described in `website/docs/user-guide/features/codex-app-server-runtime.md`). It is off until asked for (`model.openai_runtime: codex_app_server`, or `/codex-runtime on`). It starts `codex app-server` as a child program, signs in through the person's ChatGPT plan, and shows the program's steps in the conversation as they happen. The engine's own files are not touched.
- **Nothing of the same kind for Claude Code.** The engine can talk to programs that speak the "agent client protocol" (`agent/acp_client.py`, `acp_adapter/`), and it has one such client for GitHub Copilot. Claude Code is reached today only as a command an Agent runs: the hand-off that JoyBot's guard already counts and limits (`joybot-engine/addon/joybot/handoff.py`).
- **A list of sign-ins** in the engine's app, from which Joyfillia already leaves out the row for a Claude plan (`apps/desktop/src/api/config.ts`, marked), because a plan's sign-in may not be passed through another app.

## The four checks

### 1. Approval and the Budgets still hold

**Not as they are. A limit can be put in their place.**

- On the Codex runtime the program runs its own commands and file changes. They do **not** pass JoyBot's guard: the engine's hook before a tool call is not called for them (read in `agent/transports/codex_app_server_session.py` and `hermes_tools_mcp_server.py`). So no card of Joyfillia's is raised for a send made inside the program, the hold on the Workspace's folder does not see it, and "Reads only" does not stop it.
- The program has a sandbox of its own, and the engine picks its level from one setting. **Measured on this computer** with the program run by itself at the level "workspace-write": it wrote a file in its folder, and a send to a site on the internet failed ("connection failed"). So at that level an Agent on a ChatGPT plan can read and write files in its folder and cannot send. This is the limit the roadmap names: "an Agent on a plan is limited to reading and writing files".
- When the program wants to do more than its level allows, it asks, and the engine shows its own card for a dangerous command. That card is not JoyBot's and is not listed on Approvals.
- The engine's own tools that the program may call back for (web search, reading a page, pictures) do pass the guard.
- **Budgets:** a turn on a plan has no price. The books already know a call "on plan" and count runs instead of dollars (built, proved by tests only). Whether the count is fed on the Codex runtime was not tried.
- **Claude Code:** a hand-off held to file tools needs no Approval; one that may do more waits for the Owner like a send; two run at once at most. That is built and tested, and has not run on the real app.

### 2. The engine can run a vendor's program without being edited

**Yes for Codex, by a setting. For Claude Code only as a command.** No engine file needs a change for either. Switching the Codex runtime on writes into the person's own Codex settings file (`~/.codex/config.toml`): the engine adds itself there as a tool server, sets the sandbox level, and copies over the person's connected tools. That is a change to a file outside Joyfillia, on the Owner's computer, so it was **not** switched on in this measuring.

### 3. It works on Windows

**Yes, for both programs run by themselves.** Claude Code answered. Codex wrote its file and was held by its sandbox. The Codex program took three minutes for two small steps, most of it before the first step. The engine's Codex runtime itself was not started on Windows, for the reason under check 2.

### 4. The vendor's conditions are met

**As far as can be seen from here.** In both cases the vendor's own program does the work, unmodified; the person signed in inside that program; Joyfillia reads no sign-in and no token. Whether each vendor is content with its program being started by another app, for a person on a plan, is theirs to say: the roadmap's two letters ask it, and each program gets a switch to turn it off.

## What this means for the design

1. **Codex first.** It is the one the engine can run as an Agent's whole turn today.
2. **An Agent on a plan is held to its folder and cannot send.** The sandbox does it; the screens must say it in plain words, and "Asks first" must show what it means there.
3. **Claude Code stays a hand-off** in stage 2: an Agent that thinks on a key or on a ChatGPT plan gives a Task to Claude Code. A whole Agent on a Claude plan needs a piece the engine does not have.
4. **Switching a plan on changes the person's own Codex settings.** It needs their yes on the screen, said plainly, and a way back.
5. **Starting a bare vendor program loads everything the person has set up in it.** The one-word request to Claude Code read the Owner's whole setup first. A hand-off should start the program with as little of that as it can.

## Measured after the Owner's yes (20 November 2026)

**The engine's own switch was read before it was used, and is not used.** Besides adding itself, it rewrites the plug-in list of the person's own settings file, sets the lock for all of the person's own work in the program, puts the engine's tools into every conversation the person has there, and copies each connected app of the Agent into that file, a mail tool's key among them. An Agent on the plan would also have had every plug-in of the person's own setup.

**A folder of Joyfillia's own works.** The program honours `CODEX_HOME`. With it set to a folder inside the data folder:

- the engine's own writer wrote the settings there (the lock, the engine's tools) and the person's own file was byte for byte the same;
- the program said "Not logged in" there, while the person's own setup stayed signed in: the sign-in is kept per folder, so one more sign-in is needed;
- the program's lock, tried without a model (`codex sandbox`): a file was written inside the folder it was started in; a write outside it was refused ("Access is denied"); a send failed; **a file outside was read**. The temporary folder of the computer can also be written.

So an Agent on the plan can read any file on the computer that the Owner can read, and can send none of it. What it reads does go to the plan's provider as part of the conversation. This is said on the page in its own words when step 5 looks at the lock again.

## Not measured

- The engine's Codex runtime on the real app: a turn, its steps in the conversation, its card, what it costs in time.
- Whether the Brain reaches an Agent on the Codex runtime. The engine's document says its own memory tool does not; JoyBot's Brain is an add-on of another kind and was not tried.
- The run counter on a plan.
- A hand-off to Claude Code started by an Agent on the real app.

Each of these needs the Codex runtime switched on, or spends the Owner's plan, and is left for after his yes.
