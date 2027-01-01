# The threat model: every road an Agent's action can take

What an Agent can reach, by which road, at which level, and what stops it. Written on 27 November 2026 from the code on `main` (add-on `VERSION` 149), with the tool-call guard of wave 24 (`VERSION` 150, brief 232 and the three it stands on) read from its branch where it changes a row. The Owner's part comes first and names no code; the file and line of every road are in the table at the foot.

Nothing on this page was run on Windows or on the real app. Where it says "probe", the guard's path rule was called by itself on Linux, in a scratch folder, with made-up files; the full hook was not run. Where the code cannot tell, the page says "not known" and what would tell.

## The words

- **Low**: the lowest trust level Windows gives a program. A program at Low cannot write a file that does not carry the Low label, whatever it is told to do. It can still read most files the Owner can read, unless a folder is shut to it. It can still use the network.
- **The Owner's own level**: the level the app and the engine run at. A program at this level can do whatever the Owner's Windows account can do. On the Owner's computer today the app runs as administrator, one level higher still (known issues).
- **A wall** is something Windows or the app enforces, whatever the Agent writes: Low; a folder shut to Low; the dead-end proxy that closes every connection of a Plugin; the box a Plugin's page runs in; a door that refuses a caller below the Owner's own level.
- **A net** is Joyfillia's reading of what the Agent asked for: the guard's rules on command lines and tool calls. It catches what it recognises. A spelling it does not recognise walks round it. A rule that refuses a tool by its name cannot be spelled round, but it is still a net: it works only while the guard's hook runs and reads the call.
- **Nothing**: neither a wall nor a net stands on that road for that place.

The four places in every row:

- **(a)** Joyfillia's own files (the data folder: the store, the guard's code, the Vault, settings, the switch that turns Low off) and every other Agent's home inside it.
- **(b)** The Owner's own files outside the Workspace the work is in, other Workspaces included.
- **(c)** Keys and logins: those in the data folder and the Vault, and the Owner's own outside it (his home's key folders, other programs' sign-ins).
- **(d)** The network.

## Part 1. The roads

Found by reading every tool the engine offers (wave 24 lists each with what it opens), the guard's hooks, the app's own doors, the Plugin box and the engine's start. Numbered; the foot table uses the same numbers.

1. A command in the terminal, Agent on a key, on Windows, Low on.
2. The same command where Low is not on: the switch file is in the data folder, or the computer is not Windows.
3. An Agent on the plan: its program's own commands and file changes.
4. Text typed into a program the terminal already started.
5. The file tools that read: read a file, search files.
6. The file tools that write: write a file, patch a file.
7. The tools that run code or drive the computer: run code, a browser script, the browser's debugging calls, using the mouse and keys.
8. The browser's other tools, and a saved login typed into a page.
9. Web search and reading a web page.
10. The preview pane beside a Session.
11. Speech, picture and video tools (making speech, looking at a picture or a video, making a picture or a video).
12. A Helper an Agent starts (delegation to a child).
13. A Task: its own program, and the board's tools.
14. A Loop's run, and making or changing a Loop.
15. Memory and past conversations.
16. Skills: reading one, writing one, running a skill's script.
17. A message sent out: Mail, the chat tools, another agent service, publishing a copy, a live link.
18. A file named in an Agent's answer.
19. Connector tools, their programs, and adding a Connector.
20. A Plugin's page in its box.
21. A Plugin's door: its actions, an Agent's use of them, and its account key.
22. The Vault handing over a key or a login.
23. The engine's own programs at start-up, and the folder they stand in.
24. The app's own doors that a page of the app's window can call.
25. The local web doors of the add-on and the engine, on this computer.
26. Hooks of other plugins of the engine's kind.

## Part 2. One row per road

