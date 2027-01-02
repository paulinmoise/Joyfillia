# Joyfillia: what is built

The state of the app on 19 November 2026, for builders. Everything here was built before Joyfillia had its name, as the staff side of the app. It is the ground the [roadmap](../plan/roadmap.md) starts from.

Three words are used with care on this page:

- **Seen**: run on the real app, on the Owner's computer, with his key.
- **Tests only**: proved by automatic tests, not yet run on the real app.
- **Not run**: neither.

In this page "the engine" is the engine named in [foundations](foundations.md).

## Where the code is

| What | Where |
|---|---|
| Joyfillia's screens (the bundled plugin) | `apps/desktop/src/plugins/joybot/` |
| Joyfillia's add-on for the engine | `joybot-engine/addon/joybot/`, installed with `joybot-engine/install.py` |
| Its tests | beside each screen (`*.test.ts`, `*.test.tsx`); `joybot-engine/tests/` |
| The marked edits to the engine app's desktop files | `git grep -n "JOYBOT:"` |

The add-on is at version 35.

## The app and its look

- **The app opens under its own name and icon**, on its own skin, with Mission Control as the start page. Its name on screen is still JoyBot: the change to Joyfillia is the first work of stage 1.
- **The paper.** Every screen of ours paints the dotted cream paper with six blurred glows itself (class `canvas-paper`, pinned to the window so the sidebar and the page show two parts of one picture). Values are in `ui/tokens.css`; the glows are `ui/canvas-glows.svg`. The engine app's own screens, its title strip and its status bar stay flat in the skin's colours.
- **The sidebar** lists the real Agents with their character, role and last message. With the engine gone it says so, keeps the last list dimmed, and recovers.
- **The characters move** (`ui/mascots/`): a mood all the time (idle breathes, working bops, waiting breathes faster), and a move of its own every few seconds. Every move faces the front: the drawings are flat, so nothing turns, spins or leans past 20 degrees, and a test refuses it. A click makes a character show off. Nothing moves while the window is hidden, and people who ask Windows for less motion get still characters. Not done: three more moods (thinking, blocked, done), eyes that follow the pointer, limbs.
- **A conversation wears our look** through one stylesheet (`ui/chat.css`) that changes no component of the engine's app: one sheet of glass on the paper, what the Owner said as an ink bubble on the right, a white field to type in. Each reply opens with its Agent's character and name; that is the one marked edit to a component of the engine's app.
- **The Mission screens** (a Mission's page, the Missions card, the "New Mission" dialog) follow no drawing. They were given Mission Control's look and seen at 1440 x 900 and 1080 x 700. The Owner has not said yes to them.

## JoyBot, the staff

- **An Agent has a name in any script, a role and one of eight characters**, kept in the Agent's own record. Renaming shows on every screen within a second.
- **Who an Agent is.** Each Agent is given a text about itself (its name, role, Company and Owner). A text the Owner wrote is never replaced.
- **Hiring** is our own dialog. A new Agent is created already told who it is, joins the Brain and its Workspace, and says hello once. Seen: hired into a Workspace in 11 seconds. A hire that breaks off shows as "Not finished" with one button.
- **The first run** has three steps: your name and your Company's name; one key; meet the Chief of Staff. Seen on a new data folder with a made-up key. A first run with a real key has not been seen.
- **Settings every Agent gets**: no sign-in picked up from the computer, no setup chat of the engine's own, a limit on Tasks at once from the computer's memory.

## The Brain

- **One add-on loaded by every Agent, one store.** Agents record with `brain_remember`, search with `brain_search`, and are given matching Memories with each question.
- **Seen:** a Memory one Agent recorded was found by another Member in a new conversation after the engine and the app were restarted. An Agent outside the Workspace did not find it. The Owner's correction replaced an Agent's version; a deleted Memory was gone from search and from the store's files. An Agent recorded a fact stated in passing without being told to.
- **Several programs writing at once:** four programs writing 2,000 Memories to a new store lost one writer at first, and none in eight runs after the fix.
- **Not shown yet:** conflicts between Memories, a count of Private notes. (Readable notes are built: stage 4.) **Not checked:** the Brain screen at 1280 x 640 and by keyboard only.

## Approval and Budgets

- **Every model call is recorded** with the engine's price estimate in the store.
- **A Budget reached** (the whole Company, or one Agent, per day of the computer's clock) refuses the next turn and every tool call. Seen: with the Company's Budget at $0.03, the Chief of Staff was refused at $0.0301 and five more tries spent nothing; raised in Settings, it answered at once.
- **A send outside the Company waits on a card** and is listed on the Approvals screen. The Owner answers there, on Mission Control or in the conversation. Each request has a number of its own, written on the card's last line, which is how another screen answers exactly that card. Seen for a web request and for an email.
- **A send inside a schedule or a Task is refused, not asked**, in our own words.
- **With "approve everything" on in the engine, every send is refused**, at the Owner's word.
- **An Agent's own email:** connected as an app in that Agent's settings, the key named and never written. Settings has a field for each Agent's key and "Send a test email". Seen: two test emails approved and received.

## Missions

- **What is built:** the rules of a Plan, the states of a Mission, the reading of a reviewer's verdict, and the three briefs a Boss is sent (`missions.py`); Missions in the store (`mission_books.py`); the engine's task board underneath (`board.py`); the screens (`missions/`, `screens/Mission.tsx`, `screens/NewMissionDialog.tsx`); the web address (`POST /missions`, `GET /missions`, `/stop`, `/accept`, `/send-back`, `/plan`).
- **Seen on the real app** (17 November, `z-ai/glm-5.3-flash`): nine Missions, 148 model calls, $0.22. A Task started 13 to 51 seconds after its Plan, with no window opened, as its Agent, and found the Brain. Every call inside a Task was recorded with it. A Mission ran from the dialog through Plan, Tasks and Review to the verdict above Accept and Send back. After Accept, the Boss's email was on the card eleven seconds later. Send back ran a second round with the first shown as "Earlier work". A Budget reached during a Mission paused it and never failed it. Nothing started after Stop. After an engine restart in the middle, the Task was started again.
- **Four Tasks at once:** 13 engine programs, 1.8 GB together, processor peak 67%. That the app stayed usable was not written down.
- **Hand-offs to Claude Code:** with file tools only one starts unasked; with anything more it waits for the Owner; two at once; refused inside a Task. Only the card for a hand-off with a web tool has been seen. None has been started.
- **Work on a plan** reads "on your plan", never "$0.00", and is in no Budget. Tests only.

## The numbers

| What | Number |
|---|---|
| Add-on tests | 1,134 pass |
| Tests of our own screens (`src/plugins/joybot`) | 733 pass, in 45 files |
| The engine's folders against release `v0.23.1` | no difference |
| Memory with the app open and one Agent, in a development build | about 1.6 GB |

### The checks, run from this repository's folder (19 November 2026)

The first run of every check in [JOYFILLIA.md](../../JOYFILLIA.md) from this folder, on the Owner's computer, from PowerShell with the tools active.

| Check | Result |
|---|---|
| The engine's folders against `v0.23.1` | no difference |
| `typecheck` | passes |
| `lint` | passes: no errors, 388 warnings |
| The add-on's tests | 1,134 pass, after one fix to a test (below) |
| `test:ui` | 14,530 pass, 1 fails, 2 skipped, in 39 minutes |
| `test:desktop:platforms` | 3,954 pass, 42 fail in 24 files, 211 skipped |

- **The add-on's tests** first failed in three places, all in the Approvals list. The tests asked their requests on 16 November and the list measured the longest wait on the computer's clock, so from 17 November on every request in them had timed out. The test now uses its own clock. The add-on was not changed.
- **`test:ui`:** the one failure is a test of the engine's app (`hermes-bots/cron-prompt.test.ts`) that starts `sh`, which PowerShell does not have. Every test of our own screens passes.
- **`test:desktop:platforms`:** all 42 failures are tests of the engine's app, none of ours. Four were caused by us: `scripts/smoke-browser-host-screens.test.mjs` looked for the engine's name in the start-up screens. They pass since the name became Joyfillia (below), which leaves 38. The others are not about this computer's work: tests for Linux and Mac (the tray, signing, crash files), tests that start `python3` from the computer and not the engine's own Python (it lacks a library the engine needs), packaging and signing of an installer, an SSH connection, and Git's line endings and links on Windows. Whether they pass on the engine's own release on Windows has not been checked.
- An earlier count on this page, "a full desktop run: 2,291 passed, 19 skipped" on 17 November, was made in the earlier folder. How it was run is not recorded, and it is not the same as the runs above.

## Known gaps

**Approval and money**

1. Approval is a rule, not a wall ([foundations](foundations.md)).
2. After Stop, a Task that is still running can make a few more paid calls, until its turn ends. On the real run none was recorded; a call in flight was not tried.
3. What a Mission "cost so far" counts of its Boss is rough. Budgets are not touched by this: they count every call.
4. An engine restart while a request waits for Approval loses the request.
5. The reminders of a waiting Approval come from the app, so they stop while it is closed.
6. Nothing switches hand-offs off for a person other than the Owner. On any computer where Claude Code is installed and signed in, an Agent can start a file-only hand-off unasked. Stage 2 adds the switch.

**Missions**

7. A Boss on a small model can use up its five tries at a Plan: one Plan in four took four calls. Since then a refusal names everything wrong at once; whether that is enough is not measured.
8. A Mission is started from a dialog, not from the box at the bottom of Mission Control, which still sends a message to the Chief of Staff. No model can be chosen for a Mission on screen.
9. The Boss is told "You will be told when they are done", and nothing tells it.
10. A Task that cannot run for want of a model reads "Failed: it broke off and was not finished".
11. A Mission's first Task starts up to a minute after its Plan is accepted.
12. The reason a Plan was refused is shown to the Owner in the words written for the Boss. A file a Task handed back is shown by name and cannot be opened from the page.
13. A new Company cannot run a Mission until a second Agent is hired, and "install to a first Mission in under 15 minutes" has not been timed.

**The staff and the first run**

14. A key is not tested when it is typed. A wrong one shows one screen later.
15. An Agent's email tools follow its conversation, not the save: an awake conversation keeps the tools it started with.
16. An Agent that called itself by the engine's name many times in one old conversation may keep saying so there. New Agents are told who they are before their first message.
17. Colours cannot be chosen apart from characters.
18. Mission Control greets without the Owner's name.
19. Agents cannot message each other today.

**What is still the engine's own on screen**

20. The conversation with one Agent and Rooms are the engine app's screens in our look. Rooms and the schedules pane have no entry point in our sidebar yet.
21. The engine app's own Settings, its models-and-keys pages, some wording, and its non-English text. One of its pages still recommends its maker's own service.
22. A skin set in the data folder or by an Agent still repaints the engine app's own screens. Ours stay readable.

**Not looked into**

23. Whether an Agent can call our web address from its own terminal and so start a Mission unasked.
24. Whether ending a Task's program ends its run on Windows in every case.
25. Any program other than the engine and a Task's own that loads the add-on (an Agent started from a terminal; a Loop, if the engine runs one apart) may write off an Agent's waiting request. Check it when Loops are built.

## The checks on the real app (19 November 2026)

The app was started from this repository's folder for the first time, on the development data folder, with a new engine. It opened on Mission Control with the real Agents, and a conversation with an Agent worked. Then the nine checks that were open were run: five Missions (13 to 17) on `z-ai/glm-5.3-flash`, about $0.10 in all. Eight hold. One was not run.

| | Check | Result |
|---|---|---|
| 1 | A send from a Task is refused | **Seen.** A Task's email was refused, nothing waited for the Owner, and Approvals listed it as "Refused: asked from inside a Task. Nothing leaves your Company from a Task" |
| 2 | How many tries a Boss needs for its Plan | **Seen.** Four Missions started from the dialog; each Plan was accepted on the first try (before: one in four took four) |
| 3 | A Plan that names an Agent by its name | **Seen in part.** The four Plans gave their Tasks to Frank and Shema and were accepted. Whether the Boss wrote the name or the id in its call was not read |
| 4 | Paid calls after Stop | **Seen.** Stop was pressed one second after a Task's second model call. Nine minutes later that Task had made no further call, and no other Task had started. Gap 2 did not show; a call in flight at the moment of Stop is still not tried |
| 5 | A Task that makes a Task of its own | **Seen.** Refused in our words ("a Task of a Mission does its own work and no more…"). After Stop, the Review never started and nothing of the Mission ran |
| 6 | An Agent calling our web address from its terminal | **Seen.** `curl` got 401. The sign-in the address asks for is not in the terminal's surroundings, and a call with it empty got 401 too. An Agent cannot start a Mission this way |
| 7 | Hand-offs to a vendor's program | **Not run.** It starts the Owner's own Claude Code on his plan for the first time and leaves cards waiting for him. It is done with the four checks before stage 2 ([roadmap](../plan/roadmap.md)) |
| 8 | The new states in a window | **Seen** at 1440 x 900 and 1280 x 640: "No Plan yet" five minutes after a Boss that wrote none, with "Not counted yet"; after Stop, "It was stopped before it had a Plan" |
| 9 | The app closed in the middle of a Mission | **Seen.** The engine went on: the Tasks and the Review finished with the window closed. Opened again, the app showed the Mission as "Yours to decide" with the Review's verdict |

Seen on the way, and not put right:

- A Mission stopped before it had a Plan reads "Nothing spent yet", though its Boss made one paid call. This is gap 3.
- Mission Control said "2 working" for a short while after a Mission's last Task had ended.
- After the app is opened again it returns to the last conversation, not to Mission Control.
- An Agent that has not woken since the add-on's last version is listed as "not connected to the Brain yet" until it next works.

After the run the test Missions were stopped and the six Memories they made were deleted. Nothing waits for the Owner.

Still open, for the Owner himself: a first run on a new data folder with his own key, hiring an Agent, and approving a test email.

## Stage 1, step 1: the name (19 November 2026)

The app is Joyfillia: the window's title, the first run, the About box, the app's id for Windows (`com.joyfillia.desktop`), the name an installer would carry, and the wording of the engine app's kept screens (821 places in 186 files). An Agent is told the Owner runs the Company "with an app called Joyfillia".

- **Checks.** The engine's folders unchanged. Types and lint pass. Our own screens: 733 tests pass. The add-on: 1,134 pass. `test:desktop:platforms`: 40 failed in the full run, all in the 24 files of the engine's app that failed before, less the start-up screens' file, which now passes; two tests of `plugin-files-spellings.test.ts` failed in that run, while the app and a measurement were running beside it, and pass when run alone. The full `test:ui` was not run again after the name; it is run at the end of step 2.
- **On the real app.** The window says Joyfillia, with the Company as it was.
- **The app's own storage** follows the app's name, in a folder of that name under `%APPDATA%`. On the Owner's computer the earlier folder was copied to the new name by hand, and is left where it was. The data folder did not move.
- **Not changed, on purpose.** The first Agent's tag `@joybot`. The notes the guard writes to an Agent, signed "JoyBot:", and the mark on a send's card: Approval finds its cards by that mark. The folder and plugin names.
- **Still open.** About 30 lines of the engine app's wording still carry the engine's name, on screens about its maker's hosted service and free allowance, which Joyfillia does not lead to. A line the engine itself writes into a conversation when it shuts down names the engine; it cannot be changed without editing the engine. A first start on the fresh data folder has not been tried since the name; it is tried in step 8.

## Stage 1, step 0: what the measuring has given so far (19 November 2026)

Tried on the real app, on the development data folder. Not finished.

| Tried | Result |
|---|---|
| A second conversation beside an Agent's standing one | Seen: a new tab opens an empty conversation, names itself after the first message, and shows a dot while it works |
| The files panel and the terminal panel | Seen: both open on the right, the files on the conversation's folder |
| A conversation in a chosen folder | Not proved. Set by a shortcut and not by the app's own way, the folder showed in the window but the Agent wrote its file in the home folder. The app's own way (`startOwnedWorkspaceSession`) is tried in step 4 |
| The made file offered under the reply | Seen: a chip with the file's name appears over the message box |
| The preview | Not seen. The page was held as a preview tab, and no preview pane appeared in today's window. The cause is not found; it is the first job of step 6 |
| The preview's three sizes, and a picture sent into the conversation | Not found in the code of the preview's bar. Counted as new work in step 6 |
| The rest of the plan's list | Not tried yet |

The test left one conversation ("Build index.html for Kigali") in the first Agent's list. Its page was deleted from the home folder. It cost less than one cent.

## The names became Joyfillia and JoyBot (19 November 2026)

The earlier names belong to another company, so the Owner renamed the app Joyfillia and its staff JoyBot, everywhere.

- **In the repository.** Every text file (about 2,000 places in 353 files), the plugin's folder (`apps/desktop/src/plugins/joybot/`), the add-on's folders (`joybot-engine/addon/joybot/`), the working guide (`JOYFILLIA.md`), the marker on edits to the engine app (`JOYBOT:`), the app's id (`com.joyfillia.desktop`), the address the screens call (`/api/plugins/joybot/`), the mark on a send's card and the signature on what an Agent is told. A search of the repository for the earlier names finds nothing.
- **In the data folder.** The add-on's name decides where the store is kept, which add-on an Agent loads, and the signature under each Agent's text. The Owner's two data folders were moved by a script run once, by hand, with the engine stopped and no request waiting: the store copied to `<data folder>\joybot`, the old copies of the add-on removed, nine settings files and four Agents' texts edited. What was there before is in `<data folder>ackupsefore-the-rename-2026-11-19`. The script is not in the repository.
- **Checks.** The engine's folders unchanged. Types and lint pass. Our own screens: 733 tests pass. The add-on: 1,134 pass. The identity and start-up tests pass. The full `test:ui` and the full platform run were not run again; they are run at the end of step 2.
- **On the real app.** The window says Joyfillia. The Agents, the Workspace, the Missions, the three Memories and today's spending are as they were.
- **The Agents.** The Chief of Staff, who is also the logo's character, is Stella, tagged `@joybot`. One character of the eight is Frank. The Owner's own Agent of that character is shown as Frank and keeps the engine's id it was hired under. The add-on is at version 32.
- **The drawings.** The design file, its screens and the nine pictures in `design/screens/` (now `JF-01` to `JF-09`) carry the new names. The repository is `Joyfillia` on GitHub.
- **Not renamed.** The folders on the Owner's computer; he renames them himself.
- **Known and left.** An Agent's earlier replies in old conversations still say the earlier names. A card for a send made before the renaming reads as a plain card in its old conversation.

## Stage 1, step 2: the window in four parts, first part (19 November 2026)

Built: the left side of the window. The rail (Home with the Chief of Staff's character, then one tile for each Workspace, with a "!" when something there needs the Owner and a dot when an Agent is at work), the list of the chosen place (its name, what the Company spent today against its Budget, Home, Approvals and the Brain, then the JoyBot staff under a heading that folds), and the Owner at the foot with the way to Settings. Choosing a Workspace shows its Members; the page that is open does not change.

- **Checks.** Our own screens: 740 tests pass. Types and lint pass. Seen on the real app.
- **Not built yet in step 2.** The one bar over the work, the tool panel's frame, and the folding of the list in a narrow window. The engine app's own top strip and its right-hand panels still show.
- **Different from the drawings, on purpose.** "Approvals" stands where the drawing has "Inbox", until stage 5. No Roadmap, Missions, Loops, Sessions or Rooms in the list, no "+" on the rail, no "Free", no microphone: each appears with the step or stage that builds it. The Company's name stands at the head of the list without the arrow beside it, which had nothing to open.

## Stage 1, step 2: the window in four parts, the rest (19 November 2026)

Built: the one bar over the work, and the narrow window.

- **The bar.** Fixed to the top of the window beside the left side. It names what is open (Home with today's date, Approvals, the Brain, Settings, a Mission, an Agent's conversation with its face, or "Session") and carries the button to Approvals, which is yellow only while something waits, with the count. The window is moved by dragging the bar. The engine app's own top strip, its tools and its status line are not shown in JoyBot's skin.
- **The narrow window.** Below 1360 px of width the list folds away and the rail stays, with the Owner as a round picture at its foot. A button at the start of the bar lays the list over the work; choosing something, or clicking beside it, takes it away.
- **How.** One stylesheet of JoyBot's own (`ui/shell.css`) hides the engine app's strip and makes room for the bar, hanging on five names in the engine app's markup: `data-titlebar-cluster`, `data-slot='statusbar'`, `data-tree-group`, `data-panel-header`, `data-tree-split`. They are not promised to stay; if one moves, the frame falls back to the engine app's own. One line in `styles.css` loads it. The bar and the list are drawn by the left side's own part, so no file of the engine app was changed for them.
- **Checks.** Our own screens: 755 tests pass. Types and lint pass. Seen on the real app at 1440 x 900, at 1280 x 720 and at the window's own size. The full run of every screen test (14,561 tests) then gave 10 failures: the one known test of the engine's app that needs `sh`; three tests of the engine app's preferences, which pass when run alone and failed while other checks ran beside them; and six of our own that were half-written at that moment and pass now. The platform run gave 39 failures, all in the 24 files of the engine's app that failed before.
- **Different from the drawings.** The bar keeps 150 px free at its right end, where Windows draws its three window buttons; the drawings show none. The button reads "Approvals", not "Inbox", until stage 5. No Search field yet (step 7) and no tools in the bar (step 6). Home's own page still shows its date and its spending under the bar a second time; Home is drawn again in step 3.
- **Not done in step 2.** The tool panel has no frame of its own yet: the engine app's files and terminal panels are closed, and get JoyBot's look in step 6. The tabs of conversations are not shown any more; Sessions take their place in the list in step 5. Until then a conversation that is nobody's standing one can be reached only from where it was started.

## Stage 1, step 3: Home (19 November 2026)

Built: Home, in the place of the page that was called Mission Control.

- The greeting, with the Owner's name once it is known. What needs the Owner. The Workspaces, each with its tile, how many Agents it has, the Agent the Owner should hear about first, and what it spent today. The Missions. The box to the Chief of Staff, with three starts under it: two put their first words in the box, the third hires an Agent.
- The date and the Company's spending are no longer on the page: the bar has the date and the list has the spending.
- **A Workspace's amount.** Spending is recorded by Agent, so a Workspace's amount is its Members'. It is shown only when every Member belongs to that Workspace alone; otherwise no amount is shown, because an Agent in two Workspaces would be counted twice.
- **Different from the drawing.** No "Free", "See Pro" or count of Workspaces (stage 7), no Library tile, no "Answer my inbox" start (it needs the connected mail of stage 5), no "On your plan" and no choice of Workspace in the box. A row shows "2 Agents" where the drawing says "3 Sessions", until Sessions exist (step 5). The Missions card keeps its "New Mission" button, which the drawing does not show.
- **Not done.** The page still has the address and the file names of Mission Control inside the code; nobody sees them. They were not renamed in step 5 either: the routes were not touched there. It is a tidy-up of names only, left for the start of the next piece of work.

## Stage 1, step 4: a Workspace is a folder (19 November 2026)

Built: New Workspace, and the folder a Workspace keeps.

- **In the store.** A Workspace has a folder and the colour of its tile (two new fields; the store brings an older file up to date by itself, and a test proves it keeps its Workspaces). One folder belongs to one Workspace.
- **In the Owner's web API.** A Workspace is made with its folder and colour, or given a folder later. Before anything is made the engine looks at the folder: it must exist, be a whole path, not be the data folder or inside it, and not be a whole drive. Two helpers: one counts the files in a folder and changes nothing; one makes an empty folder named after the Workspace, in a folder named Joyfillia in the Owner's own folder.
- **On the screens.** New Workspace as drawn: the folder with "Choose a folder" (the computer's own window) and "Start with an empty folder", how many files are in it already, the name, the tile and its seven colours. It opens from the "+" on the rail and from "New" on Home. A Workspace made before folders asks for its folder when its tile is chosen, and says so in its list until it has one. A new Workspace is on the rail at once.
- **Checks.** The add-on: 1,159 tests pass. Our own screens: 787 pass. Types and lint pass; the engine's folders unchanged. On the real app: the dialog opens; the real engine counted a test folder's two files and refused the data folder and a folder that does not exist, in the drawn words.
- **Not checked on the real app.** Making a Workspace to the end: a Workspace cannot be deleted yet, and the Owner's Company should not get a test Workspace it cannot lose. The computer's own folder window cannot be driven by the checks. Both are covered by tests, and by the Owner's own first run (step 8).
- **Different from the drawing.** The line "Agents change files in this folder only" is not shown yet: it becomes true with the guard of step 5 and is shown from then. No "On your plan" and no count of Workspaces "on Free".
- **Found.** After an engine restart the running app did not find the engine again by itself ("Starting your Agents…" for several minutes); closing and starting the app put it right. It is the engine app's own behaviour and is noted for the Owner's first run.

## Stage 1, step 5, first part: Sessions (19 November 2026)

Built: Sessions in a Workspace's list, starting one, opening one, and the new Session's page.

- **What a Session is, in the code.** A conversation the engine keeps, started in the Workspace's folder with one Agent. Nothing more is stored for it: a Workspace's Sessions are the conversations whose folder is the Workspace's folder or inside it (`sessions.ts`), less each Agent's standing conversation, the closed and hidden ones, and those the engine makes for itself.
- **In the list.** The Sessions of the chosen Workspace, newest work first, each with its Agent's face and what it is doing: Working, Needs you, Ready (finished and not looked at yet), or nothing. The "+" starts one: with the Workspace's one Member at once, with a choice when there are several, with any Agent when nobody was added yet. An Agent that starts a Session in a Workspace becomes its Member; the Chief of Staff does not, as it belongs to the whole Company.
- **The new Session's page**, as drawn: the Agent's character, "What should we make?", and four ways to start, each of which puts its first words in the message box. The bar says "New Session" and that the Agent is ready in the Workspace's folder; the list shows it as "New".
- **The bar** names a Session by its own name, with its Agent's face.
- **Two doors added to the engine app's plugin kit** (`sdk/index.ts`, marked): the list of conversations the app already holds, to read; and the app's own "new conversation in this folder", to start a Session with one Agent. One marked edit in the engine app's opening screen (`components/chat/intro.tsx`) shows the new Session's page.
- **Measured on the real app.** A Session started for an Agent in a chosen folder wrote its file inside that folder (the first try, in step 0, had not used the app's own way and wrote to the home folder). The Session appeared in its Workspace's list, opened from it, and was named in the bar. Seen at 1440 x 900.
- **Checks.** Our own screens, the opening screen's and the plugin kit's tests: 1,008 pass. Types and lint pass.
- **How it was tried.** A Workspace named "Zz check" was made on a test folder and removed again by one direct change to the store, since a Workspace cannot be deleted from the app yet. The Bakery was not touched. Two test conversations are left in Frank's own list of conversations.
- **Different from the drawing.** The new Session's page does not say the Agent "asks before it changes anything": that is promised only once "Asks first" is built. No Rooms, Roadmap or Missions in a Workspace's list.
- **Not built yet in step 5.** Rename, reorder and close a Session. The conversation without bubbles. The message box with its queue, "Asks first" and "Thinks hard". The hold on the Workspace's folder.

## Stage 1, step 5, second part: the conversation without bubbles (19 November 2026)

Built: every line of a conversation starts with a face and a name.

- What the Owner said is no longer an ink bubble on the right. It is a line like the others, under the Owner's initial and name ("You" until the name is known).
- An Agent's reply is headed by its face and name in a Session too, not only in its standing conversation.
- **How.** One marked edit in the engine app's message of the person (`components/assistant-ui/thread/user-message.tsx`) draws the heading; the rest is JoyBot's stylesheet. The heading is hidden under any other skin.
- **Checks.** Our own screens and the conversation's own tests: 1,357, of which one of the engine app's (text direction) failed once in the full set and passes alone, with and without this change. Seen on the real app: both headings start at the same place.
- **Different from the drawing.** No time beside the name (the engine's app shows it when the pointer is over a line). The Agent's name is in ink, not in its colour. "Made 4 files · Ran 2 commands, Show" and the dark line of what the Agent is doing now are the engine app's own lines ("Thought", "Ran 3 commands") in their own look.

## Stage 1, step 5, third part: the message box (19 November 2026)

Built: the Agent's name in the empty box, and "Asks first".

- **The words in the empty box** name the Agent the message goes to: "Tell Frank what you need…", or "Message Frank. It waits its turn…" while that Agent is at work.
- **"Asks first"**, a chip under the box, says how much the Agent of this conversation asks before it runs a command, and changes it: "Asks first" (before every command that could change or remove something) or "Asks when unsure" (only before one that looks risky). It is the engine's own setting, read and written through the engine. The menu says that it is the Agent's setting in all its conversations, which is how the engine keeps it.
- **Taken out of the box under JoyBot's skin:** the choice of model (an Agent's model is set in Settings until stage 2) and the three voice buttons (stage 8).
- **Checks.** 1,024 tests pass. Seen on the real app.
- **Different from the drawing.** Two levels, not three: the engine has no "read only", and "never ask" is not offered, because a send must always be asked for. The chip for how hard the Agent thinks is the engine app's own and reads "Med", not "Thinks hard": its words are tied to many of the engine app's own tests. It sits in the box, not under it. With an empty box there is no round button on the right; the send button appears with the first letter.

## Stage 1, step 5, fourth part: the queue (19 November 2026)

Found on the real app: a second message sent while an Agent was writing cut its answer short and took its place. That is the engine's own setting as it comes ("interrupt"). The design says what is typed during work waits its turn.

- **New conversations** are made to wait: the add-on writes that into each Agent's settings (`display.busy_input_mode: queue`), and keeps "add to the work under way" if someone chose it. Add-on version 34.
- **Conversations made earlier** keep the setting they were made with: the engine freezes a conversation's settings when it is created. So each conversation that comes on screen is asked once, and one still on "interrupt" is put on "queue" through the engine's own setting for one conversation.
- **Measured on the real app.** In a new conversation a story was asked for and a second message sent four seconds later: the story was written to its end, the box showed "1 Queued", and the second message was answered after it. Frank's older conversation, opened after this change, reads "queue".
- **Checks.** The add-on: 1,161 tests pass. Our own screens and the plugin kit's tests: 1,029 pass. Types and lint pass.
- **Not built.** The queue is the engine app's own: it shows how many messages wait, and they can be opened from there. Reordering, holding and "send now" as the drawing shows them were not tried and are not restyled.

## Stage 1, step 5, fifth part: rename and close a Session (19 November 2026)

Built: a small menu on each Session's row, shown when the pointer is on the row and to the keyboard, with Rename and Close.

- **Rename** turns the row into a field; Enter or the tick saves, Escape gives up. It is the engine app's own rename, so every list shows the new name at once.
- **Close** takes the Session off the list at once. It is the engine app's own archiving: the conversation is kept. If it does not close, the row comes back and says so.
- Two more marked doors in the plugin kit (`sdk/index.ts`): rename a conversation, archive a conversation.
- **Checks.** 1,034 tests pass. On the real app: a Session was renamed and another closed, in a temporary Workspace that was removed again; the three test conversations of this stage are now closed.
- **Not built.** Reordering Sessions by hand: they are listed with the newest work first. A list of closed Sessions to read again: closed Sessions are kept by the engine but not shown yet.

## Stage 1, step 5, sixth part: the hold on a Workspace's folder (19 November 2026)

Built: work done in a Workspace changes files in its folder only, for the file tools JoyBot knows.

- **The rule** (`joybot-engine/addon/joybot/folder.py`). Before the tool that writes a file, or the one that patches files, runs, the guard asks the engine's own file tools where the work runs and where each named path leads. If the work runs in a Workspace's folder and a named file is outside that folder, the call is refused, and the Agent is told which Workspace it is in, which file was outside, and to tell the Owner and not try another way.
- **What is not held.** Reading. A command the Agent runs in the terminal, and any program it starts. Work that runs outside every Workspace's folder, such as an Agent's standing conversation. New Workspace says so in plain words: "A change outside it by an Agent's file tools is refused. A command an Agent runs is not held to the folder."
- **If it cannot be checked** (the engine's two functions it leans on have moved, or the store will not open), nothing is held and the problem is noted for the Owner.
- **Measured on the real app.** In a Session of a temporary Workspace, an Agent was told to write one file in its folder and one outside it, with the file tool. The first was written. The second was refused in JoyBot's words and was not created.
- **Checks.** The add-on: 1,182 tests pass (version 35). Our own screens: 1,035 pass.
- **Different from the drawing.** The drawing says an Agent "asks you before" it touches anything outside the folder. It is refused, not asked: an Approval card for a file is not built, and a refusal is the safer of the two.

## Stage 1, step 6: the tool panel (19 November 2026)

Found first: the preview had seemed not to show in step 0 only because the right side of the engine app's window, where it docks, was folded. With that side open, the preview shows the page, and the files and the terminal sit beside it.

Built: the tools in the bar, and the rules for when the panel shows.

- **In the bar**, while a conversation is the page: Preview (only when there is a page to show), Files and Terminal, and a button to close them. Terminal also brings the terminal to the front.
- **When it shows.** The panel opens by itself when the conversation on screen first has a page to preview. A Session that was just started begins with the conversation alone. On Joyfillia's own pages the tools are not offered.
- **The size of the preview**: Desktop, Tablet (820 px) or Phone (390 px), chosen in the bar while the preview is open. The page keeps to the middle of the panel at that width.
- **How.** One marked door in the plugin kit (`host.toolPanel`: whether the side is showing, show or fold it, how many pages there are to preview). The panel itself is the engine app's own preview, file tree and terminal, on Joyfillia's paper.
- **Checks.** 1,045 tests pass; types and lint pass. Seen on the real app with a test page: the panel opened by itself, the three tools were pressed in the bar, and Phone made the page 390 px wide.
- **Different from the drawing.** The panel is not one glass sheet with its own heading ("Preview. What Frank is building, live"); it is the engine app's three parts side by side: the page, the file tree, and the terminal under the tree. The three tools open and close them together, not one at a time. No "Share", no "Comment", no line of what the Agent is doing at the panel's foot.
- **Not built.** A picture of the page sent into the conversation. The panel filling the whole window. The files panel as drawn, with the mark on a changed file tried on the real app (the engine app shows changed files in a part of its own, "review", which is not opened here). An Agent's commands seen live in the terminal were not tried: the terminal shown is the Owner's own.

## Stage 1, step 7: quick actions, the banner and the sound (20 November 2026)

Built: quick actions, and the switch for the sound.

- **Quick actions**, as drawn: one field over two lists. "Do": New Session (with a Member of the Workspace the list shows, in its folder), New Workspace, Open the terminal (while a conversation is the page), Hire an Agent. "Go to": every Session with its Agent and what it is doing, every Agent's own conversation, Home, Approvals, the Brain, Settings. The first row is chosen; typing narrows the lists; the arrow keys move, Enter opens, Escape or a click beside the box closes. It opens with Ctrl K from anywhere and from a Search button in the bar. Ctrl K is taken before the engine app's own box for the same keys.
- **The banner and the sound** are the engine app's own: a banner from Windows when a turn ends, when an Agent asks for Approval or for an answer, and a short sound when a turn ends. Both are on as the app comes, and both were read as on on this computer. Settings has a card, "When an Agent finishes", with a switch for the sound.
- **Checks.** 1,062 tests pass; types and lint pass. On the real app Ctrl K, pressed as a real key, opened Joyfillia's box and not the engine app's.
- **Not checked.** That a banner appears and a sound is heard when an Agent finishes while the window is behind another: the checks cannot see the computer's banners or hear. It is for the Owner's own first run.
- **Different from the drawing.** No file in "Go to" (finding a file is not built). No "Ctrl N" beside New Session. Commands typed with `/` in the message box are the engine app's own and were not looked at.

## Stage 1: the full checks at the end of step 7 (20 November 2026)

Run with the app closed, one after another.

| Check | Result |
|---|---|
| The engine's folders against release `v0.23.1` | Unchanged |
| Types and lint | Pass |
| Every screen test (`test:ui`) | 14,676 tests: 14,673 pass, 2 are skipped by the engine's app, 1 fails. The one is the known test of the engine's app that starts `sh`, which this computer does not have |
| The add-on's tests | 1,182 pass |
| The platform tests (`test:desktop:platforms`) | 4,207 tests: 40 fail, in 25 files of the engine's app. 37 are the known ones (Linux and Mac, packaging and signing, SSH, the computer's own Python). 3 more, in two files, failed in the full run and pass when the two files are run alone |

None of the failures is in Joyfillia's own parts.

## Stage 1: where it stands (20 November 2026)

Steps 1 to 7 of [the plan](../plan/stage-1-plan.md) are built. Step 8, the Owner's own timed first run, is his to do. What this section lists as not built was built on 20 November, but for four things: see the next section.

**What the design's "how it is known to be done" says, line by line:**

| The design asks | Where it stands |
|---|---|
| The Owner, on a new data folder, makes a Workspace from an empty folder, starts a Session, asks for a landing page and sees it in the preview, without help | Each part was tried on the development data folder. The whole path on a new data folder, by the Owner, is step 8 |
| He closes the app in the middle and finds the Session as he left it | Sessions are the engine's own conversations and were found again after every restart of the app during the building. Not tried in the middle of an Agent's work |
| A send from a Session still waits for his Approval, and a Budget still stops spending | The guard was not changed for sends or Budgets, and its tests pass. Not tried again from a Session on the real app |
| In a 1280 x 720 window everything can be reached | The list folds and comes back from the bar. Seen at that size |
| The checks pass for Joyfillia's own parts, and the engine's folders are unchanged | Yes, above |
| Everything can be reached by keyboard, and nothing on the screens runs on sample data | Every new control is a button or a field with a name; a walk through the whole window with the keyboard alone was not made. Nothing runs on sample data |

**Not built, of what the design of stage 1 lists** (each is named where its step is described above): reordering Sessions by hand and a list of closed ones; a third level of "Asks first"; the drawn look of the queue, of the lines under a reply and of the tool panel; a picture of the previewed page sent into the conversation; the panel filling the window; a file in quick actions; the names of Mission Control inside the code.

## Stage 1: what was left open, built on 20 November 2026

The Owner asked for everything stage 1 had left unbuilt. Each choice is in [the ledger](../decisions/ledger.md) under 20 November. Where this section and an earlier one disagree, this one holds.

- **"Asks first", three levels.** Changes freely, Asks first, Reads only. Reads only is kept in the store per Agent (`reads_only:<agent>`); the guard (`guard.py`, `READERS`) refuses every tool that is not known to read. On the real app an Agent set to read only refused to write a file and said why.
- **"Thinks hard".** A chip of our own beside "Asks first" (`chat/AsksFirst.tsx`), through one marked door, `host.thinking`.
- **The folder hold asks.** A change outside the Workspace's folder raises the engine's own approval card, marked "JoyBot: outside the Workspace's folder", and a row on Approvals of the kind "Outside the folder". Commands are read by `folder.py` (`command_paths`). On the real app: a file tool's write outside waited and was declined on Approvals, and no file was made; a command with an arrow to a place outside waited, was approved in the conversation, and ran.
- **Sessions.** The Owner's order (`session_order` with the Workspace, `inOwnersOrder` and `moved` in `sessions.ts`), by menu or by dragging; closed Sessions listed and opened again (two marked doors, `host.archivedSessions` and `host.unarchiveSession`). Working, Needs you and Ready come from the engine app's own knowledge of each conversation (`host.sessionActivity`).
- **The tool panel** (`shell/ToolPanel.tsx`, `shell/FilesPanel.tsx`). One sheet of glass, fixed beside the conversation, one tool at a time. Preview: the engine app's own view of a page, three sizes, "Send a picture", more than one page as tabs. Files: our own list through the add-on (`files.py`, three doors under `/folders/`), which refuses any path that leads out of the folder. Terminal: the Agent's commands of this conversation (`work.ts`), and the Owner's own terminal. The panel fills the place of the work and comes back. The engine app's own side and preview column are hidden in `ui/shell.css`.
- **A page opens by itself.** A page an Agent writes while its conversation is on screen is opened in the preview (`shell/Sidebar.tsx`).
- **The conversation.** Under a reply, what it wrote and ran, with Show (`chat/ReplyWork.tsx`, `chat/thread.ts`); the dark line of what the Agent is doing now; the time beside each name. One more marked line in the engine app's reply (`assistant-message.tsx`).
- **Quick actions find a file.**
- **The first run checks a key** with its provider before keeping it (`keycheck.py`, `/keys/check`).
- **Closing the app** while an Agent works: the engine app's own question, reworded (`electron/quit-guard.ts`, marked).
- The add-on is version 37.

**Marked edits to the engine app's files added today:** doors in `sdk/index.ts` (`state.messages`, `thinking`, `sessionActivity`, `archivedSessions`, `unarchiveSession`, `toolPanel.tabs`, `toolPanel.openFile`, `toolPanel.setTerminal`, and the two parts `PreviewTab` and `TerminalPanel`), `assistant-message.tsx`, `user-message.tsx`, `tool/approval.tsx`, `electron/quit-guard.ts`.

**Carried forward at that point**, and built later the same day (see the section after the trial): the drawn look of the queue, the dial for how full a conversation is, stars and earlier versions in Files, the names of the page inside the code. "Share" and "Comment" on the preview belong to later stages.

## Stage 1: the trial of the first-run path (20 November 2026)

Done by the builder, with made-up names and no real key, before the Owner's own run.

| What was tried | What happened |
|---|---|
| First start on the fresh data folder, app storage of its own | The Welcome screen opened by itself 49 seconds after the start. Step 1 took the names "Amina" and "Kigali Cakes" |
| Step 2 with a made-up key | **Found:** the key was saved and the first run went on. Fixed: the key is now checked first. Tried again: "OpenRouter does not know this key", and no key file was written |
| Step 2 with a real key, and step 3 | Not tried: only the Owner has a key. The made-up key was taken out of the fresh folder again |
| New Workspace from "Start with an empty folder", on the development data folder | The folder was made, the tile appeared on the rail, in 4 seconds |
| A Session with Frank, "Make me a landing page for Kigali Cakes: a big headline, three cakes with prices, and an order button." | The page was written in about a minute. **Found:** the preview did not open, because the Agent did not open the page. Fixed. Tried again with a second page: the preview opened by itself 32 seconds after the request |
| Closing the app while an Agent works | The app asked first. Answered "Quit": the Agent went on, its file was written 40 seconds later with the app closed, and the Session was found as it was left |
| A send from a Session | Waited for Approval; declined; the Agent did not try another way |
| A Budget used up, from a Session | The Agent stopped and said which Budget and where to raise it. The Budget was put back |
| Two Sessions at work at once | Each showed "Working" by itself, and each stopped showing it when it ended |
| A 1280 x 720 window | The list folds, the panel sits beside the conversation, everything is reached |
| Keyboard alone | Every control of the bar, the list, the panel and the chips is reached with Tab and has a name. Seventy presses of Tab were walked through a Session with the Files tool open |
| An engine restart with the app open | The app found the engine again in under ten seconds |

Not measured: one unbroken timing of the whole path with a real key. The parts that were timed add up to well under 15 minutes: about one minute to the Welcome screen, seconds for a Workspace and a Session, about one minute for a page.

Left behind and removed again: two test Workspaces and their folders, their Sessions (closed), a skill an Agent wrote for itself during the test, and four test requests in Frank's own conversation (taken back with the engine's own undo). The Bakery was not touched. The fresh data folder now holds the made-up names and must be made new before the Owner's run.

## Stage 1: the full checks after the work of 20 November 2026

Run with the app closed, one after another.

| Check | Result |
|---|---|
| The engine's folders against release `v0.23.1` | Unchanged |
| Types and lint | Pass |
| Every screen test (`test:ui`) | 14,774 tests: 14,770 pass, 2 are skipped by the engine's app, 2 failed. One is the known test of the engine's app that starts `sh`, which this computer does not have. The other was ours: two buttons of the tool panel carried a tooltip of a kind the engine app's rules forbid. The tooltips were taken out and that test passes |
| The add-on's tests | 1,228 pass |
| The platform tests (`test:desktop:platforms`) | 4,207 tests: 39 fail, in 24 files of the engine's app, the same kinds as before (Linux and Mac, packaging and signing, SSH, the computer's own Python). None is in Joyfillia's own parts, the plugin kit, or the reworded question before closing |

## Stage 1: the last four, and two names (20 November 2026)

The Owner asked for the four things that had been carried forward, and for one word to change.

- **Home inside the code.** The page's address is `/home`; its files are `screens/Home.tsx`, `home.ts` and `i18n/en/home.ts`. A Mission's way back, which still said the page's old name on screen, says Home.
- **Boss.** The Agent that plans a Mission is the Boss, in the glossary, the documents, the screens, the add-on's wording and the drawing of a team at work. The store's column and the variables keep their spelling.
- **The queue as drawn** (`chat/queue.ts`, one marked edit in the engine app's `queue-panel.tsx`, one in its test `queue-scope.test.tsx`). On the real app: a second message sent while an Agent worked showed as "NEXT" above the box under "1 message waits its turn", and was answered after the first. Not built: putting waiting messages in another order, and holding them; the engine keeps that queue and does not offer either.
- **The dial** (`HowFull` in `chat/AsksFirst.tsx`). Seen on the real app at "1% full".
- **Stars and earlier versions** (`versions.py`, three doors under `/folders/file/`, `shell/FilesPanel.tsx`). On the real app: an Agent wrote a page twice; the first writing was listed as "1 earlier version", was read, and could be brought back; the file was starred and carried its star in the list. The add-on is version 39.
- **Checks.** The add-on's tests for versions, stars, the folder, the guard and the doors pass. Our own screens and the engine app's queue and status tests: 1,026 pass. Types and lint pass.

## Stage 1: the full checks after the last four (20 November 2026)

Run with the app closed, one after another, while other work kept the computer at about 90% load.

| Check | Result |
|---|---|
| The engine's folders against release `v0.23.1` | Unchanged |
| Types and lint | Pass |
| The add-on's tests | 1,247 pass |
| Every screen test (`test:ui`) | 14,784 tests: 14,753 pass, 27 are skipped, 4 failed, and three more files of the engine's app did not load. One failure is the known test that starts `sh`. The rest are tests of the engine's app that ran out of time: run again by themselves, four of the five files pass; the fifth (`browser-hints`) passes when given 90 seconds where it is allowed 15, and took 24 |
| The platform tests (`test:desktop:platforms`) | 4,207 tests: 39 fail in 24 files of the engine's app, the same count as the run before |

None of the failures is in Joyfillia's own parts. A full run on a quiet computer was not made.

## Stage 1: what was looked at last (20 November 2026, in the night)

- "Bring this version back" on the real app: a file was changed and saved, its earlier version was read and brought back, the file on the disk held the earlier words again, and the list then showed two earlier versions.
- The heading of a file in a narrow panel wraps: the star and "earlier versions" keep their place.
- The test Workspace, its Sessions and its kept versions were removed again.

## Stage 2, steps 2 and 3: AI accounts (20 November 2026)

**Built.**

- The page "AI accounts" (`screens/AiAccounts.tsx`, at `/ai-accounts`), reached from Settings and from quick actions. Its name and its line are in the bar, as drawn.
- "On your plan": one row for the ChatGPT plan and one for the Claude plan. Each says what is true on this computer: not on this computer, not signed in, finish in your browser, working, switched off, or cannot tell. A switch for each, for the whole Company.
- "Sign in to ChatGPT" starts the program's own sign-in, which opens its page in the browser. The row waits and turns by itself. "Cancel" stops it. "Take Joyfillia out again" signs out and removes the folder.
- "On a key": the providers the Company has a key for, and how many Agents think on each. "Add a key" still opens the engine's own page; step 6 replaces it.
- "A new Agent starts": on the plan or on a key. The plan can be chosen only while it works.
- In the add-on (version 40): `plan.py`, and the doors `/plans`, `/plans/codex/sign-in`, `/plans/codex/sign-in/cancel`, `/plans/codex/take-out`, `/plans/{program}/off`, `/plans/new-agents`, `/agents/{id}/thinks`.
- **Joyfillia's own folder for the program** is `<data folder>/joybot/plans/codex`. The add-on points every engine process at it when it loads (`CODEX_HOME`), so the engine cannot open the Owner's own setup of the program. Its settings are written by the engine's own writer with nothing of the Owner's connected apps: the lock, and the engine's own tools.
- A program that is switched off: the guard refuses every hand-off to it, in plain words, before anything else is asked. Switching the ChatGPT plan off puts every Agent that thought on it back on the model it had on a key.

**Tried on the real app.** The page with this computer's true state. The Claude plan switched off and on. The sign-in started (the row said "Finish in your browser"), then cancelled; the program's sign-in was gone from the list of running programs. Before and after, the Owner's own settings file and sign-in file of the program were the same.

**Not tried.** A sign-in carried through, and with it everything of step 1: that needs the Owner. "Take Joyfillia out again" on the real app, for the same reason. A program that is not installed, on the real app (it is in the tests).

## Stage 2, step 7: a hand-off to Claude Code (20 November 2026)

**Built** (add-on version 41).

- **The hand-off must shut the program in.** A hand-off counts as "file tools only" (no Approval) only when its command carries `--restricted` and `--strict-mcp-config` besides the list of file tools. The program's restricted mode takes away every tool that runs a command or fetches a page, ignores the settings files of the user and of the folder, and keeps its file tools inside the folder it is started in; the other flag leaves out every connected app of the Owner's own setup. Before this, a hand-off read the settings file in the Workspace's folder, which the Agent itself could have written. Any other hand-off waits for the Owner as before.
- **Agents are told the form.** While Claude Code is on the computer and not switched off, every Agent's briefing ends with how to hand over one Task (`handoff.briefing`). Nothing told an Agent this before.
- **The Terminal tool names it**: "Hand-off to Claude Code, on your plan" over the command.
- AI accounts counts the hand-offs of today (built with the page).

**Tried by itself first.** The command, in a scratch folder, asked to write a file inside, write one outside and fetch a page: the file inside was written, the one outside was refused by the program ("restricted mode"), the page could not be fetched. 27 seconds.

**Tried on the real app**, in a test Workspace with one Agent on a key:

- Asked to hand over one Task, the Agent used the form by itself. No Approval was asked. The file was written in the Workspace's folder, the Agent read it back, the Terminal tool showed the command under its name, and AI accounts counted 1.
- Asked to start three at once in the background, two ran and wrote their files. The third was refused, in the guard's words: "Two hand-offs are already running. Do this part yourself, or try again when one has finished."

The test Workspace, its Session, its files and the three counted hand-offs were removed again.

**Known.** A hand-off started in the background counts as running for two hours, because nothing tells JoyBot when such a program ends. So after two background hand-offs no other starts for two hours. That was built so in the stage before; it is noted here because the trial met it.

## Stage 2, step 6: keys and the model picker (20 November 2026)

**Built** (add-on version 43).

- **"On a key"** on the AI accounts page: each provider the Company has a key for, whether its key still answers ("Working", "The key does not answer. Check it.", or "Could not be asked right now"), how many Agents think on it, and what it cost today. "Check" asks the provider again. A kept key is asked about at most every quarter of an hour; only a fingerprint of it is remembered, never the key.
- **"Add a key"** and **"Replace"**: a dialog for OpenRouter, Anthropic, OpenAI and Gemini. The provider is asked first, at its own fixed address; only a key it knows is handed to the engine's key store. The field hides what is typed. Any other provider is still added in the engine's own settings, one press away.
- **"Remove"**, after a question that says how many Agents think on that key.
- **"How each Agent thinks"**: every Agent with "On your plan / On a key" and, on a key, its model. This is the "Agent's own page" of the design: Joyfillia has no page for one Agent yet, so the choice for all of them is in one list.
- **The model picker**: search, the models the Company's keys offer (the engine's own list), pinned ones first, and each model's list price for a million tokens in and out. No price is shown where none is known.
- Doors: `/keys`, `/keys/check` (now for the four providers), `/models/prices`.

**Tried on the real app.** The Owner's real key showed "Working", four Agents and today's amount. A key that Anthropic cannot know was refused in plain words and was not kept. The picker listed 75 models with their prices; a search narrowed them. One Agent was moved to another model: its next reply was counted in the books under the new model. It was moved back and the test message taken out of its conversation again.

**Not tried on the real app.** "Remove", because the only key is the Owner's real one (it uses the engine's own door, as the email key of stage 1 does). A second provider's real key. Pins across a restart of the app.

## Stage 2, step 4, the part that needs no sign-in (20 November 2026)

**Built** (add-on version 44).

- **A third chip under the message box**: "On your plan" or "On a key", beside "Asks first" and "Thinks hard". Its list says what each means; on a key it names the model. While the plan is not signed in, choosing it takes the Owner to the AI accounts page and changes nothing.
- **A new hire starts the way the Company's new Agents start.** The engine gives a new Agent the first Agent's model; after the hire it is put on the plan or on a key as the AI accounts page says. An Agent that arrives on the plan from the first Agent, and is to be on a key, gets the first Agent's kept model on a key.
- What is known of the two programs is kept for five minutes, because every asking starts each of them and the chip reads it under every message box. The AI accounts page asks them again when it opens and after everything the Owner does there.

**Tried on the real app.** The chip under an Agent's message box: "On a key", its model in the list, and the plan leading to the AI accounts page while it is not signed in.

**Not built yet, waiting for step 1:** "on your plan" beside the time of a reply, and runs in the place of dollars on Home and in Settings. Both need to know how a turn on the plan is counted, which only a turn on the plan can show.

## Stage 2, step 5, the limit of runs (20 November 2026)

**Read in the engine first.** On the plan's program the engine does not report its model calls to add-ons, so the books would have counted nothing. It does call the guard before every turn, on the plan too (`pre_llm_call`, before the turn is handed to the program). So a run is counted there.

**Built** (add-on version 45).

- Each turn of an Agent that thinks on the plan is counted as one run, with no amount: it shows as "runs today" on the AI accounts page and in Settings.
- A limit of runs a day for the whole Company, in Settings under the Budgets. 100 until the Owner changes it; empty for no limit. When it is used up, the next turn does not start and the Agent says so in the words a Budget uses.
- An Agent on the plan is not stopped by a dollar Budget that others used up: its turns cost nothing.

**Tried on the real app.** The field in Settings: 100 at first, "2.5" refused in the engine's own sentence, 40 saved, put back to 100.

**Proved by tests only, until the Owner has signed in:** that a turn on the plan is counted, and that the third run is refused when the limit is 2. Step 1 tries both on the real app.

**"Take Joyfillia out again", tried on the real app** through its door (the button shows only once signed in): Joyfillia's own folder for the program was gone afterwards, and the Owner's own settings file and sign-in file of the program were byte for byte the same, his own setup still signed in.

## Stage 2, step 1: the first turns on the Owner's plan (20 November 2026)

What was measured, and the four things that had to be put right, are in [the ground](stage-2-ground.md). In the code (add-on version 50):

- `plan.py`: an Agent on the plan is written as provider `openai` with the plan's runtime; `default_model` asks the program which models the plan offers; `write_settings` writes Joyfillia's own settings whole each time (asks nobody, the lock, the account's connected apps off, the Windows lock); `shut_in` reads them back.
- `guard.py`: no turn starts on the plan unless `shut_in` says yes.
- The screens read the program's own steps (`exec_command`, `apply_patch`): `work.ts`, `chat/thread.ts`.

**Tried on the real app:** a page asked for in a new Session of an Agent on the plan was written in the Workspace's folder in 34 seconds, the preview opened by itself, the reply said "Wrote 1 file · Ran 2 commands", the run was counted, a send did not go out, and the Agent had none of the account's connected apps.

## Stage 2, the rest of steps 4 and 5 (20 November 2026)

**Built** (add-on version 52).

- **"Asks first" on a plan has two levels**: "Works in its folder" and "Reads only". The first chip under the message box offers these two for an Agent on the plan, and says that nothing is sent and nobody is asked before a change inside the folder. "Reads only" gives that one Agent the program's stricter lock (see [the ground](stage-2-ground.md)); an Agent set to read only keeps it when it is put on the plan.
- **"on your plan" beside the time of a reply.** A message does not say how it was thought, so the books are asked for the runs of the conversation (`/plans/runs`), and a reply is marked when a run started between the Owner's message and the reply.
- The bar names a Session without a title by its first words.
- The chips under the message box no longer break in two lines beside a tool.

**Tried on the real app**, with one Agent on the plan in a test Workspace:

- The first chip said "Works in its folder" and offered the two levels. Set to "Reads only", in the next Session the Agent read a file and its write was refused; no file was written. Put back afterwards.
- The reply's heading read "Frank 03:59 PM · on your plan".
- With the limit of runs set to what was already used, the next turn did not start: "I have stopped. Today's limit of 8 runs on your plan is used up. You can raise it in Settings, under Budgets, or I carry on tomorrow." With the limit back at 100 the next turn ran.

The test Workspace, its Sessions and files, and the nine runs the trial counted were removed again, and the Agent was put back on its key. The Owner's own settings file of the program was the same as before his sign-in.

**Not tried on the real app:** two Agents, one on the plan and one on a key, at work in the same Workspace at the same time (each was tried alone); runs in the place of dollars on Home (Home shows no line for the plan yet; Settings and AI accounts do).

## Two things the Owner found on his day on the plan (20 November 2026)

**A Workspace's folder could not be seen or opened.** He gave his Workspace a folder, and its list then showed the Brain, the Sessions and the staff, and nothing of the folder. The list now has a row for it: the folder's name, its whole path under it, a press that shows the folder in the computer's own file window, and a pencil to choose another. If the folder is gone it says so.

**Two Agents wore the same character.** Neither had been given one, and the character an Agent gets by itself was worked out from its id alone, so two could land on the same. Now every Agent is given its character among all of them (`assignFaces` in `agents.ts`): what the Owner chose is kept, an Agent named like a character wears that one, and no two wear the same while there are characters left (eight). The picker no longer offers a character another Agent wears, and names who wears it.

**Tried on the real app.** The folder row in his own Workspace, with the folder shown in the file window, and a folder that does not exist answered as gone. His four Agents with four different characters; the picker for one of them with the three worn characters switched off.

**Choosing a Workspace in a narrow window showed nothing.** Below 1,360 wide the list beside the rail is folded away. Pressing a Workspace on Home or on the rail chose it, and the list stayed folded, so nothing came on screen. Choosing a Workspace now brings its list out (`showPlace` in `shell/place.ts`). Tried on the real app at 1,290 wide: no list before the press, the list with the folder row after it.

## A hole in the shutting-in on the plan, found on the Owner's day (20 November 2026)

**What he saw.** He asked the Chief of Staff, on his plan, to look through a folder. It reached for a tool to run script that neither Joyfillia nor the engine gave it, the tool timed out twice, and it answered that it could not list the folder.

**What was wrong.** Switching the account's connected apps off (`apps = false`) was not enough. Measured by asking the program what it is offered, in Joyfillia's own folder: 14 plugins of his account (a drive, notes, two hosting services and others, each with tools of its own) and 134 skills: 89 that came with the plugins, 41 read from his own skills folder outside Joyfillia's, and 4 of the program's. The program fetches the plugins by itself after the sign-in and reads the skills from the user's folder whatever folder it is started in.

**What is written now** (`plan.py`, `_SWITCHED_OFF` and `_NO_SKILLS`): the program's switches for plugins, for plugins fetched from the account, for suggesting tools, for driving a browser and for driving the whole computer are off, and no skill is listed to the Agent. `shut_in` reads all of them before every turn on the plan; one missing and the turn does not start. Measured again: no plugin, no skill, and the tools are the program's own and the engine's.

**Not closed.** An Agent on the plan can still read any file on the computer, his skills folders too, if it goes looking: the lock stops writing outside the folder, not reading. Settings written before this are refused until the Agent is put on the plan again from AI accounts, which writes them anew.

**Also seen, not a fault of the code.** The chat he asked in was the Agent's general chat, which works in his user folder, not a Session in his Workspace's folder; and his new Workspace had no Agent in it. See the Open list of the ledger.

## The baseline before the orchestrator and workers (20 November 2026)

Every check, run once at `8400f5a769` from a fresh copy of the folder, before building under the new rules began. Work is compared with this: nothing that passes here may fail later.

| Check | Result |
|---|---|
| Install from the lock file | Passes, 4 minutes |
| The engine's folders against release `v0.23.1` | Unchanged |
| Types | Pass, 2.5 minutes |
| Lint | Passes: no errors, 380 warnings |
| Our own screens' tests | 1,028 pass in 63 files, 2 minutes |
| The add-on's tests | 1,377 pass, 4 minutes |
| Every screen test (`test:ui`) | 14,829 tests: 14,819 pass, 2 are skipped, 8 fail in 6 files of the engine's app. It took 68 minutes, with other work on the computer |
| The platform tests (`test:desktop:platforms`) | 4,207 tests: 3,957 pass, 211 are skipped, 39 fail in 24 files of the engine's app, the same count as the two runs before |
| Build | Passes, 1.5 minutes |
| Start the app | It starts and draws Home |

- **The 8 failures of `test:ui`.** One is the known test that starts `sh` (`hermes-bots/cron-prompt`). The other seven are in five files of the engine's app: `use-keybinds-browser`, `terminal-ownership`, `browser-hints`, `sync-defaults` and `gateway-background-reconnect`. Run again by themselves, with the computer at about 64% load, the same seven failed: four ran out of their 15 seconds and three gave a wrong answer. Whether they pass on a quiet computer, or on the engine's own release, is not known. None is in Joyfillia's own folders.
- **Starting the app from a copy of the folder replaced the engine.** The engine that had been running was gone and the app started a new one from the copy's folder. No Approval was waiting and none was lost. It is written up in [the known issues of the process](../process/known-issues.md).

## Stage 3, Teams, so far (21 November 2026)

- **The history of a folder** (brief 004). The add-on's own module runs git with a list of arguments and never a shell, only inside a Workspace's folder. It sets git's code-running settings off for each call and refuses a folder whose own settings name a program. It can start a history, list what changed, save with a line, undo all (kept in a hidden save so it can be brought back), and list the saves. Tests only for the module itself (1,427 add-on tests); **seen** through the screen below.
- **Save and share, on screen** (brief 008). In the Files tool, "See what changed" opens the view of JF-11. **Seen** on 21 November 2026 in a Workspace made for the check: a folder with no history, Start keeping its history, changes listed with their kind, Save off until a line is typed, Undo all asking first and then Bring them back, and a file an Agent made listed and saved. Not yet: the Agent's sentence per change, who changed it, the proposed line, Get the latest, Share them, Ask for a review. The feet sit inside the card, not below it as drawn.
- **The Roadmap** (brief 005). Each Workspace has a board of five columns stored in the add-on (`roadmap_cards`, store migration 12), with an Agent tool `roadmap` that adds cards and moves only the cards its Agent is on (the Chief of Staff any card). **Seen**: the page in the app's one bar, Testing with Try it and Send back, "N need you", and Hand to a Session, which saves the card, starts a Session with the card's title and words, and marks it In progress with that Agent. Tidy is tested, not yet seen.
- Checks at the time: our screens' tests 1,079 pass in 70 files; the add-on's tests 1,478 pass; lint no errors, 380 warnings; the engine's folders unchanged.
- **The guard on a folder's hidden history** (brief 007, review 009). An Agent's command that would change a folder's history settings, hooks or other code-running parts asks first. Only a short list of git settings goes through without asking. **Tested**; the card is seen through 011 and 014 below.
- **Copies, and merging back** (brief 010, review 013). The add-on makes a copy of a folder on its own branch, lists the copies, merges one back and throws one away. It refuses a copy reached through a link (a junction), and it undoes a merge stopped by a locked file. **Tested only.** On screen this comes with phase 4.
- **The history check after a tool call** (brief 011, review 012). Before and after every tool call of an Agent, the add-on fingerprints the folder's hooks and settings. When something that runs code appeared, it is put out of action and shown on Approvals. Nested histories are looked at up to 8 levels deep. **Seen** on 21 November 2026: a hook planted in a check folder gave a card, and Decline removed it.
- **The right words on that card** (brief 014). "Something appeared in this folder's hidden history", tagged "Hidden history", with no Agent said to want it. The Agent is no longer shown waiting for an Approval. **Seen** on 21 November 2026.
- Checks after 014 (21 November 2026): our screens' tests 1,088 pass in 71 files; the add-on's tests 1,911 pass, 2 skipped; lint no errors, 380 warnings; the engine's folders unchanged.
- **Get the latest, and Share them** (brief 015, review 017). When a folder's branch follows an online copy, Save and share shows "Get the latest" and, under the card, how many saves are only on this computer, with "Share them". Only addresses over https, ssh or git are used, and no sign-in window can open. Share sends only the current branch, to the branch of the same name. A clash on Get the latest changes nothing. A slow online copy ends with the add-on's own sentence, never raw text. **Seen** on 21 November 2026 with an online copy on this computer: Share, Get the latest, and a push made to hang. Ask for a review is not built.
- Checks after 015 (21 November 2026): our screens' tests 1,105 pass in 72 files; the add-on's tests 2,080 pass, 2 skipped; lint no errors, 380 warnings; the engine's folders unchanged.

- **A Session becomes a Boss, and a team works** (briefs 016 and 016c, review 018). From a Session, the Chief of Staff can split the work among workers. A dialog lists each worker with how it pays and how much it thinks, and names anyone left out and why. Each worker works in its own copy of the folder; the team's pane shows each copy, its Task and its state, and "Merge what is done" brings finished copies back. Before every tool call of a worker the wall looks at the other copies and the folder: a look that runs out or fails holds the call and says so on a card. A git child no longer inherits the worker's input, which was why every tool call timed out. **Seen** on 21 November 2026: three workers on a key each wrote a file in its own copy, and the merge brought all three into the folder. The send-backs' fixes are tested, not seen.
- Checks after 016c (21 November 2026): our screens' tests 1,167 pass in 80 files; the add-on's tests 2,254 pass, 2 skipped, and 1 timing test failed under load and passed alone; lint no errors, 380 warnings; the engine's folders unchanged.
- **Board Tasks on the plan** (briefs 020 to 025, review 024). A Mission's Tasks now go on Joyfillia's own board; Missions made before stay on the first board. On the plan, a board Task starts through Joyfillia's starter, which adds a small tool server of Joyfillia's offering only "done" and "stuck", asked through Joyfillia's guard; no writable folder but the Task's own, recorded by Joyfillia when it made it; the network off and the temp folders closed. Every path on the launch line must be plain letters, digits, space and `- _ . : / \`. A Session on the plan is as before. **Seen** on the real board, 21 November 2026, Missions 26 to 28: Tasks for Frank on the plan reported done; writes to the board's database, another Task's folder, just outside the board and `%TEMP%` were refused; a card given another Task's folder was refused before launch. Not yet: a Boss on the plan cannot make a Plan (known issue).
- Checks after 025 (22 November 2026): the add-on's tests 2,432 pass, 7 skipped; the engine's folders unchanged; our screens unchanged since 016c.
- **A Boss on the plan makes a Plan** (brief 026, review 028). Every Agent on the plan gets a small tool server of Joyfillia's own, on the standard library, offering only `mission_plan`. It acts for the Agent whose folder the engine hands it, asks the guard first, and runs the same code as on a key, so only that Mission's Boss gets a Plan accepted. A missing server file counts as not shut in. **Seen** on 22 November 2026: Mission 29, Stella on the plan as Boss, Plan accepted, both Tasks done. Start time under a full suite: at most 0.55 s.
- Checks after 026 (22 November 2026): the add-on's tests 2,466 pass, 7 skipped; the engine's folders unchanged; our screens unchanged.
- **A Budget for one Mission, and problems to the Chief of Staff** (stage 3, phase 6; brief 027, review 029). The dialog "Split this into workers" has the row "Budget for this Mission" ($2.00 unless changed) and the footer "Work on your plan counts as $0.05 a run against this Budget." Spend on a key counts in dollars; a run on the plan, or a call with no price, counts $0.05. When it is used up, the Mission's workers pause and the Mission page asks the Owner to raise it or stop. A Budget that cannot be read holds the workers and says so. A worker is tried once more; after that the Chief of Staff says in Needs you that it stopped. **Seen** on 22 November 2026: Mission 30 with $0.10 paused and asked; the Chief of Staff's line; a garbled Budget on a test data folder. Not yet: "Try again" (not drawn).
- Checks after 027 (22 November 2026): the add-on's tests 2,533 pass, 7 skipped; our screens' tests 1,185 pass in 82 files; lint no errors, 380 warnings; the engine's folders unchanged.

## Stage 3, the rest (23 to 25 November 2026)

How the sections below were written (26 November 2026). Each line rests on [the board](../process/board.md) and on the Verification written for that brief or its wave. A brief is written as built only where the board says it was merged. **Seen** is used only where the board or a Verification says the orchestrator looked at the real app, with its date. Anything else is "Not yet seen on the real app", said once in each section. The briefs were merged in groups called waves, and each wave has the add-on's `VERSION`: that number is how a wave is told apart here. The merge notes in the history count the waves from the fifteenth one as two lower than the board does (the board's wave 17 is the merge note's fifteenth, VERSION 138); the earlier Verification lines use the merge notes' own names.

- **An Agent on a key runs its commands at the lowest trust level, "Low"** (brief 031, VERSION 88). A terminal command of an Agent that thinks on a key starts at Low through Joyfillia's own starter, with its own copy of the folder-history program. A Workspace's folder is marked when it is added, or when its folder is chosen again, so that Low can work there. The tools that run code or drive the computer are off for key Agents. One marker file in the data folder switches all of it off at the next command; the guard section below says what guards that file. A write refused in the data folder carries the words that ask the Owner. **The first real-app round of 24 November** looked at this, with the orchestrator looking at its pictures: 8 of its 10 checks were met, and this one was not met on two points, which were fixed after the round. The board does not say it was looked at again.
- **A worker's report reaches the Boss, and the Boss may act on it** (brief 039, VERSION 82). A worker that is done leaves one report. With "acts on reports by itself" on, the Boss goes on by itself, at most 6 times an hour for a team; the next report waits above the message box. With it off, each report waits for the Owner's press. A switch per worker says whether it reports at all. The Boss's row shows how many reports wait.
- **A Session can work on its own copy of the folder, and a Mission can start from the box on Home** (brief 040, VERSION 82). Under a new Session's message box a chip offers "In the folder" or "On a copy". On a copy the Agent tries something without touching the real folder; "Merge into the folder" or "Throw it away" ends it. The guard holds a Session to its copy even when the Agent moves to another folder. When the box on Home asks for work that suits a team, the Chief of Staff answers with a card the Owner can start as a Mission.
- **The engine's name never shows in a Session** (brief 041, 23 November). One small line that named the engine now reads "Noted something it learned". One place rewrites every line of a Session on its way to the screen, whatever case the name is spelled in, and leaves paths, links and longer words alone. Tests: 23 new. Not looked at on the real app (the board's words).
- **The hidden save holds up on the Owner's computer** (brief 129, VERSION 113). Run there, 14 of its tests had failed and one ran for over 40 minutes. The causes are named in its Report: a test helper that could not delete read-only files, a check that opened every path again and again, and a save that wrote each file as an object of its own. The code now saves in one pack and skips a history with no save. The very large sizes (100,000 and 300,000 files, 22 nested histories) still take minutes and run only when asked for. The 17 slow tests had not been run when this was written (the board's words).
- **A folder link inside a Workspace is not a way out** (brief 173, VERSION 125). A command that changes a place reached through a link (a junction) inside a Workspace's folder that leads outside it used to run without asking, and the file could not be brought back. Every place a command or tool changes is now followed to where it really leads. If that cannot be told, it asks. A recursive delete walks the folder for such links. The hidden save leaves out what lies beyond an outward link and names it. Not run: the reviewer's cases on the Owner's computer with each rule removed (the board's words).
- **Seen on the real app on 14 December 2026** (the orchestrator, the test app on test data, pictures in `docs/process/daily/2026-12-14-*.png`): a Session on a copy (its own branch, the file only in the copy, "Changed, not merged yet", "Merge into the folder"); the split dialog opening by itself from the Boss's reply; two workers on copies with the BOSS mark; both workers' reports reaching the Boss as a worker's words, and the Boss acting on them; the team's panes; "Merge what is done"; the clash card ("Keep the folder's index.html / Show me both"), then the second worker merged; the copies removed. The faults met are in known issues ("Found on the real app, 14 December 2026").
- **Not yet seen on the real app:** a Mission from Home, the Roadmap's Tidy, the Save and share panel since 21 November, "Show me both", the engine's name rewrite, the hidden save's fixes and the folder links. 

## Stage 4, the Brain as notes and the Library (23 to 25 November 2026)

- **The ground, the design and the plan of stage 4** (brief 035, 23 November): the design numbers nine paragraphs, 23 choices ready for the ledger, three things that wait for the Owner, none blocking, and a plan of phases 0 to 11. The board's check: the diff names only its three files and its brief; every row marked (4) is in the design.
- **Four drawings** (brief 042, 23 November): JF-13 the Brain as notes, JF-14 the Brain as a map, JF-15 the Library, JF-16 a guided Session before it starts. All four were looked at by the orchestrator beside the design. Not drawn: an empty map, nothing waiting, an empty search.
- **The Brain is written as linked notes in the Workspace's folder** (brief 043, VERSION 75). A Workspace's Memories are written as a folder of pages, a Front page and the topics under it. If the folder already holds a folder of the Owner's own with that name, the notes go beside it, and a folder that leads outside is refused. Seen on the real app on 24 November and 14 December.
- **The guard around the notes and the skills** (brief 059, 23 November). An Agent's change to the notes folder is refused, with words that point to the Brain's own tool, and is not put on Approvals. A change in a folder's skills raises a card headed "An Agent wants to change the skills of this folder". Reading is free. The Owner's own file doors are not held.
- **A note changed by hand is read back** (brief 094, VERSION 82). When the Owner edits a note's file in the folder, Joyfillia reads the change back as Memory text. It is data, never an instruction, and a line that cannot be read whole changes nothing. On the Brain screen the card "A note was changed in the folder" offers "Keep the change" and "Put it back".
- **The rules of the nightly tidy-up** (brief 044, 23 November). The rules, no screen: it merges only exact copies inside one layer and one Workspace, keeps the Owner's own version first, and otherwise the one whose words were set first, never off its own page; a question never merges with a statement (brief 369); near copies and a Memory seen in two Workspaces are proposed, not changed. Since brief 321 a job with no Agent runs it at 03:00.
- **The tidy-up and a "Merge" answer write the notes** (brief 096, VERSION 77). After a night or an answer of Merge or Move, the notes of each Workspace it touched are written again. A note that fails to write never undoes the change; it goes on the Brain's problem list.
- **Saved prompts** (brief 045, 23 November). A prompt can be saved from the Owner's message, listed, and used from Quick actions or from "Ways to start". At most 50 for a Workspace, a name of 1 to 80 letters, words up to 8,000. Renamed and deleted in one card (brief 371).
- **The Library's shelf and adding** (brief 081, VERSION 75). A Library item can be added to a Workspace. A skill's files are fingerprinted, and only a skill whose fingerprint still matches is trusted for an Agent. Past 50 files or 1 MB in one file, or any error in one Workspace, a skill counts as changed and costs only that Workspace its trust.
- **The first Library** (brief 046, 23 November; brief 130, VERSION 89). 18 items in Joyfillia's own words: 3 skills, 2 starter kits (a shop page, a one-page business plan), 2 design packs, 3 guided Sessions and 8 prompts, with a test that refuses a word that is not allowed, a path that climbs out and any page that fetches from the web. 130 found it already built and added one test that the shelf reads all 18. The board's check for 046: 13 tests passed on the orchestrator's run; the pages were not opened by the orchestrator.
- **The Library's screen** (brief 095, VERSION 77). A Library page with chips, a search, sections, "Start a Session with it", and a question before an item is replaced. It says who uses an added item or why nobody does, and removes it (briefs 370 and 387).
- **Guided Sessions** (brief 113, VERSION 84). A guided item opens as JF-16: the title, the steps, and "Show the exact instruction", with "Copy" and "Change it first". "Start" sends the instruction unchanged.
- **The Brain screen: notes, map and list** (brief 120, VERSION 88). A switch of three. Notes: the pages column and the page, with "Open in the folder". Map: dots sized by their count, the Front page in the middle, lines for links, and a dashed dot for Company memory. List: as before. "Last night's tidy-up" and "A note was changed in the folder" show only when there is something to say, and in Notes and Map only (List and Home: brief 372).
- **What the Owner approves is what was shown** (brief 197, VERSION 138). A note's change is kept only when every line of it was opened: the card shows 4 lines, "and N more lines" is a button, and "Keep the change" stays dead until all are open. The Library records the fingerprint of the files it checked, not what it read from the disk afterwards. A tidy-up proposal that changed since it was shown is refused, and the card says so.
- **Seen on the real app on 14 December 2026** (the orchestrator, the test app on test data): the Brain as Notes, Map and List; a Memory added on the screen written to `brain/` within seconds; the Library with 18 items; a skill, a prompt and a guided Session added to a Workspace; the prompt filling the message box without sending; a guided Session's opening run as a real turn in which the Agent quoted a Memory from the Brain; an Agent's direct edit of a note refused, after which it recorded a Memory instead; a note changed by hand showing "A note was changed in the folder" with "Keep the change" and "Put it back"; an Agent's change to a skill asked only in Joyfillia's own window, and "Don't allow" leaving the file as it was.
- **The night is built (brief 321, VERSION 163):** the installer places one job with no Agent at 03:00, which merges exact copies and writes "Last night's tidy-up"; it catches up once after a missed night. Seen on test data by a run by hand; not seen: a real tick at 03:00.
- **Not yet seen on the real app:** an Owner's edit of a note through the Files tool, a kit added, Quick actions' "Prompts", a question of the Brain answered from Home, a real tick at 03:00, and Allow on a skill's card (a script cannot press it: that press is refused while a debugging port is open, so it needs a person). From a standing conversation an Agent that is no Member writes nothing by a whole path (brief 219); the stage's closing review (358) found two other ways on 1 January 2027; brief 367 closed them, and its reviews 376 and 381 are answered.

- **The stage's close (1 January 2027).** Read by two models that built none of it: 358 (security: block, two ways through the wall between Workspaces) and 359 (the design against the code: built and tested underneath, not all of it reachable or true on screen). Briefs 367 to 372 closed what they found. Read again whole by 383: close, with six small faults and three rules no test held, all done by brief 387. Walked on the real app on 1 January: a skill removed with a file open and through a link, used by an Agent, prompts renamed and deleted at 50, the Brain's questions on Home and in the bar, the cards with the words. **The stage is closed but for the list above.**

## Stage 5, the Vault, Mail and the rest (23 to 26 November 2026)

- **The ground, the design and the plan of stage 5** (brief 036, 23 November): 17 phases. The board's check: the diff names only its three files and its brief; the second reading found 14 faults and all 14 were applied (brief 053, 23 November).
- **Five drawings** (brief 052, 23 November): JF-17 the Inbox, JF-18 Connected apps, JF-19 one app's permissions, JF-20 the Vault, JF-21 Loops. The board records all five pictures looked at.
- **The Inbox's list** (brief 057, 23 November). The add-on keeps the Inbox's notes (the For your info items) and decides which of the three sections each item belongs in.
- **The Inbox on screen** (brief 080, VERSION 82). "Approvals" became "Inbox": three tabs, Needs you, For your info and Done, a card for each item, and the chosen item on the right. A request is answered there with Approve or Decline as before. A Budget opens Settings; an Agent that waits opens its conversation.
- **Ask for a review** (brief 073, VERSION 75). When a folder follows an online copy, Save and share shows "Ask for a review", which opens the address of that copy's review page. No network is reached. Not yet seen on the real app (the board's words).
- **The Vault** (brief 153, VERSION 92). Passwords, keys and tokens are kept apart from the Brain and are never shown to a model. The Vault's own folder is closed to every program at Low. The builder removed each refusing rule in turn and a test failed every time (13 of 13).
- **Keys moved into the Vault** (brief 158, VERSION 118). Each Agent's key is taken out of its settings and handed to the engine at its start from the Vault. A settings file that cannot be read holds the turn rather than letting it go (brief 179, VERSION 118: the last two ways that failed open).
- **The Vault on screen** (brief 159, VERSION 118). A Vault list in Settings and in a Workspace's dialog, and a dialog to add an entry. The field never keeps what was typed in the screen's own memory.
- **The Vault answers "is a value here"** (brief 187, VERSION 129). One call tells the key check and the cloud package whether a text holds a Vault value, in the forms a value is likely to take (as written, in other encodings, reversed). It says "cannot tell" rather than "no". Known issues name what it does not find.
- **A saved login for Mail** (brief 214, VERSION 145). The Vault hands Mail its saved login only to one of the one or two hosts the Owner marked, as a whole host name. The mark is kept in the entry's protected file. Only the Owner's press marks it.
- **Where a saved login may be typed, and every hand-over counted** (brief 224, VERSION 147). A login saved with its site can be typed into a page only on that site. Every hand-over (a page, a command, a plugin, Mail) is written down; if it cannot be, nothing is handed. A login saved before this asks the Owner to press "Change" on it once.
- **A key refused for an uncounted hand-over is asked for again** (brief 227, VERSION 147). When the Vault refuses a key because a hand-over could not be counted, the engine asks again on that Agent's next turn, not only at a restart. For the first Agent, whose home is the engine process's own, the answer stays as before, so a first start, a Change and a Remove still take effect; both paths are tested on the engine's own functions. Left open for the first Agent: a key held at that moment is missing until its next Loop, a Change or a restart.
- **The rules for apps** (brief 146, VERSION 113). Every call to a connected app is judged by that app's own rules: its level, whether it asks before it sends or deletes, which Agents may use it, and a list of what was done.
- **Connected apps on screen** (brief 204, VERSION 141). A page of apps with levels, a catalogue, "Add by address" (checked first), a sign-in in the Owner's browser, and one dialog per app. It was drawn as JF-18 and JF-19.
- **Apps found on this computer, switched off** (brief 205, VERSION 141). The add-on can read two other programs' lists of apps and keep only a name and an https address. It is switched off by one constant that only a reviewed change may turn on, and while it is off no file is opened.
- **Mail** (brief 186, VERSION 138). A small mail server of Joyfillia's own with five tools: search, read and list folders only read; a draft and a send write, with a to, cc, bcc, subject and body and nothing else. 124 tests ran against stand-in mail servers on this computer.
- **The rules for Loops** (brief 147, VERSION 113). Only a listed kind of job may be a Loop's. An Agent that makes or changes a Loop asks on a card that names every field; unwatched, it is refused. Each run has its own Budget ($0.50 unless changed; a run on the plan counts $0.05). A refused or over-Budget run leaves a note in For your info.
- **Loops on screen** (brief 185, VERSION 129; its last faults, brief 193, VERSION 129). A week of Loops with past runs and planned ones, at most three cards a day and the rest counted. A Loop's sentence never raises an error, whatever its date.
- **Not yet seen on the real app:** every part of stage 5 above, and the Loops page has not been looked at beside its drawing JF-21. The fourth real-app round (25 November, reported) lists the Vault among what it met (323 tests passed); the board does not say the orchestrator looked.
- **Not built yet:** a secret handed to a program by name, the Apps chip, the browser (stage 5, phases 8, 11a and 13), a Mail row and the found-apps card (drawings first). The Vault works only on the Owner's system (its tests fail on others by design).

## Stage 6, Plugins (23 to 26 November 2026)

- **The ground, the design and the plan of stage 6** (brief 037, 23 November) and **the design corrected after its second reading** (brief 054, 23 November). The first found that the engine app's own plugins run "with full app authority", so the design builds Joyfillia's own box. The board's check: the diff names only its three files. The second reading's findings were applied; one finding's second door was refused with its reason, and one needed no change.
- **Four drawings** (brief 072, 23 November): JF-22 what a Plugin may reach, JF-23 New plugin, JF-24 the preview board, JF-25 comments on a page. The board records all four pictures looked at.
- **The box a Plugin runs in** (brief 047, VERSION 77). A Plugin runs in a box of its own, a session apart for each Plugin and Workspace, with a wall on the network. A Plugin of the engine app's own folder runs no code, not even its top level, until the Owner switches its folder on. Each new guard of its send-back was proved by taking it out: 12 of 12 turned a test red.
- **The shelf of Plugins** (brief 048, VERSION 75). A folder is checked against the rules, copied to a staging place and installed exactly as that copy. An update that adds reach or actions waits for the Owner's yes. "Copy to change it" and "Remove" (with or without its data) exist, and a choice for each action.
- **The door and the data of a Plugin** (brief 112, VERSION 84). A Plugin's page calls the add-on through one door, with a key only the box holds. Its data has caps. Another Plugin's data, another Workspace and a body of the wrong shape are refused with a sentence.
- **The Plugins page** (brief 121, VERSION 88). One row for each Plugin with its maker, version, a line of what it reaches, "Open", "Copy to change it", "Remove" and "What Agents may do" with a three-way choice per action.
- **The install sheet** (brief 122, VERSION 84). Before anything is installed the sheet says what the Plugin may reach, from the Plugin's own list, and what Agents may do with it. Every word of a manifest is shown as plain text.
- **A Plugin in a tab** (brief 125, VERSION 88). The fourth tool of the tool panel, with a tab for each open Plugin, "Plugin by <maker>" under its name, and Stop beside Fill and Close.
- **Agents and the guard** (brief 126, VERSION 88). An Agent's use of a Plugin is judged by the add-on: unknown things, paused Plugins, wrong input, an Agent that is no Member and "Not allowed" are refused; "Asks first" raises one card that shows the whole input.
- **An Agent builds a Plugin** (brief 136, VERSION 90). An Agent can start, check and ask to install a Plugin in a draft box, and the Owner presses "New plugin…" on a Session. The Owner's yes is the same install sheet.
- **A Plugin from a link** (brief 137, VERSION 91). "Install from a link" fetches one commit of a public repository at an address checked first, never checks it out, never runs anything in it, and refuses links and submodules. Then the same sheet.
- **A refusal never carries a Plugin's own words** (brief 151, VERSION 91). Any word of a Plugin in a refusal passes one check or is replaced by its kind.
- **The preview board** (brief 148, VERSION 91). "One page" and "Board" beside the size choice. Board shows every open page side by side at the chosen size.
- **Comments on a page** (brief 152, VERSION 91). "Comment" in One page; a strip shows "N comments", "Send to <Agent>" and "Clear". Send puts the pictures and the prompt in the message box and never sends. Everything taken from the page goes inside a data frame.
- **Paid Plugins, on the app's side** (brief 162, VERSION 104). The pay dialog shows the Plugin and its maker on their own lines. Names that look like Joyfillia's own, or hold quote marks, are refused.
- **The first set of nine Plugins** (brief 172, VERSION 118): Board, Data table, Timeline, Notepad, Timer, Colours, Pictures, QR codes and Icons, installed at the first start. A press is needed before a file window opens.
- **A Plugin with the Owner's own account** (brief 215, VERSION 146, wave 20). The box adds the Vault's key to a request to the one host the Plugin declared, in the main process, out of the page's sight, only to an installed account Plugin, over https, not redirected, at most 120 asks a minute. The door key's file was tried by the orchestrator on four roads and the guard refused each.
- **What the real-app rounds found, and what was fixed:**
  - **Second round** (24 November, pictures looked at by the orchestrator): not met points became two briefs; the Boss strip, clash card and "Stop sticks" were not run. **Faults of it** (brief 140, VERSION 90): a guided Session's "Start" was hidden under the message box, "Your account" opened Settings in a narrow window, and the sign-in dialog now shows the add-on's sentence when the service is off.
  - **The box measured on the real app** (brief 141, VERSION 90): a hint to look up a name sent a lookup past the wall; it is switched off for every renderer started after the box. The measuring list had shown false alarms, which it now judges truthfully.
  - **Third round** (24 November, reported; the orchestrator read the Report: 5 met, 2 not met, 2 not run). **Its faults** (brief 166, VERSION 118): among them, `plugin_check` failed on the real app because a box that mounted twice deleted calls in flight.
  - **Fourth round** (25 November, reported). **Its faults** (brief 195, VERSION 141): Notepad, Colours and Timer never started because two files declared the same names; the first set is now updated at the next start to 1.0.1, keeping data and choices. **The last two** (brief 210, VERSION 141): a failed disk write no longer blocks an update for good, and the comment catch is tested with six cases.
  - **The box opens no file window by itself** (brief 198, VERSION 138): the closing review of stage 6 found a Plugin with no file reach could open the system's file windows after one press and print without one; both are switched off.
- **Open, from known issues:** a Plugin in its box can still send data out inside the name lookup of a live-call feature (WebRTC); four ways to wall it were tried and none is a wall. **No Plugin from another person ships before this is closed.**
- **Not yet seen on the real app:** an account Plugin under the real sandbox with its test account, and nothing of waves 17 to 20: the fifth real-app round has not been run. In the fourth round (25 November, reported) the board writes as met: the install and Health, the third round's four fixes, light mode, paid Plugins and the preview board; it does not say the orchestrator looked. Not built: stage 6's closing.

## Stage 7, Pro, the account and the service (23 and 24 November 2026)

- **The ground, the designs and the plans of stages 7 and 8** (brief 038, 23 November), **corrected after their second reading** (brief 055, 23 November: 17 findings applied, none refused). The board's check for 038: the diff names only its five files; it was read in part.
- **Five drawings** (brief 075, 23 November): JF-26 Your account, JF-27 Get Pro, JF-28 Share to the web with the key check's finding as a second state, JF-29 the Store, JF-30 the website. The board records all seven pictures looked at.
- **The contract and a stand-in service** (brief 060, 23 November). The one interface to the online service is written down (`v1.md`) with a stand-in that answers every call and 76 tests that run against any address.
- **Signatures in one module** (brief 061, 23 November). One module checks a signed thing: any one-byte edit, a wrong purpose, an old or expired serial, a clock held back, is refused. 47 tests.
- **One signed format** (brief 088, VERSION 75). The contract and the stand-in issue exactly the format the add-on checks, and a Pro proof can be checked with no connection.
- **The add-on's one client** (brief 078, VERSION 75). One client makes all 37 calls to the service, each body compared with the contract. A release reaches only its own https address.
- **Joyfillia's release identity** (brief 074, VERSION 75). A release has its own name, publisher and feed, and reads an update only from the feed in its build stamp. A downloaded descriptor is checked before the installer opens it.
- **Free's limits** (brief 062, 23 November, in the add-on; brief 079, VERSION 75, on screen). Home says "2 of 3 Workspaces on Free"; at the limit "New Workspace" shows the add-on's sentence and a way to Get Pro. A door refuses with its sentence. Pro lifts Workspaces, Sessions and workers; Agents up to 100.
- **Get Pro and the Pro code** (brief 097, VERSION 82). A Pro code is a signed proof; a clock held back is not Pro; the old setting that said "Pro" is no longer a way in.
- **Sign in, and Your account** (brief 098, VERSION 82). An email and a code sign the Owner in; Your account shows the state; signing out and deleting the account are there. No door returns the token.
- **A vendor program switched off for everyone** (brief 099, VERSION 82). A signed notice from the service can turn a named program off for every computer, with a sentence; an unsigned, old or Pro-labelled one changes nothing.
- **The add-on inside the package** (brief 100, VERSION 82). A packaged Joyfillia installs its add-on at the first start, and at each start only when the data folder's is missing or older.
- **The key check finds accidents** (brief 084, VERSION 77). Before something is shared, every file is searched for the Company's keys, also inside archives, PDF pages and picture text. Findings are listed with a sentence.
- **Light mode** (brief 064 in the add-on, 23 November; brief 149 on screen, VERSION 92). On by default below 9 GB of memory, it limits the Agents at work to two. A third turn is refused with a sentence that says to send it again, because the engine can only refuse, not wait.
- **The update settings behind the guard** (brief 065, 23 November). An Agent's change to the data folder's or an Agent's own `config.yaml` waits for the Owner, wherever the conversation is; nobody to ask means refused.
- **Memory in use, and the report to copy** (brief 110, VERSION 84). Settings' Help shows the memory in use. "Copy a report" has no logs; "Add the last log lines" shows exactly what will be copied and what was left out.
- **Published links** (brief 111, VERSION 88): "Publish a copy" in the Share dialog, with the key check; an Agent's publish is a send on a card. **Live links** (brief 135, VERSION 90): "Show it live" shares a preview from one port, for a chosen time, with a password.
- **Credits on the app's side** (brief 123, VERSION 88). A turn on credits is booked at what the service charged, $0.01 a credit, never the engine's estimate. The picker says "about N credits a turn".
- **The store, and sync** (brief 131, VERSION 89, the store; brief 150, VERSION 92, sync). The Library shelf can show items from the Store, each package checked. Sync sends the Plugins the Owner made in a Workspace to the Owner's other computers, or shares one by email, and offers it there as a card that needs a yes.
- **The website as files** (brief 056, 23 November). Documents, Privacy and Terms, each opening "Draft for the Owner to read. Not published." No domain, host or contact is named.
- **The script that measures 100 Agents** (brief 132, VERSION 89). The script only; it refuses the platform's own data folder. The run on the real app is owed.
- **Not yet seen on the real app:** every part of stage 7 above. Waiting on the Owner, as the progress page says: the release and its package (phases 16 and 17).

## Stage 8, as far as built (24 November 2026)

- **Sales and makers' earnings** (brief 167, VERSION 104). In the stand-in service: a sale counts once; a refund within 30 days is never paid; a payout takes only sales 30 days old, once each, less what a chargeback took; payout details change only with an 8-digit code (10 minutes, one use, locked after 5 wrong tries). No route pays; payouts happen only in the test harness.
- **Ready for a second system** (brief 168, VERSION 104). One module, `system.py`, holds what differs between systems; five callers moved behind it. When it cannot tell, it says so and never guesses.
- **What is sent to a cloud computer** (brief 177, VERSION 118). Only listed settings go, each value checked against what that name can be, and every key file of every home is searched first.
- **Answer from the phone, the add-on's half** (brief 178, VERSION 118). Pairing with a messaging robot by six digits (10 minutes, 5 tries); cards go only to the paired private chat, after redaction and the key check; an answer is taken once, within 10 minutes. 77 tests.
- **Not yet seen on the real app:** any of it. Waiting on the Owner (progress page): stage 8's phases 1, 4, 6 and 8 (a cloud computer, a download, another system).

## The guard after waves 17 to 21 (25 and 26 November 2026)

Waves 17 to 21 (VERSION 138 to 147) were mostly about one thing: the guard that limits what an Agent may do. This is in plain words what it stops now, and what it does not yet stop. The second part comes from [known issues](../process/known-issues.md), and it is not softened.

**What the guard now stops** (merged, each after a security review by another model, none seen on the real app):

- **Joyfillia's own files are shut to every tool of every Agent, wherever the conversation is** (brief 183, VERSION 145). Before, in a standing conversation nothing of Joyfillia's counted as a place at all; in a Workspace a card asked the Owner, who does not read code, whether an Agent may rewrite its own guard. Now the add-on's own folders, the Plugins' folder, the Vault's folder, the store and another Agent's key files are refused to every file tool, command and search. The builder's Report counts 264 of 264 refused. The guard also **fails shut**: a store that will not open, or a hook that raises or is late, holds the turn instead of letting it go, and a hook now ends in 0.0 to 0.7 seconds with the store locked (it took 28 to 45 seconds, past the engine's 30, which lets the turn go). Each of the 35 new rules was taken out once and a test failed each time.
- **No key in an Agent's own home** (brief 211, VERSION 145). In an Agent's own home, key files, sign-in files, its settings and state files, certificate and key files, and names that say secret, password or cookie are shut. A search that would walk past a key is refused. A file written as an address (`file:`) is read as the path.
- **A command handed to another shell is read like any other** (brief 184, VERSION 145). Before, `cmd //c` with two slashes, a shell inside a shell and many other wrappers were not read at all. 112 wrappers, each with a delete, a write, a copy of a tree, a send and an install, make 560 cases through the real guard. Of these, 148 passed unread before; none do now. A command it cannot read, such as one hidden in a variable or encoded, asks on a card headed "Run a command Joyfillia cannot read" that shows the whole command.
- **A file named in an Agent's answer is not sent out past the guard** (brief 212, VERSION 145). A line in an answer that names a file makes the engine send that file with no tool call, so no hook saw it. The guard now judges every such file before the answer leaves, inside one limit of 2 seconds. A text over 100,000 letters or with over 100 such marks is held unread. When the guard is late it sends only its own "held" sentence, never the file.
- **A saved login or a key goes only where it was meant.** Mail gets the Owner's saved login only at the one or two hosts he marked, a login typed into a page goes only to its own site, a Plugin with the Owner's own account gets the key only at the host it declared, and every hand-over is counted or nothing is handed. These are in the stage 5 and stage 6 sections above.
- **What the Owner approves is what was shown**, and **the Agents' commands on a key start at Low:** in the stage 4 and stage 3 sections above.

**What it does not yet stop.** Until the ways below are merged shut, **nobody is told that the guard cannot be switched off.** Three ways are open on `main` since wave 19 (tier 3). The reviewer of the join found them, and known issues words them so:

1. **A move that does not happen is believed.** A command that says `cd` somewhere that never happens, and then reads a file of keys by a bare name, goes at a home that holds the data folder: in a conversation, in a Task and in a Loop's run. `sh -c 'cd /tmp'`, `env cd /tmp` and `cd /no/such/place` were tried: six of seven spellings printed a scratch key file in a real shell.
2. **Git settings handed by the environment.** A folder-history command whose settings are passed in the environment (an alias that runs `rm -rf` on a folder) goes everywhere, and removed the scratch folder it was aimed at.
3. **A path whose first part is only blanks, then `..`.** The guard trims a value before judging it and the engine does not, so `read_file` and `write_file` with a path that begins with a blank and climbs go, in a Loop's run too. In a test on another system the engine's real tools then read another Agent's file and wrote the marker file that switches the Low wall off.

The same entry lists five more ways that the next rounds of review found: a path written as `file:` and then a climb, a list given as a JSON string that is not read (`delegate_task` with `tasks` as a string), a `#` comment that moves a copy's target, a move the reader cannot place followed by a bare name (a `for` loop, `cd $(…)`), and a skill written with no card where nobody watches. Each has a brief and none is merged.

Also open, from the guard's reviews of 26 November:

- **The speech tool writes onto Joyfillia's own files:** `text_to_speech` with a relative output path passes the hook, and where the engine stands in the data folder the path lands on the marker file that switches Low off, the guard's code and the store. A rule that gives every engine tool a line of what it opens, with a tool that has none held, is built and still in review; it is not merged.
- **A wrapper on no list** (`taskset 1 cp x <outside>`) carries a copy or a send past the reader; deletes and redirections are still caught.
- **One reader for both lines of the guard** is not built: a bare `cd` inside a wrapper's quoted command, three spellings of the home, `uv run`, `docker run -v`, `tmux`, `eval --`. Standing at a home that holds a Workspace, 18 of 40 ordinary lines ask.
- **A file named in an answer:** the 2-second limit cannot interrupt one long pattern match (4 seconds measured for 100,000 backticks; still held). The app's chat can show the file for a moment on the Owner's own screen while an answer streams. Another Plugin that registers the same hook and comes first can send its own text.
- **The file tools and the connector tools do not run at Low.** For them the guard's path rule is the only thing before the store and the key files.
- **The engine's process stands in the data folder** and a Task's worker stands in the Task's workspace with its folder first on the module path: a fix for the first is built and reviewed but not merged; the second needs a brief of its own.
- **On a busy computer two things show:** two tests fail on time inside the whole run and pass alone, so the Owner may see an answer that names files held more often than it should be, and a Task's board slow to start. It is not a hole.
- **Cards near a Workspace are many:** 67 of the reviewer's 190 ordinary lines and 21 of the builder's 191 asked.

The numbers for these waves are in the next section.

## The Chief of Staff in a Workspace's folder (brief 251, 27 November 2026)

Round 5 found that the first job in a new Workspace could not be done: the guard refused every change by the Chief of Staff, because it is never a Member. Now **in a Session the Owner opens in a Workspace's folder, the Chief of Staff changes that folder's files as the Workspace's Members do**, with no card. One function says who may: `access.works_in`. Being let in writes no Member, so every screen shows the same Members, counts and amounts as before, and the Brain, the Library's skills, teams, Missions and files sent to a chat still go by the stored Members.

It holds only where somebody watches and only in the Workspace the Session started in. At a Session's first turn, before anything can hold it, the add-on keeps which Workspace its folder is in, once and for good: a Session begun outside every Workspace, in a Task, where nobody watches, or whose first turn it never saw (one opened before this change, a branch) keeps none, even if a later turn starts afresh in a Workspace's folder. A Helper goes by the Session that started it, and a compressed conversation goes on where it started. Everywhere else the Chief of Staff is refused as before: another Workspace, a conversation that moved into the folder later, a Session older than this change, a Task, a Loop's run, approvals off. What stays open is hole 79 of the [threat model](threat-model.md). Not yet seen on the real app.

## The window's reach, cut back (briefs 254, 261, 262, 268 and 269's first slice; 27 to 29 November 2026)

Known issues, 27 November 2026: an Agent's command at Low can drive the app's window, and the window could ask the app's main process for nearly anything. No wall closes that for the beta. What is built takes away, door by door, what no screen of Joyfillia needs. Each brief's "Verification" holds what was run.

- **The key between the app and its engine (254, `VERSION` 154).** An app started above Medium could not talk to its engine at all. Now a caller whose level Windows will not let the engine read passes the door only with the key the running engine made; the key is kept behind the wall that keeps the Vault from Low. A caller at Low is refused even with it. The verdict has one owner (`plugin_api._below_medium`).
- **The one-step roads (261, 262; `VERSION` 153).** The main process refuses, in the handler that owns each call: a shell at the app's level, opening a file that would run as a program, a text written into Joyfillia's own data (the switch that turns Low off among them), and the other bridge calls that could undo Low. Every bridge door that names a path asks the same two questions in one place (`fs-ipc.ts`): is it Joyfillia's own; would opening it run something. The refusal is one sentence (`PLACE_BLOCKED`); three sentences wait for the Owner's words.
- **The app's git (268).** The 21 git doors take a folder from the window. They now pin the folder to a real repository, refuse Joyfillia's own data and option-like names, and switch off every way a folder's own git settings start a program that four reviews found: hooks as files and in settings, filters, the file watcher, helpers, the ssh key command, submodules (the app's git looks into none), the fetch of a missing object, and a conditional include (such a folder is refused whole). The list is in one module (`git-careful.ts`); the plants are tests on real git (`git-ipc-careful-folder.test.ts`). **Left open on purpose:** a push to a remote that is a folder on this computer runs that folder's hooks. Brief 277 (the app's git at Low, push only over https and ssh) closes it and ends the list as the only wall.
- **The `api` door (269, first slice).** The window passes any path to the engine's local server: 618 routes ([the list](the-api-door-routes.md)). `api-door.ts` now holds the list of what the beta's screens may ask (27 routes and the add-on's own). Nothing is refused yet: a call off the list is written to the app's log, once per route and never with a value. On the real app the record found 13 such calls. The refusal is the next slice.

**Still open, by name:** the window's own connection to the engine runs commands and answers Approval cards (brief 275, waits for the Owner); the add-on's own git has a shorter list (brief 279); `gh`'s sign-in works at Low (known issues, 29 November 2026).

## The checks on a hosted Windows machine (30 November 2026)

Since 30 November 2026 every push that changes the app or the add-on, on `main` and on a worker's branch, runs **Joyfillia on Windows** on GitHub's own Windows machines (`.github/workflows/joyfillia-windows.yml`; the Owner's yes, ledger): the app's main-process tests for the git doors, the `api` door, the door key and the places, the types, and the add-on's whole suite cut in eight parts side by side. The whole run took 19 minutes; on the Owner's computer the add-on's suite alone takes two to three hours. It reads the repository and nothing else.

A hosted machine is not the Owner's computer, and some tests fail there on `main` too, most of them tests of Windows' Low level. **A branch is compared by name with this list, not with zero.** The first run (run 46302249115, `main` as of 29 November):

- The add-on, 17 names: 
`test_door.py::test_a_program_at_low_cannot_list_the_doors_folder_nor_open_its_file`; `test_door.py::test_a_program_at_low_is_refused_with_no_key_a_wrong_key_and_the_right_key_and_learns_no_id`; `test_door.py::test_a_stand_in_on_a_dead_engines_port_is_not_handed_the_new_engines_key`; `test_history_unsaved.py::test_108c_a_setting_that_could_still_run_a_program_steps_the_hidden_save_aside[worktree]`; `test_low_wall.py::test_a_key_file_moved_in_with_its_own_label_is_found_and_shut`; `test_low.py::test_a_data_folder_open_to_low_reads_is_found_and_shut`; `test_low.py::test_a_file_or_folder_moved_into_the_data_folder_is_found_and_shut`; `test_low.py::test_a_junction_at_the_tools_path_opens_nothing`; `test_low.py::test_a_pip_or_npm_config_in_the_tools_store_is_shut`; `test_low.py::test_a_tools_store_shut_by_the_first_walk_is_opened_again`; `test_low.py::test_the_trust_is_for_that_one_repository_only`; `test_paths.py::test_windows_tells_d10_and_step_10_its_case_table`; `test_plan_board_task.py::test_a_board_task_of_an_agent_set_to_read_only_does_not_start`; `test_vault.py::test_a_changed_value_is_still_refused_to_low_and_its_label_is_the_folders`; `test_vault.py::test_a_program_at_low_cannot_list_the_vault_or_open_its_files_but_opens_a_file_beside_it`; `test_vault.py::test_a_vault_folder_made_open_to_low_is_shut_before_the_first_value_is_written`; `test_vault.py::test_a_vault_whose_label_was_stripped_hands_out_nothing`
.
- The app, 4 names in 2 of 17 files: `git-ipc-places.test.ts` > "an empty folder is made a repository and gets its worktree" and "push and commit-and-push are refused, and the planted helper did not run"; `git-worktree-ops.test.ts` > "listBranches: lists locals and flags the checked-out branch" and "addWorktree: existing default branch switches the main checkout, not .worktrees/main".

.
- The types ran out of memory on that run; the workflow now gives them more. They pass on the second run (46304579247, `main` at `701711ac234`).
- The second run gave the same 17 add-on names and the same 4 app names, and two more in `fs-ipc-data-folder.test.ts` ("refuses a file with a second hard link…" and "still writes a file in a Workspace…"), which had passed on the first run. They are not the machine's: the guard reads a folder's identity as a rounded number and can take two folders for one (brief 281; measured on the Owner's computer too). 281 is merged (30 November): they pass on the hosted machine since, and a branch that has not merged `main` can still show them.
- The third run (46309798402, `main` at `469a070405f`, 30 November, the first with the folder guard's tests in the app's job): the same 17 add-on names; in the app's job the same 4 names, and 52 more in the engine's own tests of the folder guard, which the job did not run before: `plugin-files.test.ts` 28, `plugin-files-spellings.test.ts` 22, `plugin-files-hardening.test.ts` 1, `plugin-files-ipc.test.ts` 1. All 52 pass on the Owner's computer. Read, not proved: the hosted machine's temp folder is spelled with a short name (`RUNNER~1`) and the guard answers with the long one, so a folder granted under the short spelling is not the folder asked for. The same difference fails the 4 git names. Known issues has the question this leaves for a person whose own temp folder is spelled that way. The types pass. The new job "What changed" ran: on a branch it starts only the job the branch's changes need.

Why the Low tests fail there is not yet known (read: a program at Low cannot start the hosted machine's Python). Until it is, **the Owner's computer stays the place where Low is proven**: a slice that touches Low still gets its Low tests run there by the orchestrator.

## Checks after each wave (23 to 26 November 2026)

Each bullet is the board's cell or the Verification for that wave, as written. Where a number is not written, the bullet says "not written down". The engine's folders are "unchanged" only where the cell says the engine check was empty or the diff was read.

- **`VERSION` 191, 2 January 2027** (briefs 384 to 386, 388, 391, 393, 394, with the mends after reviews 395 and 396), on the Owner's computer, run by the orchestrator. No work is lost by a merge, a throw-away or an Undo all; an older save and what Undo all took can be brought back, byte for byte; nothing that looks like a key goes online unasked; a team starts in any folder. Before the merge: the 20 add-on files it touches, each alone, no failure left; types 0; lint 0 errors, 438 warnings; our screens 2,765 passed; build 0; the engine check printed nothing. Walked on the real app with a test Company, a free model and an online copy on this computer: what was seen and what was not run stands in each brief's Verification. The platform tests were not run again. The whole add-on suite over 190 and 191 together, each of its 167 files alone, 00:57 to 05:37: 17,264 passed, 299 skipped, 21 expected to fail, no failure (tag W4).
- **`VERSION` 192, 2 January 2027**, on the Owner's computer, run by the orchestrator. When the removal of a copy stops half-way, the copy stands again whole and no file of the Workspace is touched (found by review 399, which read the mend too). The two new tests failed on the old code, one by losing an edit made in the Workspace. Nine add-on files that touch it, each alone: 2,414 passed, no failure. Not run: the whole suite over it, the real app.
- **`VERSION` 193, 2 January 2027** (brief 398), on the Owner's computer, run by the orchestrator. An Agent credits the Owner only with what the Owner said: who noted a Memory stands first on its line and its words in quotes, a Memory that names the Owner says so when the Owner did not write it, and Joyfillia's own mark copied into a Memory is left out. On the real app, a free model, the same question in five new Sessions: 5 of 5 right (before: wrong). Eight add-on files that touch it pass (the brief has the counts). Not run: the whole suite over it.
- **`VERSION` 194, 2 January 2027** (briefs 403, 404, 405), on the Owner's computer, run by the orchestrator. A narrow window keeps its side and its bar down to 400 px; a call to a free model costs $0 and the Owner is no longer told it has no price; Stella says when the answer may stand in notes she is not shown, and offers to ask; five small things. Types 0; lint 0 errors, 438 warnings; our screens 219 files, 2,810 passed; build 0; 18 add-on files that touch it, one failure, mended and green; the engine check printed nothing. Seen on the real app: each brief's Verification. Not run: the whole suite over 192 to 194 (it runs with 195), the platform tests.
- **Briefs 397 and 402, 2 January 2027** (screens only), on the Owner's computer, run by the orchestrator. Types 0, lint 0 errors, screens 217 files with 2,773 passed and one chancy test mended, 174 passed outside the plugin, build 0; the closing of a Session and the preview's buttons seen on the real app.
- **`VERSION` 190, 1 January 2027** (briefs 356, 360, 362 to 372, 379, 380, 387), on the Owner's computer, run by the orchestrator. The whole add-on suite before the merge: 160 files, 16,345 passed, 262 skipped, 22 xfailed, 1 failed (a test's own folder name, mended: 69 passed alone). The first 42 files ran on a slightly older copy of the same work; the whole run over `VERSION` 191 covers them. Types 0; lint 0 errors, 435 warnings; our screens 2,695 passed; build 0; the platform tests 46 failed in 29 files, the engine app's known ones but for 8 that were mended or pass alone; the engine check printed nothing. Walked on the real app with a test Company on a free model: what was seen and what was not run stands in each brief's Verification. Found by the walk: an Agent named Con showed no commands (mended before the merge), and five older faults (known issues, 1 January, "Found by the walk of 190").
- **The whole add-on suite on `main`, `VERSION` 189, 31 December 2026**, on the Owner's computer, run by the orchestrator: 15,507 passed, 244 skipped, 20 xfailed, 10 failed in 4 hours 6 minutes. Three of the ten pass alone (load); seven fail alone and are brief 356's (known issues, "Seven kept tests fail on `main`"). The engine check printed nothing. Not run: lint, types, the screens' tests, the platform tests, hosted.
- **Checks after the first joined run of 23 November** (the night's jobs: the Inbox's list, saved prompts, the tidy-up's rules, the guard around notes and skills, the contract and the signatures, Free's limits, light mode in the add-on, the website's files, the update settings): the whole add-on suite 3,661 passed, run on the Owner's computer. Failed, lint, types, screens and the engine's folders: not written down.
- **Checks after the wave of VERSION 75** (24 November): joined with nine other jobs on the Owner's computer, the add-on's tests 3,790 pass, 9 skipped, 0 fail; the screens' tests 1,317 pass; types and lint clean; the platform tests 39 fail in 24 files of the engine's app, the baseline; the engine's folders unchanged (engine check empty).
- **Checks after the second wave** (VERSION 77, 24 November): joined, the add-on's tests 4,142 passed, the screens' 1,349, the platform tests at the baseline. Failed, lint and types: not written down.
- **Checks after the third wave** (VERSION 82, 24 November): the add-on's tests 4,525 passed and 0 failed; the screens' 1,463; types and lint clean; the platform tests as main.
- **Checks after the fourth wave** (VERSION 84, 24 November): the add-on's tests 4,779 passed and 0 failed; the screens' 1,529; types and lint clean; the platform tests as main.
- **Checks after the fifth wave** (VERSION 88, 24 November): types 0, lint 0 errors, the screens' tests 1,776, the add-on's tests 5,187 on the Owner's computer, the platform tests as main; the diff was read (engine, packages, deleted tests, keys: nothing). The number failed: not written down.
- **Checks after the sixth wave** (VERSION 89, 24 November): types 0, lint 0 errors, the screens' tests 1,803; the add-on's tests 5,413 passed and 3 failed (a line-end fault of the test helper, fixed; the file run again: 191 passed); the platform tests 41 in 25 files as main; diff read: nothing.
- **Checks after the seventh wave** (VERSION 90, 24 November): types 0, lint 0 errors, the screens' tests 1,848, the add-on's tests 5,621 with 0 failed, the platform tests 41 in 25 as main; diff read (engine, packages, deleted tests, keys: nothing).
- **Checks after the eighth wave** (VERSION 91, 24 November): types 0, lint 0 errors, the screens' tests 1,887; the add-on's tests 5,826 passed and 5 failed (two faults of the link tests' own helper, fixed; the file run again: 182 passed); the platform tests 41 in 25 as main when run alone; diff read: nothing.
- **Checks after the ninth wave** (VERSION 92, 24 November): types 0, lint 0 errors, the screens' tests 1,935; the add-on's tests 6,109 passed, 1 failed and 1 error, both faults of joining (a source key a sentence test did not know; a test folder removed while stood in), fixed, the two files run again: 259 passed; the platform tests 42 in 26 alone, the one more being the engine's own probe of a terminal, failing on main too that hour; diff read: nothing.
- **Checks after the tenth wave** (VERSION 104, 24 November): types 0, lint 0 errors, the screens' tests 1,968; the add-on's tests 6,332 passed and 2 failed, both faults of joining in the second-system work's own new test file (the Vault's file not on the seam test's list; a path of the second system that cannot keep its form on the Owner's system), fixed, the file run again: 64 passed, 5 skipped; the platform tests 42 in 26 as main that hour; diff read: nothing.
- **Checks after the eleventh wave** (VERSION 113, 24 November): types 0, lint 0 errors, the screens' tests 1,970; the add-on's tests 7,472 passed and 2 failed, both the seam test meeting calls that two other jobs had built beside it, named with their counts in its list and written as debt, the file run again: 64 passed, 5 skipped; the platform tests 42 in 26 as main; diff read: nothing. The 17 slow tests of the hidden save were not run: the computer was not quiet.
- **Checks after the twelfth wave** (VERSION 118, 24 November): types 0, lint 0 errors, the screens' tests 2,081; the add-on's tests 8,011 passed, 1 failed and 2 errors: the two errors were the keys' tests removing their folder while a sweep still held the store (the test's clean-up now waits; the file run again: 139 passed), and the failure, a key check test of a PDF, passed alone and in its whole file twice (346 passed) and is written as a flake to watch; the platform tests 42 in 26 as main; diff read: nothing (15 key-shaped strings are made-up words in two test files). Not run: the real app.
- **Checks after the thirteenth wave, the board's wave 15** (VERSION 125, 25 November): types 0, lint 0 errors, the screens' tests 2,081; the add-on's tests 8,296 passed, 69 skipped, 0 failed; the platform tests 43 failed in 27 files, one more than main's 42 in 26; the wave changes no file of the app, so it cannot be its own: a flake under load, as three workers ran meanwhile; diff read: engine untouched, no package, no deleted test, no key. Not run: the reviewer's cases on the Owner's computer with each rule removed.
- **Checks after the fourteenth wave, the board's wave 16** (VERSION 129, 25 November): types 0, lint 0 errors, the screens' tests 2,129; the add-on's tests 8,971 passed, 70 skipped, 1 failed: a test that counted nine hooks of the guard (now ten, by the ledger's ruling), changed and its file run again: passed; the platform tests 43 in 27 as the wave before; diff read: engine untouched, no package, no key, four Vault tests replaced by wider ones. Not run: the real app.
- **Checks after wave 17** (VERSION 138, 25 November): the add-on's tests 9,230 passed, 2 failed under load (a 5-minute clock and a 15-second answer; both pass alone: 2 passed in 423 seconds), 73 skipped; the platform tests as main; diff read: engine untouched, no package, no deleted file, no key; one box test is now for the Owner's system only. Types, lint and the screens' tests: not written down.
- **Checks after wave 18** (VERSION 141, 26 November): types and lint, 0 errors; the screens' tests 2,264 passed; the platform tests as main (41 failed in 25 files); the add-on's tests 9,381 passed and 54 failed, all of them Mail's server tests: the engine puts the platform's trust in place of the TLS class at every start, and the tests' stand-in server then asked for a client certificate. The stand-in is now built on the system's own class and the 146 pass with the trust injected and without; Mail itself was right. The suite was not run whole a third time. Diff read: engine untouched, no package, no deleted file, no key; one test replaced, read.
- **Checks after wave 19** (VERSION 145, 26 November): types pass, lint 0 errors, the screens' tests 2,264 passed, the platform tests as main (41 failed in 25 files); the add-on's tests 11,390 passed, 2 failed, 84 skipped: both on time under the whole run and both pass alone (a Task's small server 23.5 seconds against 15; a 2-second deadline came first, so the answer was held: it failed shut). Fixed while joining: a Workspace test's expectation, `file://localhost`, and `find`'s own end of a clause read as the drive's root. Diff read against main: engine untouched, no package or lock file, nothing outside the add-on, the Plugin screens and docs, no deleted file, no skip but marks for the Owner's system, no key; 28 tests renamed, each to the stricter rule (waits or asks became refused or held), 337 added. Not seen on the real app.
- **Checks after wave 20** (VERSION 146, 26 November): types pass, lint 0 errors, the screens' tests 2,268 passed, the platform tests as main (41 failed in 25 files); the add-on's tests 11,469 passed, 2 failed, 84 skipped: a Task's small server slow under the whole run (known) and one live-link test, both pass alone. Run alone before: 167 passed for the account and build Plugins' tests, 656 for the Vault's files and Mail's server, 128 for the box's test. Diff read: engine untouched, no package or lock file, outside the Plugin screens and the add-on only the box and its test fixture, with one `JOYBOT:` line, no deleted file, no key; one test removed because its rule is reversed (an own account was refused until the Vault existed). Not seen on the real app.
- **Checks after wave 21** (VERSION 147, 26 November): on the Owner's computer first, 1,065 passed and one failed that passes on main (the turn check while the store is held: since this wave a comparison counted a hand-over); sent back and fixed, then the Vault's files 598 passed. Full check: types pass, lint 0 errors, the screens' tests 2,268 passed; the add-on's tests 11,562 passed, 1 failed, 84 skipped: the known deadline test, 51 of 51 alone; the platform tests 42 failed in 26 files against main's 41 in 25, run twice: the one more is a probe script's test that passes alone (2 of 2) while the wave touches no file of the app. Diff read: add-on only, engine untouched, no package, no deleted file, no test removed, 57 added, no skip, no key. Not seen on the real app.

## New `JOYBOT:` lines in the engine's app since 22 November 2026

Each marks a change to a file of the engine's app outside Joyfillia's own plugin. These are the 96 lines in 45 files that were not there when the last entry above this part (the Budget for one Mission) was merged. They were found by comparing the lines of `git grep -n "JOYBOT:"` at that merge and now, and each line's first commit.

- **The engine app's own git calls start no program a folder names.** `electron/git-careful.ts` (1 line) and its test (1): the settings for every call the app makes in a folder, so that no program the folder's history names starts. `electron/git-review-ops.ts` (6): no external diff program, no text conversion and no filter the folder's settings name. `electron/git-worktree-ops.ts` (1): the same, its filters included. `electron/no-console-git.ts` (1): the host passes the same settings, first reads which filters the folder names, and does not run if it cannot read the names.
- **The renderer's debugging port is closed unless asked for.** `electron/dev-cdp.ts` (2), `electron/dev-cdp.test.ts` (1) and `electron/main.ts` (1): an Agent's command at Low could reach a port on this computer and run code in the screen, so it opens only for a development run that asks for it, never in a packaged build.
- **The engine's name never reaches the screen.** `src/lib/chat-runtime.ts` (2) and `src/lib/chat-runtime.joybot-words.test.ts` (1): every message of every Session passes one call that puts the app's own words in place.
- **A card's first lines for a Plugin's action and an Agent's publish.** `src/components/assistant-ui/tool/approval.tsx` (2) and `approval.joybot.test.tsx` (1): the marks of JoyBot's cards come from one small module of the Plugin, and a send outside the Company, a change outside a Workspace's folder, a Plugin's action and a publish have first lines of their own.
- **The Plugin box.** `electron/main.ts` (2): the box is imported at the top and walls every Plugin's page, and the Plugins' own web scheme has only the privileges the box owns. `src/contrib/runtime-loader.ts` (1): a Plugin of the engine app's own folder runs no code, not even its first line, until the Owner switches its folder on. `electron/joyfillia-plugin-box.ts` (2): the account's key is added to a request here, in the main process, because only here it is out of the page's sight; and a hint to look up a name was sending a lookup past the wall, so it is switched off. `electron/preload.ts` (1), `src/global.d.ts` (1): the box says which Plugin the Owner just pressed in, so the box on screen gives it the keyboard (listen only). `src/app/chat/composer/focus.ts` (1), its test (1) and `src/sdk/composer.ts` (1): one filter on what is handed to a message box, set by the Plugin, so nothing taken from a page reaches it unframed.
- **The Plugins' door key is for the box alone.** `electron/fs-ipc.ts` (4) and `electron/fs-ipc.test.ts` (1): the doors that read and change files refuse the door key by name and through a link. `electron/hardening.ts` (2) and `hardening.test.ts` (1): the renderer's reads never reach it; a short name or a link is caught when the real path is checked.
- **Joyfillia's release identity** (stage 7's release step and stage 8's second system). `electron-builder.config.cjs` (10): its own title, name, maker, link scheme and feed (a feed only a release has, none by default), a package signed only as its own Publisher, and a feed folder for the second system and its still-borrowed artwork. `product-identity.cjs` (1) and `electron/install-stamp.ts` (1): its own build's names, and its release values in the build stamp. `electron/deep-link-protocol.ts` (1) and its test (1), and `electron/main.ts` (9): its own link scheme, so an install never takes the engine's links; a release reads its feed only from its stamp; every downloaded update descriptor is checked against this build's identity. `electron/updater/app-installer.ts` (1), `feed-config.ts` (1) and the tests `app-installer-strategy.test.ts` (2), `feed-config.test.ts` (2), `joyfillia-wiring.test.ts` (1), `joyfillia-mac.test.ts` (1): the same two rules, for the installer's update step and the second system's. `scripts/before-build.mjs` (3): packaging is refused when the stamp and the step disagree on whether it is a release, and a special key on some keyboards opens Joyfillia's own scheme. `scripts/before-build-release.test.mjs` (2), `scripts/bundle-electron-main.mjs` (2) and its test (1), `scripts/write-build-stamp.mjs` (3) and its test (1): the build is named from its stamp, never from the caller's environment, and the stamp carries the release values.
- **The add-on's online service gets its four values at every start.** `electron/backend-env.ts` (3), `electron/backend-env.test.ts` (2) and `electron/main.ts` (4): whether this is a release, the service's address, the public keys by purpose and the app's own version are handed to the add-on at every start of the engine, written last over its settings, whatever path starts it.
- **The add-on is installed at the first start.** `electron/bootstrap-runner.ts` (1), its test (1), `electron/joyfillia-addon-wiring.test.ts` (1) and `electron/main.ts` (3): a packaged build runs Joyfillia's own installer step before the engine starts; a failure is logged and the engine starts anyway.
