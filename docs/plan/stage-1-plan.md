# Stage 1, the workbench: the plan

Status: written on 19 November 2026, after the Owner approved [the design of stage 1](stage-1-design.md). The building follows this page, step by step.

The design says what is built. This page says how, in what order, and how each step is known to be finished. What the code shows today is in [the ground stage 1 stands on](../engineering/stage-1-ground.md).

## How every step is worked

1. **Tests first** for Joyfillia's own parts. A part is written to make its test pass.
2. **The checks** of [JOYFILLIA.md](../../JOYFILLIA.md) are run: the engine's folders unchanged, the types, the lint, Joyfillia's own screens' tests, the add-on's tests. The full run of every test (about 40 minutes) is made at the end of steps 1, 2, 5 and 8.
3. **The real app.** The step is walked on the development data folder, and a picture of the real screen is shown to the Owner beside its drawing, with every difference named.
4. **Commit, pull, push.** Then the ledger and [what is built](../engineering/what-is-built.md) are brought up to date.

A step that is not finished is not called finished. A part that cannot be made to work in its step is left out and said so, never shown on sample data.

## Choices this plan makes

Each is in the [ledger](../decisions/ledger.md) as a ruling made for the Owner.

- **The window is not written new.** The engine's app already lays a window out in panes that fold and resize. Joyfillia's rail and list go in its left pane, the work in its middle pane, and its preview, files and terminal panes become the tool panel, in Joyfillia's look.
- **A Session is one of the engine's conversations**, started in the Workspace's folder with one Agent. Nothing new is stored for what is said in it. Joyfillia keeps only which Workspace it belongs to, its place in the list, and whether it is closed.
- **An Agent keeps its standing conversation.** It is reached from the JoyBot staff in the list, as today. Missions and the Chief of Staff's box go on using it.
- **A Workspace's folder is kept in Joyfillia's store**, beside its name. This is the one change to the add-on in stage 1.
- **The first Agent's tag stays `@joybot`.** It is saved in Rooms that exist; changing it is not part of the name.

## Step 0. Measure, before step 2

Read from the code, the engine's app seems to have nearly everything stage 1 shows. Reading is not proof. Each line below is tried on the real app, on the development data folder, and the result written in [what is built](../engineering/what-is-built.md). No product code is written in this step. Step 1 does not wait for it.

| Tried | Why it matters |
|---|---|
| Two conversations with one Agent in one folder, both working at once; closed and reopened after the app and the engine restart | Sessions (step 5) |
| A conversation started in a chosen folder: the Agent's files land there | Workspaces as folders (step 4) |
| A page the Agent writes shows in the preview by itself; the three sizes; a picture of it sent into the conversation | The preview (step 6) |
| The files panel on that folder: open, change, save, and the mark on a changed file | Files (step 6) |
| The Agent's commands seen as they run; a terminal of the Owner's own | The terminal (step 6) |
| A message typed while the Agent works: it waits, can be reordered, held, sent now | The queue (step 5) |
| The three levels of "Asks first": whether each can be set for one conversation or only for one Agent, and whether "read only" exists | "Asks first" (step 5) |
| A write outside the folder, by the file tools and by a command | The promise on New Workspace (step 4) |
| The banner and the sound when an Agent finishes while another page is open | Step 7 |
| The search box: whether Joyfillia can put its own rows in it and leave the engine's out | Quick actions (step 7) |
| The effort setting, the dial of how full a conversation is, and the summary of a long one | Step 5 |

If a line fails, the step that needs it is changed in this plan before it is built, and the Owner is told what he will get in its place.

Already known from the code, to be confirmed: a limit to one folder exists only for the file tools and only for the whole engine at once, and a command in the terminal is not held by it. So "Agents change files in this folder only" must be held by Joyfillia's own guard for the tools it knows, and the page that explains it must say that a command the Agent runs can still reach outside.

## Step 1. The name

