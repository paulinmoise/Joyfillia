# Joyfillia: the features

Status: approved by the Owner as the final list on 19 November 2026 ("yes I approve"). The order of the stages is approved. A feature is added or removed only by a ruling in the [ledger](../decisions/ledger.md).

Every feature of Joyfillia, by area. Each has a status and the stage it belongs to. The stages are in the [roadmap](../plan/roadmap.md); limits and prices are in [Free and Pro](free-and-pro.md); the words are in the [glossary](../GLOSSARY.md).

**How to read the Status column**

| Status | Meaning |
|---|---|
| **Built** | Works in the app today and was run on the real app |
| **In the engine** | The engine Joyfillia is built on can already do it. Joyfillia's screens do not show it yet, and it has not been checked there |
| **To build** | New work on the computer |
| **Online** | Needs Joyfillia's online service |
| **After release** | Comes after the first public release, with the reason |

The number after a status is the stage.

## 1. Workspaces and Sessions

| Feature | Status |
|---|---|
| A Workspace is a folder on the computer, with a name, an icon and a default AI account. A rail of Workspaces to switch between | To build, on the Workspace register that exists (1) |
| Sessions: several conversations in one Workspace, each with its own terminal. Each shows New, Working, Needs you or Ready. Rename, reorder, close. Closed ones are kept to read. All come back after a restart | In the engine, to be shown (1) |
| Type while the Agent works: a queue you can reorder, pause or send | To build (1) |
| Quick actions: one search over every command (Ctrl+K) | In the engine (1) |
| Commands typed with `/`: Joyfillia's own and the vendor program's | In the engine, to be extended (1, 2) |
| Long conversations summarise themselves; a "short answer first" mode that folds the full answer away | In the engine (summarising); To build (short answer) (1) |
| On each reply: reply to it, copy it, read it aloud; the time and tokens of the turn; a dial for how full the conversation is | In the engine, to be extended (1) |
| Extra folders for one conversation, each "Can edit" or "Read only"; folders pinned to a Workspace; places an Agent never changes | To build (1). Today folder limits are rules, not barriers |
| How much an Agent asks: change freely, ask first, or read only | To build, on Approval (1) |
| A banner and a sound when an Agent finishes or needs the Owner | In the engine (1) |
| Saved prompts | Built (4); rename and delete: brief 371 |
| "Show the exact instruction" on a guided Session | Built (4) |
| Memory in use, and a report to copy when something breaks | To build (7) |

## 2. AI accounts

| Feature | Status |
|---|---|
| A Claude or ChatGPT plan, through the vendor's own program (Claude Code, Codex) | To build (2). A hand-off of one Task to Claude Code is built and has not been started on the real app. Four checks come first: see the [roadmap](../plan/roadmap.md) |
| The other vendor programs: Gemini, Cursor, GitHub Copilot, Grok, OpenCode, Pi, Antigravity. Each installed for the person with one click | To build, one at a time (2) |
| A switch for each vendor program, to turn it off for everyone if its vendor says no | To build (2) |
| Keys and providers: Anthropic, OpenAI, Gemini, OpenRouter, DeepSeek, GLM and others; a custom provider; models on the computer (Ollama, LM Studio) | Built (keys, through OpenRouter); In the engine (the rest) (2) |
| One page for every AI account: how it connects, what it costs, whether it works; a default per Workspace | To build (2) |
| A model picker with search and pinned favourites; effort from low to highest | In the engine, to be extended (2) |
| Work on a plan is shown as "on your plan", stays outside the Budgets, and has a limit in runs per day | Built, proved by tests only |
| Joyfillia's own hosted models, paid with credits, for a person with no plan and no key; a small starter credit for a new account | Online (7) |

## 3. Tools beside the conversation

| Feature | Status |
|---|---|
| Preview: a browser with tabs; the sizes of a desktop, a tablet and a phone; a screenshot into the conversation (whole page, what is in view, an area, drawn on); pick an element to ask about | In the engine (a preview and a browser tool), to be extended (1) |
| Files: browse, search, filter, star; read and edit notes with earlier versions kept; "suggest to the Agent"; a code editor; changes appear as the Agent writes; add a file to the conversation | In the engine (an editor), to be extended (1) |
| Terminal: the Agent's own, more in tabs, all in a grid, one on its own copy of the folder, a vendor program started in it; it rests when idle | In the engine, to be shown (1) |
| Tabs in each tool, full screen, tabs that sleep to save memory | To build (1) |
| An Agent browses for the Owner. It always asks before paying, signing in, sending, deleting or giving personal details. Sites always allowed, sites blocked, uploads, and a list of what it did unasked | To build, on Approval (5) |
| A board that shows every preview tab side by side, at three sizes | To build (6) |
| Comments pinned on a page and sent to the Agent in one go, each with a picture of its spot | To build (6) |

## 4. JoyBot: the staff, and teams