"Who" uses: C (an Agent in a conversation), T (in a Task), L (in a Loop's run), H (a Helper), P (a Plugin), G (a page of the app's window), O (the Owner's press). "Level today" is on `main` and is read from the code, not measured.

| # | Road | Who | Level today, and how known | (a) Joyfillia's files, other homes | (b) Owner's files outside | (c) Keys and logins | (d) Network | What it costs when the net is walked round |
|---|---|---|---|---|---|---|---|---|
| 1 | Terminal, key, Windows, Low on | C T L H | **Low**. The guard rewrites every terminal command to start through Joyfillia's launcher at Low, and runs nothing until the data folder is shut to Low | **Wall**: the data folder is shut to Low for reading and writing, checked before each command; net on top | Writing: **wall** (only Workspace folders carry the Low label). Reading: **nothing**. Another Workspace: **net** only, every Workspace has the same label | In the data folder and the Vault: **wall**. The Owner's own outside it: **nothing** (Low reads them) | **Nothing** as a wall. **Net**: a recognised send asks; a fetch is not a send | Another Workspace's notes or files changed, or something sent out, with no card. Joyfillia's files stay shut |
| 2 | Terminal where Low is not on | C T L H | **The Owner's own**. Low starts only on Windows and only while the switch file is absent | **Net** | **Net** (the hold asks before a write outside) | **Net** | **Net**, as row 1 | Everything the Owner can do: the store, every key, the guard's own code |
| 3 | An Agent on the plan | C T | **The Owner's own**, inside the plan program's own lock, set by Joyfillia to write only in its folder and never to ask | Writing: **wall** (the program's lock). Reading: **not known** | Writing: **wall**. Reading: **not known** | **Not known** | **Not known**: Joyfillia's settings for the program say nothing of the network | Read in the code: the program's own commands are not handed to the guard's hook. A test on Windows of a plan turn reading a key file and fetching a page would tell |
| 4 | Text typed into a running program | C T L H | The program's own: **Low** if row 1 started it | **Wall** as row 1 (else **net**) | As row 1 | As row 1 | As row 1 | As row 1 |
| 5 | File tools that read | C T L H | **The Owner's own**: they run inside the engine's own program; only the terminal is moved to Low | **Net**: Joyfillia's files, keys and other homes refused; a search that would walk past a key refused | **Nothing**: reading is allowed | Data folder: **net**. The Owner's own outside it: **nothing** (probe: a read of his home's key file goes) | Not a network road; what is read goes to the model's service | A key file, the store or another Agent's conversations read and put in an answer |
| 6 | File tools that write | C T L H | **The Owner's own**, as row 5. The engine's checkers of a written file are switched off for key Agents, so they start no program | **Net** | **Net** (the hold asks) | **Net** | Not a network road | The switch file written, so Low is off from the next command; a plugin of the engine's kind, or a page plugin of the app, planted to run at the Owner's level at the next start |
| 7 | Code-running tools | C T L H | **The Owner's own** where they run. For an Agent on a key with Low on, they are refused by name | Low on: **net, by name** (cannot be spelled round). Low off: **net** that cannot follow code | Same | Same | Same | With Low off: everything the Owner can do |
| 8 | Browser's other tools; a login typed into a page | C T L H | **The Owner's own**: the browser the engine starts. With Low on, the browser's main tool (row 7) is refused, so no page is opened | **Net** | **Net** | The Vault types a login only into its own site: the Vault's own code (**wall** of the app), but the site is read from the store's row (known issues) | **Nothing** once a page is open | A login typed into a page whose site was changed in the store |
| 9 | Web search, reading a page | C T L H | **The Owner's own** (the engine's program) | A `file:` address: **net** | Same | Same | **Nothing**. Probe: a page address that carries data is not a send, so no card | What the Agent has read leaves inside an address (not in known issues: Report) |
| 10 | The preview pane | C T L H G | The app's main program reads the file at **the Owner's own**; the page shown runs in a preview box with one door (a click opens a link outside) | **Net**: the guard reads the address before the app looks; then the app's own short list of key names (a second net) | **Net**: the app also looks in the Owner's home for a name it does not find | **Net**, twice (the guard; the app's list of key names) | The page shown: **not known**. A page in the preview fetching an outside address would tell | A file of Joyfillia's shown on the Owner's screen; the race in known issues |
| 11 | Speech, picture and video tools | C T L H | **The Owner's own** (the engine's program) | **Net** on each path field. A relative path: **wall** in the engine's main program, which stands in an empty folder shut to writing; not in a Task's program or before the move | **Net** | **Net** | A picture read from a path is sent to the picture service: **nothing**, by design | Joyfillia's files written where the engine stands in the data folder (known issues) |
| 12 | A Helper | C T L | The same as its parent: it runs in the same program, and the guard's hooks and the Low launcher belong to the program (read, not run) | As its parent's road | As its parent's | As its parent's | As its parent's | Pictures handed to a Helper are row 11; a list given as text is in known issues |
| 13 | A Task | T | A separate engine program at **the Owner's own**, standing in the Task's folder with that folder first where it looks for its own code; its terminal still starts at Low (read, not run) | **Net** for its tools. **Nothing** for code planted in its own folder | **Net** | **Net** | As its roads | A program file planted in the Task's folder runs in place of the engine's own (known issues). Nobody watches a Task, so every card is a refusal |
| 14 | A Loop's run; making a Loop | L, C | A run is a conversation inside the engine's main program; its terminal at Low as row 1. Making a Loop: a card | As its roads | As its roads | As its roads | A Loop that delivers outside the Company is a send: **net** | A Loop made with no card would act with nobody watching; nobody watches a run, so every card is a refusal |
| 15 | Memory and past conversations | C T L H | **The Owner's own**. The engine's memory tool and Joyfillia's Brain write only their own places; neither takes a path | The tool's own door (the code takes no path): a **wall** of the engine's and the add-on's code. Another Agent's past conversations: **net** | Not reached | Not reached | Not reached | Words an Agent records are read by other Agents later; this page does not judge that road |
| 16 | Skills | C T L H | **The Owner's own** for reading and writing; a skill's script runs in the terminal (row 1) | Reading a skill's file: **net**. Writing: the engine keeps the write inside the skill's folder (**wall** of the engine's code) and Joyfillia asks first (**net**) | **Net** | **Net**; inside the skills folder some key names are still read (known issues) | As row 1 for a script | A skill written with no card is followed by every later conversation |
| 17 | A message sent out | C T L H | Mail is Joyfillia's own small program, started by the engine at **the Owner's own**; it reads the login from the Vault itself. The chat tools, publishing and the live link run in the engine's program | **Net** | **Net** | Mail's login goes only to the exact hosts the Owner marked: the Vault's own code (**wall** of the app). What is sent is checked for keys (**net**) | **Net**: each is a card; where nobody watches, a refusal | Something sent with no card, or a key inside what is sent in a form the key check does not know |
| 18 | A file named in an answer | C T L H | **The Owner's own**: the engine sends the file with no tool call | **Net**: the guard rewrites the answer before it leaves, judging each file like a read | **Net** | **Net** | The file goes to a chat outside: **net** | Three named gaps (known issues): the flash on the Owner's screen, another plugin's rewrite first, the engine's 30 seconds |
| 19 | Connector tools and programs | C T L H | The Connector's program is started by the engine at **the Owner's own**. Its calls meet the guard as a tool it has no line for | **Net** on the call's text (wave 24: every string held unless it is shown to be text). **Nothing** on what the program itself opens | **Net** on the call; **nothing** on the program | **Net** on the call; **nothing** on the program | What each Connector may do is the Owner's choice per app (**net**); the program's own reach: **nothing** | Whatever the Connector's program can do at the Owner's level. Adding a Connector is refused by name |
| 20 | A Plugin's page | P, O | The app's boxed page: no doors of the app, its own storage in memory only | **Wall** (the box). The kit's file calls need the Owner's own press | **Wall**, with a gap: a file the Owner himself picks, drops or pastes | **Wall** | **Wall**: every connection goes to a proxy that closes it; one gap, a name lookup made by the browser's calling feature | A name lookup carries a little data out (known issues) |
| 21 | A Plugin's door | P, C T L | The add-on's door inside the engine's program, **the Owner's own**; the box speaks with a door key kept in the data folder | **Net**: each action judged; a read-only Agent gets only what changes nothing | **Net** | The door key is a key file: **net** for file tools, **wall** at Low. An account key goes only to its one host (the Vault's code, **wall**) | **Wall** (row 20's proxy) | A read of the door key would let a program speak as any Plugin |
| 22 | The Vault handing over | C T L H, P, Mail | The engine's program at **the Owner's own** reads the Vault's files, which Windows protects for the Owner's account | **Wall**: the Vault's folder is shut to Low and its values are protected by Windows | Not reached | Where each value may go is the Vault's own code (**wall**), except a page field's site and which Workspaces a key is for, read from the store's rows (known issues) | A command's key goes to whatever the command sends: **net** | A key handed to a command and sent out by it in a form the send rules do not know |
| 23 | The engine's start; where it stands | None (the app starts it) | **The Owner's own** (higher on this computer: the app runs as administrator) | **Wall**: the main program moves to a new empty folder shut to writing and stops looking for code in the data folder. Before the move: **net** | Not reached | Not reached | Not reached | Program files planted at the data folder's top before the start are loaded before the move (known issues) |
| 24 | The app's own doors | G | The app's main program at **the Owner's own**. Only pages of the app's window can call them: Joyfillia's screens and the engine app's page plugins; a Plugin's box page and a preview page cannot | Reading and writing any file the Owner can: **nothing** but a short list of key names and the door key | **Nothing** | A short list of key names: **net** | The app's own reach | A page plugin planted in the data folder runs in the app's window with every one of these doors; planting it is rows 1, 2 and 6 |
| 25 | Local web doors | Any program on this computer | Joyfillia's routes and the engine's local web app refuse a caller below the Owner's own level, on Windows; one whose level cannot be read (the app above Medium) passes only with the key the running engine made, kept in the Vault's folder (brief 254); the screen's debugging port is closed unless a development run asks | **Not a wall while the app's screen is open to Low** (brief 252): a Low program can make the app's screen call the engine for it. At the door, a Low program the engine can read is refused, with the key or without. One it cannot read (it shuts its own process to reading, or the process that opened the connection has ended) is judged as the app is: told the key's id and let in with the key, so for it the key's secrecy is the whole wall; it can also make the engine make its key, and the Vault's folder, when it chooses (review 266). A Low program listening on the engine's port number at another address before the engine makes its key makes the engine keep none: the door fails closed, and the app above Medium is turned off (review 266); one that starts listening after it does not stop a running app that holds the key, and an app started then is refused the key by the helper (review 271). Above Medium the app's screen now reaches, with the key, every socket of the engine but the main one: the voice, plugin, terminal, console and display sockets; so a window a Low program drives reaches them too (known issues, brief 252, the window opened from Low) (review 271). The door's key buys only this: Joyfillia works above Medium as it does at Medium; it adds no wall, and another program at the Owner's own level can read it (brief 254). Not on other systems | Same | Same | Not a network road | With Low off, or on another system, a program could call the doors as the app does |
| 26 | Other plugins' hooks | Whoever installs one | **The Owner's own**, inside the engine's program | Plugins and their settings live in the data folder: **wall** at Low, **net** for file tools | Nothing of theirs is judged | Nothing of theirs is judged | Nothing of theirs is judged | A hook after the guard's can change a call after it was judged, and the first rewrite of an answer wins (known issues) |

## Part 3. The named holes

Every way past that `docs/process/known-issues.md` lists, one line each, with the road, wall or net, whether Low on that road would close it with no rule, and its owner. The owner is the orchestrator unless known issues names another. Where known issues says a later brief closes it, that is written too; this page did not check closures except where it says "probe".

### What the wall for workers does not see; the wall's card

1. A change undone in the same call; ignored files, tags, stashes; anything outside the folder and its copies; a write into a sibling's copy while its call runs. Road 1. Net. Low: no, every copy carries the Low label. Owner: orchestrator.
2. The reader lets through three commands of the folder-history program that switch or point a copy elsewhere (named in known issues). Road 1. Net. Low: no, same reason. Orchestrator.
3. A background program a worker left running writes after its call. Road 1. Net. Low: no. Orchestrator.
4. The wall can be pointed at another history (its history folder replaced by a file). Road 1. Net. Low: no, it is inside the Workspace. Orchestrator.

### Older entries, 22 to 24 November

5. A Helper on the plan would act as its parent (none can run there today). Roads 3 and 12. Net. Low: no, the plan does not run at Low. Orchestrator.
6. An Agent's script writes Joyfillia's store (written before Low was built). Roads 1 and 2. Wall since Low. Low: yes on Windows with Low on; no on road 2. Orchestrator.
7. An Agent adds a Connector or a schedule by itself. Roads 19 and 14. Net, by name: the code now refuses the first and cards the second. Low: no, both run in the engine's program. Orchestrator.
8. Instruction files in a folder are read by the engine and nothing guards them. Roads 1 and 6. Nothing. Low: no, the Workspace carries the Low label. Orchestrator.
9. Work never saved lost: a file overwritten or emptied, or one of three commands of the folder-history program that throw changes away; a delete of the whole disk outside any Workspace gets no card. Road 1. Net. Low: partly: outside Workspaces and the data folder a Low program cannot write; inside a Workspace it can. Orchestrator.
10. A Session on its own copy is no longer held after its conversation is compressed. Roads 1 and 6. Net. Low: no. Orchestrator.
11. A file that is not text deleted by a spelling the guard does not read has no kept version. Road 1. Net. Low: partly, as line 9. Orchestrator.
12. Bringing back an earlier version of a note counts as the Owner's own hand. The Versions screen. Net. Low: no. Orchestrator.
13. A file over 50 MB, or one the folder's history ignores, deleted by a command: no card, no copy. Road 1. Net. Low: partly, as line 9. Owner: `history.py`.
14. A Plugin's page sends data out inside a name lookup made by the browser's calling feature. Road 20. Wall with a gap. Low: no, the box is not an Agent's program. Owner: the box.
15. A connected app's server answers with a redirect the engine follows; a name resolves to a private address after the check. Road 19. Net. Low: no, the engine's program and the network. Owner: `apps.py`.
16. A Task's turn with the store locked: the before-turn hook took 41 s, the turn ran, every hook skipped for a minute. Every road of a Task. Net failing open. Low: partly, the terminal still starts at Low; the Budget pause does not hold. Owner: `guard.py`; known issues says brief 183 closes it.
17. In a standing conversation the file tools write into Joyfillia's own folders in a home. Road 6. Net. Low: no, file tools are not at Low. Orchestrator; brief 183 closes it, says known issues.
18. The Vault folder's rule reads text: with Low off or in a plan run, `cd` and a relative name, a wildcard or a built path reach it; a junction swapped between check and use. Roads 2 and 3. Wall where Low is on, net elsewhere. Low: yes, known issues says the label is the wall. Orchestrator.
19. The online service's `sync` source is the same for every account: another person's Plugin can update the first account's. Road 21. Net. Low: no, not an Agent's program. Orchestrator, before the real service is switched on.
20. A junction inside a Workspace leads an Agent out of it unasked. Road 1. Net. Low: partly: a target outside every Workspace cannot be written at Low; one in another Workspace can. Orchestrator; brief 173 since merged.
21. A Plugin's page reads a file through its own file input, past its file reach; a folder input gives every file of the folder picked. Road 20. Wall with a gap (only what the Owner himself picks). Low: no. Owner: the box.
22. An `api_key` in an Agent's settings ranks above the Vault for the engine. Road 22. Net (Move refuses). Low: no. Orchestrator.
23. An Agent removes its own limits by overwriting the store. Roads 6 and 1. Net for file tools; wall for the terminal at Low. Low: partly, the terminal yes, the file tools no. Orchestrator; brief 183.
24. Move does not look at `delegation`, `fallback_model` or `fallback_providers` for an `api_key`. Road 22. Net. Low: no. Orchestrator.
25. With Low off, or off Windows, a command still gets the email key from its environment. Road 2. Nothing. Low: yes. Orchestrator.
26. The record of logins handed to Mail is read by nobody, and an Agent could change it until brief 183. Roads 17 and 22. Net. Low: partly, the terminal yes, the file tools no. Owner: `vault.py`.
27. Three hand-overs are not counted; a page field's site is read from the store's row. Roads 22 and 8. Net. Low: partly, as line 26. Owner: `vault.py`.
28. A secret that is not a Vault value, written in another form, goes into a cloud package (nothing calls it yet). Road 17. Net. Low: no. Orchestrator.
29. The Vault's match misses some forms; one bit per package leaks to whoever planted guesses; code already in the add-on's program can call the Vault anyway. Road 22. Net. Low: no, the engine's program is not at Low. Owner: `vault.py`.
30. Before pairing anyone can write to the phone robot (only half built). Not on `main` as a road. Net. Low: no. Orchestrator.
31. Nothing behind `cmd //c` was read. Road 1. Net. Low: partly, as line 9. Orchestrator; brief 184 since merged.
32. A non-Member writes another Workspace's note or skill from a standing conversation; the Library records a skill's hash after it lands. Roads 1 and 6. Net: refused where the place is written whole (brief 196), filled in by the line or reached by a link the line makes (brief 367). Still going: a single file written to a place of which nothing can be told and whose rest names no note, skill, instruction file or Workspace (`read W < f; cp a.txt "$W/orders.txt"`); a writer or a code road the reader does not know. Low: no, every Workspace has the same label. Orchestrator; briefs 196, 197 and 367.
33. A Plugin with no file reach opened the system's file windows; printing with no press; the Plugin check usable by a read-only Agent, a Task or a Loop; "Copy to change it" writing outside. Roads 20 and 21. Wall with gaps, and net. Low: no. Orchestrator; brief 198.

### The guard outside a Workspace: what step 2 closes (review 202)

**Since `VERSION` 190 (1 January 2027, brief 367):** rows 34 to 38 and 40 are held, as far as known issues' "what is still open" says; 39 and 42 stay a net by nature; 43 and 44 stay by the Owner's list of ordinary work.

Each is road 1 (and road 11 for a home written `~name`), a net, owner the orchestrator ("step 2", the one reader). Low: no for each: what they reach is a Workspace's note, and every Workspace carries the Low label.

34. A wrapper's own folder option (eight wrappers, named in known issues), and a file search that runs a command on what it finds.
35. A home written `~name` or `~-`.
36. Variables. Closed by brief 367: one set or built in the line, `HOME` set in it, a backslash inside a word, `$'…'`. One that cannot be told asks where its told start or what follows it may be a Workspace's, or where more than one file is written or anything is taken away; else line 32's gap. What cmd and PowerShell fill in (`%W%`, `$env:W`) is not followed: such a name cannot be told.
37. The folder a line stands in: a `cd` that fails, in brackets, in a pipe, undone, `Push-Location`.
38. The home set again in the line (`HOME=…`, `$home`, `${env:USERPROFILE}` and others).
39. More writers not on the list (unpackers, formatters, database dumps, build tools, `Out-File -FilePath:`, cmd's caret inside a word).
40. A program's text fed by a heredoc or a redirect.
41. The copy rule reads no Mission state.
42. A program put before the command that is on neither list.
43. The standing folder or the home named alone in code.
44. An archive or a patch unpacked in the very folder a conversation stands in, when that folder holds a Workspace.

### The guard's store after brief 183; the guard's reviews of 26 November

45. The file tools and the Connector tools do not run at Low; the path rule is all that stands before the store and the key files. Roads 5, 6 and 19. Net. Low: this is the question itself: yes, if they ran at Low (Part 4). Orchestrator.
46. An Agent on the plan does not run at Low; its program's lock holds instead. Road 3. Wall (the program's). Low: not used there. Orchestrator.
47. A key file under another name, moved into an Agent's home with its own label, can still be read at Low. Road 1. A gap in the wall. Low: no, it is Low's own gap. Orchestrator.
48. Mission and Loop Budgets do not add model calls held in memory while the store was away. Every road. Net. Low: no. Orchestrator.
49. A data folder that is itself a link holds every Agent for good. Not a way past: it fails shut. Owner: the guard.
50. The speech tool writes onto Joyfillia's files with a relative output path. Road 11. Net, and since brief 223 a wall in the engine's main program (it stands in an empty shut folder). Low: no, the engine's program. Orchestrator; brief 220 is on wave 24.
51. A wrapping program on no list, or any unknown program, carries a copy or a send past the reader. Road 1. Net. Low: partly: a copy into the data folder or outside every Workspace is refused by Low; a send is not. Orchestrator.
52. One reader for both lines is not built: a bare `cd` inside a wrapper's quoted command; three home spellings; a removal of the folder it stands in written as code; eight more wrappers and shell words named in known issues. Road 1. Net. Low: no, a Workspace's note. Orchestrator.
53. Inside the skills folder a key file with a longer name is read; a key named like a script; a program-text runner's cache option writes into any folder. Roads 5, 16 and 1. Net. Low: partly: the write elsewhere is refused at Low; the read by a file tool is not. Orchestrator.
54. A file named in an answer: one long pattern match the 2-second limit cannot interrupt; the flash on the Owner's screen; another plugin's rewrite first; a guard that never starts. Road 18. Net. Low: no, the engine's program sends it. Owners: the orchestrator (the flash), `plugin_shelf.py` (another plugin), `guard.py` (the engine's 30 seconds).
55. The door key is a key file; until the file tools run at Low, the path rule is all that stands before it. Road 21. Net for file tools, wall at Low. Low: partly, the terminal yes, the file tools no. Owner: the guard. (Known issues adds that the guard refused its read on every road tried on 26 November.)
56. Which Workspaces a key is chosen for is a row of the store. Roads 22 and 21. Net, and the wall at Low for the terminal. Low: partly, as line 55. Owners: `vault.py` and the guard.
57. A link or junction inside the Vault's folder made from below the Owner's level (for Windows to show). Road 22. Wall, not proved. Low: not known; a Windows test from a Low program would tell. Owner: `vault.py`.

### On `main` since wave 19

Owner for each: brief 219's last send-back, then a brief of its own, as known issues says; until then the orchestrator. Briefs 219 and 230 are merged; 228, 229 and 232 are on wave 24.

58. A move that does not happen is believed (`sh -c 'cd /tmp'`, `env cd`, `cd /no/such/place`, then a key file by a bare name). Road 1. Net. Low: yes on Windows: every key file the launcher knows in the data folder and in every home is shut to Low. Probe on `main`: refused.
59. A path whose first part is only blanks, then `..`. Roads 5 and 6. Net. Low: no, the file tools are not at Low. Probe on `main`: refused; known issues says open until 228. The orchestrator to read it again on Windows.
60. `file:` then a climb. Roads 5 and 6. Net. Low: no. Probe on `main`: refused; known issues says brief 229.
61. A list given as text (`delegate_task` with its tasks as a string naming another Agent's picture). Roads 12 and 11. Net. Low: no, pictures are read by the engine's program. Probe on `main`: refused; known issues says 229.
62. A `#` comment moves a copy's target onto a Workspace's note. Road 1. Net. Low: no, a Workspace's note. Brief 230 merged.
63. A move the reader cannot place, then a bare name (`X=…; cd $X`, a `for` loop, `cd $(…)`, `CDPATH`, `trap`). Road 1. Net. Low: yes for key files in the data folder, on Windows. Probe on `main`: refused. Brief 230 merged.
64. A skill written with no card where nobody watches (its operations given as text). Road 16. Net. Low: no, the engine's program writes it. Brief 229, then 232 (wave 24).
65. Folder-history settings handed by the environment run `rm -rf` through an alias. Road 1. Net. Low: partly: the data folder cannot be written at Low; a Workspace can. Probe on `main`: refused.

### Where the engine's programs stand (brief 223)

66. A Task's tools run in a third program standing in the Task's folder, that folder first where it looks for code: a planted file runs in place of the engine's. Road 13. Nothing. Low: no, that program runs at the Owner's own level. Orchestrator; its own brief, approach first.
67. The guard does not know the two temp folders (the gateway's and the app's client's): changing their permissions or removing them goes. Roads 1 and 23. A wall with a door left on the latch. Low: yes with Low on: a Low program cannot change a folder above its level; with Low off the deny entry is a speed bump (known issues). Orchestrator.
68. Nothing tells the Owner when the move failed. Road 23. Not a way past; a warning missing. Orchestrator.
69. The start-up gap: 6 of 9 standard names planted in the data folder were loaded before the move. Road 23. Net (the guard holds a new program file at the data folder's top). Low: yes for the terminal (the data folder cannot be written at Low); no for the file tools. Owner: the guard.

### Wave 23 and after

70. Not on `main`: the join of 219 and 230 let go a share of this computer, a long-path prefix and a network place in double quotes; sent back. Road 1. Net. Low: partly: a share of this computer leads to the Owner's own files, which Low cannot write unless labelled. Orchestrator.
71. A plugin's hook after the guard's changes a call after it was judged. Road 26. Nothing: a wall needs the engine's private list of hooks. Low: no, hooks run in the engine's program. Orchestrator.
72. A tool with no schema that reads JSON text itself (a Connector): judged as given. Road 19. Net. Low: no today; partly if its program ran at Low (Part 4). Orchestrator.
73. The preview pane's race: a file removed between the guard's look and the app's falls back to the attachments folder. Road 10. Net. Low: no, the app reads at the Owner's own level. Orchestrator; a brief for the app's side.
74. A key file read through a name the guard cannot fill (`cat "$p/.env"` from the folder of homes). Road 1. Net. Low: yes on Windows: the launcher shuts every home's `.env` to Low reads. Probe: goes on `main`; refused on wave 24's branch (why was not looked into; brief 234 is parked). Orchestrator.
75. There is no filtering proxy: a Plugin that names a host reaches nothing, while the screens still say it "talks to" one. Road 20. Wall (the dead end); the hole is in the screens' words. Low: not used there. Orchestrator.
76. "Send diagnostics" uploads logs, settings and up to four files to the engine maker's server on the Owner's two presses. Road 24. Nothing but his presses. Low: no, the app's own program. Orchestrator.
77. The app runs as administrator on this computer; `safe.directory` set to everything would switch off a guard against a planted history. Roads 23 and 1. Not a way past today. Low: the commands still start at Low. Orchestrator.
78. On a system whose file names ignore case, the hold's spelling check is not proved (no such build exists). Road 1. Net. Low: no, there is no Low there. Orchestrator.

### The Chief of Staff in a Workspace's folder (brief 251)

79. A planted instruction that the Chief of Staff reads (a mail, a page, a chat message), in a Session the Owner opened in a Workspace, changes that Workspace's ordinary files with no card, as it can for every Member. Notes are refused, skills, the folder's history, deletes and installs are asked about, and what a tool changes is kept first, so the Owner can put it back. Elsewhere (another Workspace, a conversation that moved into the folder later, a Task, a Loop's run, approvals off) it is refused as before. Roads 1 and 6. Net. Low: no, the Workspace carries the Low label. Owner: `access.py` (`works_in`).

Not counted as ways past (in known issues, but each is a choice, a fault that fails shut, or a process note): a file of secrets deleted cannot be brought back (a choice); two tests that fail on a busy computer (fail shut); cards near a Workspace are many; Move counting a comparison as a hand-over; an account key sent only as one header.

## Part 4. What the Owner's order would change

**(i) One path module.** No row turns from net to wall: it is the net's reading of "is this path inside that folder", written once instead of in nine modules. Holes whose cause is two readings of one path could close with no new rule: 59, 60 (the blank and the `file:` forms), 70 (shares and long-path prefixes), 20 (a junction), 78 (letter case), and the short-name and link cases inside 47 and 57. Whether each closes is not known until the fuzz test of step 3 runs them on Windows against the real file system. Everything that is a reading of a command line (34 to 44, 51, 52, 58, 62, 63, 65, 74) stays: the path module answers where a path leads, not what a command does.

**(ii) The file tools and the Connector tools at Low.** Rows 5, 6 and 19 turn from net to wall for (a) and for keys in the data folder (c), because the data folder is already shut to Low; row 6 turns to wall for writes outside the Workspace (b), because Low cannot write a file without its label. Holes that would close with no rule: 17, 23 and 26 (the file tools half), 45, 55, 56, 59, 60, and the file-tool half of 53 and 69. The write that plants a plugin of the engine's kind or a page plugin of the app (rows 6 and 24) would be refused by Windows. What stays, and why:

- Reading the Owner's own files and keys outside the data folder (rows 1, 5, 19 (b) and (c)): Low reads them.
- The network (column (d) everywhere but row 20): Low does not touch it.
- Between Workspaces (32, 34 to 44, 52, 62): every Workspace carries the same label.
- Roads that are not file tools: speech and pictures (11), a file named in an answer (18), the preview pane (10), a Task's own program (66), other plugins' hooks (71). Each runs in a program at the Owner's own level.
- Not known: how the file tools would run at Low. Today they run inside the engine's own program, which cannot be at Low; the brief's approach would tell (a Low program per call, or the file tools handed to the launcher).
- Not known, and a cost to weigh: Joyfillia's Mail program reads its login from the Vault itself, and the Vault's folder is shut to Low. At Low it would not sign in, unless the hand-over moves out of Mail's program. The same is true of any Connector that keeps its sign-in in the data folder.

**(iii) One reader.** No row turns to a wall: it is still the net. It makes the two readings of a command line (the hold on a Workspace's folder, and Joyfillia's own places) one, so a line both read the same way. Holes that could close with no new rule: 34 to 44, 51 and 52, which known issues already files under "step 2", and 2 if the same reader judges the folder-history program. What stays: a program it does not know (51, half), code inside a script or a program's text that builds its path or its address at run time, and a fetch that carries data in its address (Report). A reader can only ask about those; it cannot see them.

## Where each road is in the code

Paths and lines on `main` unless "w24" (the branch `origin/verify/wave-24`). The engine's files are read only; their paths are the files' own names.

| # | Where | What the lines show |
|---|---|---|
| 1 | `joybot-engine/addon/joybot/guard.py:1288-1332`; `low.py:101-103`, `:425-444`, `:489-495`, `:308-314` | Only `terminal` is rewritten to the Low launcher; Low only on Windows with `joybot-low-off` absent; the data folder shut to Low reads before a command runs; only a Workspace gets the Low label |
| 1 | `outside.py:4-5`, `:51-58`, `:514-547` | The send rules call themselves "not a wall"; a GET is not a sending method |
| 2 | `low.py:101-103`; `guard.py:1209-1225` | Low off: a command naming the data folder waits for the Owner (net) |
| 3 | `plan.py:259-261`, `:527`, `:531-551`, `:560`; `agent/codex_runtime.py:267-288` | Writable roots empty, approvals never, the program's browser and computer use off, its Windows lock; its commands come back as events |
| 4 | `own_places.py:1012-1014`; `outside.py:521-526` | Typed text with `write`/`submit` judged as a command |
| 5 | `own_places.py:1027-1043`; `tools/file_tools.py` (`read_file`, `search_files`) | Reads refused by kind; a search over a home refused; a key below a search refused |
| 6 | `own_places.py:1024-1026`; `guard.py:1247-1282`, `:1538-1539` | Writes judged by the path rule; the engine's checkers of a written file switched off for key Agents |
| 7 | `low.py:36`; `guard.py:1535-1537` | `execute_code`, `browser_exec`, `browser_cdp`, `computer_use` refused for a key Agent while Low is on |
| 8 | `tools/browser_vault_tool.py:738`; `vault.py:1357-1382` | The Vault types a saved login into a page only for its site |
| 9 | `guard.py:882`; `outside.py:514-547` | `web_search`, `web_extract` count as readers; no send for a fetch |
| 10 | `tools/preview_tool.py:73`, `tools/open_preview_tool.py:34`; `own_places.py:1071-1081` (w24: `tool_lines.py` `desktop_preview`); `apps/desktop/electron/main.ts:16109-16190`; `hardening.ts:300-355`, `:474-484`; `preview-guest-throttle.ts:76-94`; `preview-guest-preload.ts:7-30` | The guard reads the address; the app reads the file at its own level with a short list of key names and a fallback to the Owner's home and attachments; the preview page gets a click hand-off only |
| 11 | `own_places.py:147-153`, `:1044-1053`; `tools/tts_tool.py:360-390`; `stand.py:188-193` | Path fields judged; the engine writes a relative speech path from where it stands; the gateway moves into a new folder |
| 12 | `tools/delegate_tool.py:377`, `:566`; `guard.py:2276-2290` | A Helper runs in the same program; hooks and the Low middleware are registered for the program |
| 13 | `agent/managed_worker.py:1-6`, `:349-351`; `stand.py:13-14` | A Task's tools run in a separate program that registers the hooks; only the gateway moves |
| 14 | `cron/scheduler.py:2487`; `guard.py:838-850`, `:1606-1612`; `loops.py:137-146`; `outside.py:544-548` | A Loop's run is a conversation in the gateway; unwatched cards are refusals; making a Loop is carded; delivery outside is a send |
| 15 | `tools/memory_tool.py:39-40`, `:222`; `joybot-engine/addon/joybot/__init__.py:609-616`; `own_places.py:1022-1023` | Memory writes its fixed folder; the Brain is the add-on's provider; another Agent's conversations refused |
| 16 | `own_places.py:1054-1057`; `actions.py:1019`, `:1028-1033`; w24 `tool_lines.py` `skill_manage` | A skill's file read judged; a skill's write asks; the engine holds the write inside the skill's folder |
| 17 | `mail_server.py:1-30`, `:310-319`; `vault.py:1383-1463`; `outside.py:447-453`, `:530-547`; `apps.py:64` | Mail's own program reads the Vault for exact hosts; chat tools and Connectors are sends |
| 18 | `guard.py:2055-2073`; `sent_files.py:1-10`, `:200-222`; `hermes_cli/plugins.py:113`; `agent/turn_finalizer.py:542` | The guard's rewrite of the answer; the first rewrite of any plugin wins |
| 19 | `tools/mcp_tool_transport.py:382-414`; `outside.py:536-539`; `apps.py:64`; `own_places.py:1071-1081`; w24 `own_places.py:1446` (`_unknown_held`) | Connector programs start from the engine at its level; calls judged as a tool with no line |
| 20 | `apps/desktop/electron/joyfillia-plugin-box.ts:1-29`, `:1125-1160`, `:1295-1341` | The box's rules, the dead-end proxy, the page's settings overwritten (no preload, sandbox) |
| 21 | `plugin_door.py:53-57`, `:1048`, `:1222`; `guard.py:1642-1690`; `hardening.ts:287-298` | The door key file; the door's judge; the app refuses to read the door key |
| 22 | `vault.py:439`, `:1302-1356`, `:1492-1568`, `:1569`; `guard.py:1158-1163` | The Vault's own refusal for its folder; each hand-over; the match |
| 23 | `stand.py:1-14`, `:138-152`, `:188-193`, `:230`; `__init__.py:597-617` | The move into a new folder, the data folder taken off the import path, the two roads that start it |
| 24 | `apps/desktop/electron/main.ts:16109`, `:16151`, `:16199`; `fs-ipc.ts:63-300`; `hardening.ts:300-355`; `apps/desktop/src/contrib/runtime-loader.ts:1-28` | Read and write doors for any path but a short list; page plugins from the data folder run with full authority |
| 25 | `joybot-engine/addon/joybot/dashboard/plugin_api.py:203-327`; `low.py:623`; `vault.py:590` (`keep_door_key`); `door.py`; `system.py:499-590` | Every route and socket refuses a caller below Medium, on Windows only; an unreadable caller passes with the running engine's key |
| 26 | `hermes_cli/plugins.py:113-114`, `:994`, `:1180`; `guard.py:2276-2290` | Every plugin's `pre_tool_call` runs; the first answer rewrite wins; the guard registers once |
