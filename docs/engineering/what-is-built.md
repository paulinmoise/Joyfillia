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
- **Not shown yet:** conflicts between Memories, readable notes, a count of Private notes. **Not checked:** the Brain screen at 1280 x 640 and by keyboard only.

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