| Feature | Status |
|---|---|
| The standing staff: named Agents with a role, a character, a model, tools and permissions; hiring; Teams; the Chief of Staff | Built |
| A Mission with a Boss, a Plan, Tasks, a Review by an Agent that did not do the work, then Accept or Send back; Stop | Built |
| The proof workflow (a sourced market report with a one-page plan), run on two models, with quality and cost written down | Not run yet (3) |
| A Session becomes a Boss: the Owner asks for workers in his own words, and each works side by side | To build, on Missions (3) |
| Workers' reports: the Boss acts on them itself ("autopilot", with a cap per hour), or they wait for the Owner's click | To build (3) |
| A worker's own vendor program, account, model and effort; a switch for whether it reports; workers are kept when their Boss steps down | To build (3) |
| Each worker in its own copy of the folder; merged back one at a time; a clash stops and asks; unmerged work is never thrown away unasked | In the engine (copies); To build (the rest) (3) |
| A Session on its own copy of the folder, to try something without risk | In the engine, to be shown (3) |
| Saving and sharing work in plain words: what changed, Commit, Pull, Merge, Push, a pull request, "commit, merge and close all" | To build (3) |
| A run that fails or stalls is reported to the Chief of Staff, which tries again or says what only the Owner can fix | To build (3) |
| A Budget for one Mission | To build (3) |
| Helpers: temporary assistants of one Agent | Built |
| Rooms: the Owner and up to six Agents talking together | Built |
| Schedules | Built |
| Loops: work that repeats, with a calendar, quiet runs on a model of their own, and Pause | To build (5) |

## 5. Memory and planning

| Feature | Status |
|---|---|
| The Brain: Company memory, Workspace memory and Private notes. Each Memory carries its source, its date and who recorded it. The Owner corrects and deletes. Members and Readers | Built |
| A Brain about the Owner himself: preferences, goals, decisions | Built (it is in Company memory) |
| The Brain as readable linked notes in the Workspace's folder: a front page, mission, goals, how we work, decisions. Other note apps can open them | Built (4) |
| The Brain as a map, and as a list of notes | Built (4) |
| The nightly tidy-up: exact copies merged; near copies and what is company-wide asked about | Built (4) |
| A roadmap board (idea bank, backlog, in progress, testing, done). Cards have a priority and an area. Agents move their own cards. A card is handed to a Session with one click. "Tidy" checks the board against what was really done | To build, on the task board Missions use (3) |

## 6. Control and safety

| Feature | Status |
|---|---|
| Approval before anything is sent outside the Company; the Approvals screen | Built |
| Budgets for the Company per day, and for each Agent | Built |
| Approval before spending, deleting files, the first use of a saved login, and installing software | To build (5) |
| One Inbox: Needs you, For your info, Done | To build (5) |
| The Vault: keys and passwords in Windows' protected storage, handed to a Session by name and never shown to a model; chosen per Workspace; saved logins typed into the page | To build (5) |
| For each connected app: read only, read and write, or everything; ask before it sends or deletes; single actions switched off; a list of what was done | To build (5) |
| A check for keys and passwords before anything is published | To build (7) |

## 7. Connected apps

| Feature | Status |
|---|---|
| Connectors: a set built in, any other added by its address, switched on per conversation, named with `@`, paused in one conversation | In the engine (a catalogue of connectors), to be extended (5) |
| Connectors already set up on the computer in Claude Code or Codex are found and offered | To build (5) |
| Two accounts of the same app, each with its own name and limits | To build (5) |
| An Agent's own email address | Built |
| An Agent controls this computer, each step behind Approval | To build (5) |
| Many hundreds of apps through one broker | Online (7) |
| An Agent's own computer in the cloud | After release (it needs a rented machine for each Agent) |

## 8. Plugins and the Library

| Feature | Status |
|---|---|
| Plugins: small apps in tabs beside the conversation, each shut in a box of its own, with actions an Agent can use. What a plugin may reach is shown before it is installed. The Owner sets what an Agent may do with each | To build (6) |
| An Agent builds a plugin: it asks once, shows a drawing first, builds, checks, and installs with the Owner's yes. Four starting points: simple, talks to one service, own account, paid | To build (6) |
| Copy a plugin to change it; install one from a link to its source | To build (6) |
| A first set of Joyfillia's own: a board, colours, icons, a data table, pictures, QR codes, a timer, a notepad, a timeline | To build, a few at a time (6) |
| A maker charges for a plugin through the maker's own checkout | To build (6) |
| The Library: skills, starter kits and design packs, guided Sessions, prompts; added per Workspace | Built (4); taking a thing off again: brief 370 |
| The store: things made by other people, checked by a person before they appear; a page for each maker; report a plugin | Online (7) |
| Share a plugin with named people; a person's plugins follow them to another computer | Online (7) |
| Makers are paid from the store itself | After release (it needs the store to have buyers first) |

## 9. Sharing, the phone and voice

| Feature | Status |
|---|---|
| Publish a page or a note to a web link; update it; take it down | Online (7) |
| Show something running on the computer through a link for a few hours, with a password | Online (7) |
| Drive a Session and answer an Approval from the phone, through a messaging app | In the engine; After release |
| A phone paired with the app; a phone app | After release |
| Speak instead of typing, turned into text on the computer; replies read aloud | In the engine, not checked; After release |
| A Mac version | After release |

## 10. The online service

All of it is new, and all of it is **Online**, stage 7.

| Part | What it does |
|---|---|
| Account | Sign in with a code sent by email. Optional: the app works without it |
| Free and Pro | The limits and prices in [Free and Pro](free-and-pro.md); a code that unlocks Pro on two computers; payment, receipts, refunds |
| Credits | Joyfillia's hosted models: the monthly sizes, top-up packs, the starter credit, what each model costs per turn |
| Links | Holds published copies and passes live links through |
| Store | The shelf, the queue of things waiting to be checked, makers' pages |
| Sync | A person's plugins on their other computers. Never keys, sign-ins or the Brain |
| Updates | A signed installer and a feed the app updates from |
| Connectors | The broker's sign-ins for connected apps |
| Website | Download, documents, prices |