**Built on 19 November 2026.** What was done and what stayed is in [what is built](../engineering/what-is-built.md#stage-1-step-1-the-name-19-november-2026).

**Built.** Joyfillia in the window's title, the first run, every message and the app's own details. JoyBot stays the heading of the staff. The short name the engine's kept screens use today is replaced in the wording of 147 marked files.

**Not touched.** The marker `JOYBOT:`, the folder names, the first Agent's tag, and the names inside the data folder.

**Done when.** No screen, message or window title shows the old short name. A search of the interface's wording finds none. The four engine tests that our earlier edit of the name broke pass again. A first start on the fresh data folder says Joyfillia from its first screen.

## Step 2. The window in four parts

**Built on 19 November 2026**, but for the tool panel's own look, which moved to step 6. What was done is in [what is built](../engineering/what-is-built.md).

**Built.** The rail (Home, one tile for each Workspace, the "!" and the dot). The list, with its sections that fold. One bar over the work, with the title, the tools, the search and the yellow button. The Owner at the bottom left. The tool panel's frame, empty and hidden. Approvals, the Brain, Settings and a Mission's page open in the place of the work, as they are. In a narrow window the list folds by itself and a button in the bar brings it back over the work.

**Reused.** The engine app's panes, their folding and their sizes.

**Done when.** At 1440 x 900 the real window matches the first screen's frame. At 1280 x 720 it matches the small-laptop drawing and everything can be reached. Every part of the frame can be reached by keyboard. Today's four screens work inside it as before.

## Step 3. Home

**Built on 19 November 2026.** What was done, and what differs from the drawing, is in [what is built](../engineering/what-is-built.md).

**Built.** The greeting, what needs the Owner, the Workspaces with what each spent today, the Missions, and the box to the Chief of Staff. Home takes the place of Mission Control, and the app opens on it.

**Reused.** Everything Mission Control reads today: Approvals, spending, Missions, the box.

**Left out until its stage.** "Free", "See Pro", the count of Workspaces, the Library tile.

**Done when.** Every number on Home is a real one from the store. An empty Company shows an honest empty Home. Mission Control's address leads to Home.

## Step 4. Workspaces as folders

**Built on 19 November 2026.** What was done, and what differs from the drawing, is in [what is built](../engineering/what-is-built.md).

**Built.** New Workspace as drawn: the folder, the name, the tile. The folder kept in the store. A Workspace that has none asks for one the first time it is opened. The Workspace's tile on the rail and its page in the list. Joyfillia's guard refuses a change outside the folder by the tools it knows.

**Changes the add-on.** One new field, with its tests; the add-on's version goes up; the engine is restarted once, after a look at Approvals.

**Left out until stage 2.** "On your plan": the choice in the dialog is the key the Owner has.

**Done when.** A Workspace made from an empty folder appears on the rail. A Session there writes its files in that folder. A write outside it by a file tool is refused and said plainly. The page that explains the limit says what it cannot stop.

## Step 5. Sessions, the conversation and the message box

**Built on 19 and 20 November 2026**, with the hold on the folder that step 4 named. Not built: the drawn look of the queue, and the dial for how full a conversation is. What was done is in [what is built](../engineering/what-is-built.md).

**Built.**
- Sessions in the list, each showing New, Working, Needs you or Ready. New, rename, reorder, close. Closed ones kept to read. All back after a restart.
- The new Session as drawn: the conversation alone, the Agent's character, the question, the starting points. A starting point puts a plain first message in the box.
- The conversation with no bubbles: a face and a name at the start of every line. Under a reply, what the Agent made and ran, with "Show". The line of what it does now, with "Open the terminal". On a reply: copy, reply, the time it took.
- The message box: the queue, "Asks first", "Thinks hard", the dial, and commands typed with `/`.

**Reused.** The engine app's conversation, its queue, its settings for asking and for effort, its dial and its summary. They are given Joyfillia's look and words, not written again.

**Done when.** Two Sessions in one Workspace work at once and each shows its own state. The app is closed in the middle and both are found as they were. A message typed during work waits and can be moved, held and sent now. With "Asks first" on, a change waits for the Owner. A send from a Session still waits for his Approval, and a Budget still stops spending.

## Step 6. The tool panel

**Built on 19 and 20 November 2026**, as one glass panel of our own. Not built: stars and earlier versions in Files. The rest is in [what is built](../engineering/what-is-built.md).

In this order: terminal, files, preview.

**Built.** The panel in Joyfillia's look, with its tabs in the bar. Terminal: the Agent's commands as they run, and a terminal of the Owner's own. Files: as drawn, with the changed marks and a file opened to read and edit. Preview: the page at the size of a desktop, a tablet or a phone, and a picture of it sent into the conversation. The panel is hidden until there is something to show, opens by itself when the Agent first makes something, and can fill the window.

**Left out until its stage.** "Comment" and "Share" on the preview; the Brain and plugins as panels.

**Found in the measuring.** The preview does not show in today's window; finding why is the first job. The three sizes and the picture sent into the conversation are not in the engine's app and are built here.

**Done when.** In a new Session nothing is shown on the right. The Owner asks for a landing page; the panel opens by itself on the preview; the three sizes work; the picture arrives in the conversation. A file changed by the Agent is marked in the files panel. A command the Agent runs is seen in the terminal while it runs.

## Step 7. Quick actions, the banner and the sound

**Built on 20 November 2026.** The banner and the sound are the engine app's own, left on. What was done is in [what is built](../engineering/what-is-built.md).

**Built.** Ctrl K as drawn: "Do" (New Session, New Workspace, Open the terminal, Hire an Agent) and "Go to" (the open Sessions, a file, Home). A banner and a sound when an Agent finishes or needs the Owner while he is elsewhere, with the mark on the Session and on the rail.

**Done when.** Every row of quick actions leads where it says, by keyboard alone. An Agent that finishes in a Session that is not on screen raises the banner once, plays the sound once, and marks its Session and its tile. The sound can be turned off in Settings.

## Step 8. The Owner's first run

**Built.** Nothing new: what the run finds wrong is put right.

**Tried by the builder on 20 November 2026** with made-up names and no real key; two faults were found and put right. It is in [what is built](../engineering/what-is-built.md#stage-1-the-trial-of-the-first-run-path-20-november-2026). The Owner's own run is still to come.

**How.** A new data folder, app storage of its own, the Owner's own key, a clock. The Owner does it himself: the first run, a Workspace from an empty folder, a Session, "make me a landing page", the page in the preview. The time is written down against "a first finished piece of work in under 15 minutes".

**Done when.** Every line of "How it is known to be done" in [the design](stage-1-design.md) holds, the full checks have been run, and the Owner says stage 1 is finished.

## What can go wrong

| Risk | What is done |
|---|---|
| The engine's conversation cannot be given the drawn look without editing many of its files | The look is given from Joyfillia's own stylesheet first. Each edit to an engine app file is small and marked. If a part needs more than that, it keeps the engine's shape in Joyfillia's colours, and the Owner is shown the difference |
| "Asks first" can be set only for an Agent, not for one Session | The box says so in plain words, and the setting is the Agent's |
| "Read only" does not exist in the engine | It is held by Joyfillia's guard for the tools it knows, or left out and said so |
| A hold on the folder cannot cover commands | New Workspace keeps its promise for file tools; the explaining page says what a command can still do |
| An engine restart loses a waiting Approval | Approvals is looked at before every restart; none is made while a request waits |
| The name change breaks tests that look for the old wording | The tests are changed with the wording, in the same commit, and the full run is made at the end of step 1 |

## What follows stage 1

The hand-off check that was moved from stage 1, and the four checks before stage 2, in [the roadmap](roadmap.md). A date for the first public release is set when stage 1 has shown the pace.
