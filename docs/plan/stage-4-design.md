# Stage 4, the Brain as notes and the Library: the design

Status: **written for the Owner on 23 November 2026 (brief 035).** By his ruling of 23 November 2026 (ledger) this recorded design counts as his yes to build, once its four drawings are made and recorded. Every choice made for him is listed below, ready for the ledger. Under it lies what was read first: [the ground](../engineering/stage-4-ground.md).

Stage 4 ends when the Owner opens a Workspace's `brain` folder and reads what his Agents know as linked pages, sees the same pages as a map, finds in the morning what the night's tidy-up merged and what it asks him, adds a starter kit and a skill from the Library to a Workspace, starts a guided Session and reads its exact instruction, and starts work from a saved prompt.

The words are those of the [glossary](../GLOSSARY.md). The features are in [the features](../product/features.md), every row marked "(4)".

## The screens

Four screens need a drawing. Each copies the frame of an approved screen: the rail, the list, the bar and the paper, glass and characters of the design system ([design](../../design/README.md)). The sample names are those of the approved drawings (Moses, MenyaAI, Frank, Shema, Teta).

| Screen | Kind | Pattern or frame |
|---|---|---|
| The Brain as notes (JF-13) | Needs a drawing | Frame of JF-06, Brain open as the place |
| The Brain as a map (JF-14) | Needs a drawing | Frame of JF-13 |
| The Library (JF-15) | Needs a drawing | Frame of JF-06, the Library open as the place |
| A guided Session before it starts (JF-16) | Needs a drawing | Copy of JF-07 |
| The Brain as a list | The design system only | The built Brain screen (`screens/Brain.tsx`), with the three-way switch of JF-13 above it |
| Saved prompts in Quick actions | The design system only | JF-08: one more group, "Prompts", in the same box |
| Saved prompts as ways to start | The design system only | JF-07: the Workspace's saved prompts join the "Ways to start" chips, after the four built ones |
| "Save as a prompt" on the Owner's message | The design system only | The built row actions of a message (`chat/OwnerHeading.tsx`) |
| The `brain` folder in Files | The design system only | JF-06 as drawn: a folder named `brain` with its count |

### JF-13, the Brain as notes

The frame of JF-06. In the list, the Workspace MenyaAI, with "Brain 23 new" as the open place. No tool panel.

- **The bar:** the Brain icon in a dark tile, the title "Brain", a thin divider, then "What MenyaAI knows". On the right the search field ("Search the Brain") and the Inbox button, as on JF-06.
- **Under the bar, one row:** a switch of three, pill-shaped, the chosen one dark: "Notes" (chosen), "Map", "List". At the right of the row, the two counts as built ("23 Memories", "4 new today") and the button "Add" with a plus.
- **Left, a glass column 260 wide, "Pages":** one row per page, each with a page icon, its name and its count of Memories on the right: "Front page", "Mission 2", "Goals 4", "How we work 6", "Decisions 5", "Notes 3", then a thin line and the topic pages "Prices 2", "Delivery 1". "Front page" is chosen, its row white.
- **Middle, the brightest glass, the page:** at the top "Front page" as a title, and under it in soft ink "Written by Joyfillia from MenyaAI's Brain · updated 12:42". Then the page itself: one short paragraph, "What MenyaAI knows, in pages. Each line is one Memory, with who recorded it and when.", then the section "Pages" with each page as a link in blue ink ("Mission", "Goals", "How we work", "Decisions", "Notes", "Prices", "Delivery"), each followed by its first Memory in soft ink. Under them "Newest" with three Memory lines, each as built on the list: the text, then in soft ink "Frank noted · 21 Nov", "Moses said · 20 Nov", "Shema noted · 20 Nov".
- **At the foot of the page:** "Open in the folder" (outlined button), which opens the Files tool on `brain/Front page.md`, and the line in soft ink "Other note apps can open this folder too."
- **Right, a glass column 328 wide:** at the top the card "Last night's tidy-up", glass with a yellow edge only when something waits: the line "Merged 3 copies · 2 things to look at", then two rows. The first: "Maybe the same" in bold; under it two Memory texts, "Orders before noon are ready the same day." and "Orders placed before 12 are ready that day."; two buttons, "Merge" (dark) and "Keep both" (outlined). The second: "Seen in 2 Workspaces" in bold; under it "Moses prefers a phone call to email."; one button "Move to Company memory" (dark) and one "Leave it" (outlined).
- **Below it, a second card** shown only when it applies, also yellow-edged: "A note was changed in the folder", then "Prices.md · changed at 09:15, not in Joyfillia", one line of what changed ("Birthday cake 25,000 RWF" became "Birthday cake 27,000 RWF"), and the buttons "Keep the change" (dark) and "Put it back" (outlined).
- **Below the cards:** the layers and Workspaces with their Members, exactly as built today.

### JF-14, the Brain as a map

The frame of JF-13, with "Map" chosen in the switch. The left "Pages" column stays.

- **Middle, the brightest glass, the map:** each page is a round glass dot with its name under it, sized by how many Memories it holds (the smallest 28, the largest 72). "Front page" sits in the middle, a little larger, with the character Stella faint inside it. Thin ink lines join each page to the Front page, and a darker line joins two pages that link to each other ("Prices" to "Delivery"). One dot apart from the rest, outlined with a dashed line: "Company memory 9", which opens the List on Company memory.
- **On a dot**, when it is pointed at: a small glass label with the page's name, its count, and its newest Memory.
- **Bottom left of the map:** "Bigger dots hold more. Lines are links between pages." in soft ink. Bottom right: two round buttons, "−" and "+", and "Fit".
- **The empty state**, when fewer than two pages hold a Memory: the character Stella, idle, and "The map grows as your Agents learn. Nothing is drawn until there are two pages to join."
- **Right column:** as on JF-13.

### JF-15, the Library

The frame of JF-06, with the list of MenyaAI. The book icon at the bottom left, beside the microphone, is the open place, in a white tile.

- **The bar:** the book icon in a dark tile, "Library", divider, "Ready-made things to add to MenyaAI". Search field ("Search the Library") and Inbox on the right.
- **Under the bar, one row of chips**, the chosen one dark: "All" (chosen), "Skills", "Starter kits", "Design packs", "Guided Sessions", "Prompts". On the right in soft ink: "Added to MenyaAI: 3".
- **The middle, a glass panel with a grid of cards**, three across, in sections with small grey capitals: "SKILLS", "STARTER KITS", "DESIGN PACKS", "GUIDED SESSIONS", "PROMPTS". Each card: an icon in a tile of one character's colour, the item's name in bold ("Write in plain words", "A shop page", "Warm and bright", "Plan a launch week"), one line of what it does in soft ink, and on the right either "Add" (outlined) or a green "Added". One card, "A shop page", is chosen and white.
- **The right panel, the brightest glass, the chosen item:** its icon large, "A shop page", "Starter kit · Joyfillia". The paragraph "A one-page shop with products, prices and an order button. Your Agent fills it in with you." Then "What it adds to the folder" and four lines, each a file with its icon: `site/index.html`, `site/style.css`, `notes/Products.md`, `notes/How to order.md`. Then "Files you already have are never replaced." in soft ink. Then "It also adds" with one line: "The skill Write in plain words". At the foot: the dark button "Add to MenyaAI" and beside it, after adding, "Start a Session with it" (outlined).
- **For a skill**, the right panel's last part reads "Agents of MenyaAI use it from their next conversation. Agents on your plan do not use skills yet."
- **The empty state of a search:** "Nothing in the Library matches that."

### JF-16, a guided Session before it starts

A copy of JF-07 (a new Session, before the first message), for the guided Session "Plan a launch week", started from the Library.

- **The list:** the new Session first, named "Plan a launch week", marked "New".
- **The conversation:** the Agent's character, the title "Plan a launch week" in place of "What should we make?", and under it "A guided Session. Frank asks you a few questions, then writes the plan into the folder."
- **A glass card, "The steps":** four numbered lines. "1. What you are launching, and when." "2. Who it is for." "3. Seven days of work, one line each." "4. The plan, saved as `notes/Launch week.md`."
- **Under the card, a text link with a small arrow:** "Show the exact instruction". On the drawing it is open: a white box with a thin border and a scroll bar, the full instruction in the body font (its first lines readable: "You are guiding the Owner through planning a launch week. Ask one question at a time…"), and under it "This is every word Frank is given. Nothing else is added." in soft ink, with two outlined buttons, "Copy" and "Change it first".
- **At the foot, the dark button** "Start" and, in soft ink, "Starting sends the instruction above as your first message."
- **The message box** stays as on JF-07, with its chips.

## What the reading decided

1. **The store stays the one Brain** ([decision 0002](../decisions/0002-one-brain-in-one-shared-store.md)). Notes are written from it, and what changes in a note is read back into it. Notes are never a second Brain.
2. **Notes inside the folder meet three watchers.** The hold reads what Agents write; the history check looks only at `.git`; the wall for workers and Save see every file git does not ignore. Keeping the notes out of the folder's history answers all three, and keeps the Brain off any online copy.
3. **The engine already gives skills per folder**, from `<folder>/.agents/skills/`, behind a trust list in each Agent's settings. The Library uses exactly that. A trusted skill is read as instructions, so an Agent's write there waits for the Owner, as a write into `.git` does.
4. **The engine's scheduler runs inside the engine**, which keeps running when the window is closed. The nightly tidy-up runs as a job with no Agent and no model: with the app closed, yes; with the computer off, no, and then once at the next start.
5. **The Library has no content today.** Its first set is written new, as Joyfillia's own, and shipped with the add-on.

## What stage 4 builds

**1. Readable linked notes in the Workspace's folder.** Each Workspace with a folder gets a `brain` folder at its top, as drawn on JF-06, written by Joyfillia from that Workspace's memory. It holds one Markdown file per page: "Front page", "Mission", "Goals", "How we work", "Decisions", "Notes" (everything not placed elsewhere), and up to 30 topic pages. Each Memory is one line on one page, followed by who recorded it and the day ("Frank noted · 21 Nov"). Pages link to each other with links in double brackets, which other note apps open; the Front page links every page and shows the newest Memories. A note is rewritten within a few seconds of any change in the store. The `brain` folder appears in the Files tool like any folder.

**2. A page for each Memory.** `brain_remember` takes one more, optional word: the page. An Agent names one of the five pages or a topic page; without it the Memory goes to "Notes". The Owner moves a Memory to another page on the Brain screen, as he moves it between layers today.

**3. The Owner edits notes, and nobody else can pretend to.** A note the Owner changes in the Files tool counts at once, as his own hand: a changed line corrects its Memory, a new line records a new Memory stated by him, and a removed line deletes its Memory. A note changed outside Joyfillia (another note app, a program) is not believed until the Owner presses "Keep the change" on the Brain screen; "Put it back" writes it again from the store. An Agent may not write into the `brain` folder at all: the guard refuses, and tells it to use `brain_remember`.

**4. The Brain as notes, as a map and as a list.** The Brain screen gets a switch of three, as drawn on JF-13 and JF-14. "Notes" reads the pages of the Workspace chosen in the list. "Map" draws the pages as dots and their links as lines. "List" is the screen built today. All three show only real Memories; a Workspace with no folder shows the List only, and says "Notes are written once this Workspace has its folder."

**5. The nightly tidy-up.** Every night at 03:00 by the computer's clock, a job of the engine's scheduler, with no Agent and no model, tidies the Brain. It merges exact copies (the same words once case, spaces and punctuation are set aside) inside one layer and one Workspace, keeping the Owner's own version first and otherwise the oldest. It proposes, and does not merge, two Memories that share most of their words ("Maybe the same"). It proposes, and does not move, a Memory found in two or more Workspaces ("Seen in 2 Workspaces · Move to Company memory?"), because only the Owner moves a Memory there. It writes every note again. In the morning the Brain screen shows one line of what it did and the proposals, each with its two buttons, as drawn. It costs nothing. With the app closed it still runs, because the engine does; with the computer off it runs once at the next start.

**6. The Library.** The book icon at the bottom left opens the Library (JF-15): Joyfillia's own shelf of skills, starter kits, design packs, guided Sessions and prompts, each with what it does and exactly what it adds. "Add to MenyaAI" adds it to the open Workspace; opened from Home, it asks which Workspace. What is added to each Workspace is remembered and shown as "Added".

- **A skill** is copied to `<folder>/.agents/skills/<name>/`, and the folder is written into the trust list of each Member of the Workspace, so Members on a key use it from their next conversation. Removing it removes its folder.
- **A starter kit** copies its files into the folder. A file that already exists is never replaced; the kit says which it left alone. A kit may also add a skill and prompts. Removing a kit from the Workspace removes nothing from the folder: the files are the Owner's now.
- **A design pack** copies one note of colours, type and tone, and one style sheet, into `<folder>/design-pack/`, and adds the skill that tells Agents to follow it. A Workspace has one design pack; adding a second asks first and replaces the first.
- **A guided Session** and **a prompt** are words only, so they work on a plan as on a key.

**7. Guided Sessions, and "Show the exact instruction".** A guided Session is a Library item with a title, a sentence of what it does, three to five steps for the Owner, and one instruction for the Agent. Started from the Library or from Quick actions, it opens as drawn on JF-16. "Show the exact instruction" shows every word the Agent is given, before the start and afterwards from the first message; nothing is added that is not shown. "Copy" copies it; "Change it first" puts it in the message box, and the Session then starts as an ordinary one with those words. "Start" sends it as the Owner's first message.

**8. Saved prompts.** A Workspace keeps the Owner's prompts: up to 50, each a name and its words. "Save as a prompt" on any message the Owner sent saves it, with a name he can change. A saved prompt is found in Quick actions under "Prompts", and the newest four appear among the "Ways to start" of a new Session in that Workspace. A prompt from the Library becomes a saved prompt of the Workspace it is added to. A prompt only fills the message box; the Owner still presses send.

**9. Joyfillia's first Library.** Written new, in Joyfillia's own words, and shipped with the add-on: 3 skills (write in plain words; keep a decision log; check a page before calling it done), 2 starter kits (a shop page; a one-page business plan), 2 design packs (warm and bright; calm and plain), 3 guided Sessions (plan a launch week; turn a spreadsheet into a dashboard; tidy this folder), and 8 prompts. Nothing comes from another product.

## What is not in stage 4

| Left out | Comes in |
|---|---|
| Company memory and Private notes as files in a folder | Not planned. Company memory holds what is known about the Owner; written into every folder it would travel with any shared copy. It is a dot on the map and a layer on the List |
| A tidy-up that reads the Brain with a model (judging near copies, rewriting) | When the Owner asks for it; it costs money every night |
| Library items from other people, online sources of skills, sharing an item | Stage 7, with the store |
| Skills for an Agent on the plan | When the plan's program may be given a folder's skills without the Owner's own skills (ledger, 20 November 2026) |
| Saved prompts across all Workspaces, or shared between Owners | When asked for |
| The tidy-up's proposals in the Inbox | Stage 5, with the Inbox; until then they wait on the Brain screen |
| Keeping the engine running after the computer restarts, without opening the app | Needs the Owner, below |
| Search by meaning | When it works on a computer with no graphics card (decision 0002) |

## What it stands on

- The store and its rules of access (decision 0002, `access.py`); the Owner's file doors (`files.py`); the hold on the folder and the guard; the folder's history (`history.py`) to keep the notes out of it.
- The engine's skills per folder and their trust list; the engine's scheduler with a job that has no Agent.
- The engine is not edited. A change to one of its app's files carries the marker.

## The order of building

1. The four drawings, made and recorded; meanwhile the add-on's parts that need none.
2. Notes from the store, kept out of the history; the page of a Memory.
3. The guard: no Agent writes into `brain`; an Agent's write into `.agents/skills` waits for the Owner.
4. Reading back what changes in a note.
5. The Brain screen: notes, map, list.
6. The nightly tidy-up and its card.
7. The Library's shelf and adding, then its screen.
8. Guided Sessions; saved prompts.
9. The first Library written; the end of the stage on the real app.

## How it is known to be done

- A Memory recorded by an Agent with the page "Decisions" appears in `brain/Decisions.md` within ten seconds, with who and when, and the Front page links it.
- The `brain` folder is not listed by "See what changed", is not undone by "Undo all", is not shared, and raises no card of the wall while workers run.
- An Agent asked to write into `brain` is refused with words that point to `brain_remember`; an Agent's write into `.agents/skills` waits on Approvals.
- A line changed in a note through the Files tool corrects its Memory as the Owner's; the same change made outside Joyfillia waits on the Brain screen until "Keep the change".
- The map of a Workspace with real Memories shows its pages and links; a Workspace with one page shows the empty state.
- Two copies of one Memory made on purpose are one in the morning; a near copy and a Memory in two Workspaces are proposed, not changed. The tidy-up ran with the app's window closed.
- A starter kit added to a Workspace copies its files and replaces none; a skill added is used by a Member on a key in a new conversation.
- A guided Session shows its exact instruction, and that text is exactly the first message sent.
- A saved prompt appears in Quick actions and among the ways to start, and fills the message box only.
- The checks pass for Joyfillia's own parts, and the engine's folders are unchanged.

## Choices made for the Owner

Each line is ready for the ledger.

1. Ruling (made for the Owner, 23 November 2026): the store stays the one Brain; notes in a Workspace's folder are written from it and read back into it. Rejected: notes as the source, with the store as their index (it undoes decision 0002, and many Agents would write one file with no lock). Cost if wrong: a note edited in another note app counts only after the Owner presses "Keep the change".
2. Ruling (made for the Owner, 23 November 2026): the notes live in a folder named `brain` at the top of the Workspace's folder, as drawn on JF-06, marked as Joyfillia's by a small file inside it; where a `brain` folder of the Owner's own already exists, the notes go to `Brain notes`. Rejected: a hidden folder (other note apps and the Owner would not find it). Cost if wrong: a folder is renamed.
3. Ruling (made for the Owner, 23 November 2026): a Workspace's notes are six fixed pages (Front page, Mission, Goals, How we work, Decisions, Notes) and at most 30 topic pages; each Memory is one line on one page. Rejected: one file per Memory (hundreds of tiny files and an unreadable map); topics without a limit. Cost if wrong: the limit is one number; a page is split or joined by moving Memories.
4. Ruling (made for the Owner, 23 November 2026): an Agent names a Memory's page when it records it; without one it goes to Notes; only the Owner moves it afterwards; the tidy-up never moves pages. Rejected: the tidy-up sorting pages by itself (no model, so no judgement). Cost if wrong: Notes grows long until the Owner or an Agent places things.
5. Ruling (made for the Owner, 23 November 2026): notes are plain Markdown, with links in double brackets and a short header of who and when, so other note apps open them. Rejected: a format of Joyfillia's own. Cost if wrong: none for reading; a note app that reads links differently shows them as text.
6. Ruling (made for the Owner, 23 November 2026): only Workspace memory is written to a folder; Company memory and Private notes never are. Rejected: Company memory copied into every folder (what is known about the Owner would travel with any shared copy). Cost if wrong: a Workspace's notes do not show Company memory; the map and the List do.
7. Ruling (made for the Owner, 23 November 2026): the notes folder is kept out of the folder's history, in its local list of ignored files, written by the history module. So "Save", "Undo all", sharing and the wall for workers pass it by. Rejected: notes in the history (shared with the online copy, undone by "Undo all", a false card of the wall each time a note is written while workers run). Cost if wrong: notes have no list of saves of their own; the store is their record.
8. Ruling (made for the Owner, 23 November 2026): an Agent may not write into the notes folder; the guard refuses the file tools and a command that names it, and says to use `brain_remember`. Rejected: an Approval card for each such write (it floods Approvals for something an Agent never needs). Cost if wrong: an Agent that wants to reorganise notes does it through Memories and pages.
9. Ruling (made for the Owner, 23 November 2026): a change to a note through the Files tool is the Owner's own hand and counts at once, a removed line deleting its Memory; a change from outside Joyfillia waits for "Keep the change". Rejected: believing every change in the folder (a program an Agent wrote could then write "the Owner said"). Cost if wrong: one press more when the Owner edits in another note app.
10. Ruling (made for the Owner, 23 November 2026): the map is drawn by Joyfillia's own code, pages as dots sized by their Memories and links as lines, with Company memory as one dot; no new library. Rejected: a graph library (a new dependency). Cost if wrong: a large Brain draws slowly; the map then shows the 60 largest pages.
11. Ruling (made for the Owner, 23 November 2026): the tidy-up runs every night at 03:00 by the computer's clock as a job of the engine's scheduler with no Agent and no model; a night missed runs once at the next start. Rejected: a model reading the Brain each night (a cost every night, in a run nobody watches); a timer in the app (it stops when the window closes). Cost if wrong: near copies need the Owner's press; the hour is one setting.
12. Ruling (made for the Owner, 23 November 2026): the tidy-up merges only exact copies inside one layer and one Workspace, keeps the Owner's version first and otherwise the oldest, and deletes the others for real; near copies are proposed. Rejected: merging near copies by itself (two Memories that differ by one "not" would become one). Cost if wrong: some real copies wait for the Owner's "Merge". **Corrected:** same page too (14 December 2026); of copies the one whose words were set first stays, and a question mark is never set aside (1 January 2027, brief 369).
13. Ruling (made for the Owner, 23 November 2026): a Memory found in two or more Workspaces is proposed for Company memory, never moved, because only the Owner moves a Memory there (`access.py`). Rejected: moving it by itself. Cost if wrong: the Owner presses once per proposal.
14. Ruling (made for the Owner, 23 November 2026): the tidy-up's line and proposals wait on the Brain screen, not in Needs you, until the Inbox of stage 5. Rejected: a card on Approvals (they are not requests to send). Cost if wrong: a proposal is seen only when the Owner opens the Brain. **Replaced 1 January 2027 (brief 372):** they show in all three views and as one line on Home.
15. Ruling (made for the Owner, 23 November 2026): the Library in stage 4 is Joyfillia's own first set, written new and shipped with the add-on; the engine's bundled skills and its online sources are not shown. Rejected: the engine's bundled skills (they name other products and authors); online sources (a new place on the network and other people's work, stage 7). Cost if wrong: a small shelf until more is written.
16. Ruling (made for the Owner, 23 November 2026): a Library skill is copied into the Workspace's `.agents/skills`, and the folder is trusted in the settings of each Member of that Workspace, kept up to date when Members change. Rejected: copying it into each Agent's own skills folder (it would follow the Agent into every Workspace); trusting the folder for every Agent (more access than the work needs). Cost if wrong: a Reader does not get the skill.
17. Ruling (made for the Owner, 23 November 2026): an Agent's write into a Workspace folder's `.agents/skills` or the engine's second skills folder beside it waits for the Owner's Approval, as a write into `.git` does. Rejected: leaving it free (an Agent could write itself a trusted instruction). Cost if wrong: an Agent that wants to write a skill for its Workspace asks first.
18. Ruling (made for the Owner, 23 November 2026): a starter kit never replaces a file that exists, and removing it from a Workspace removes nothing from the folder; removing a skill removes its folder. Rejected: replacing files (the Owner's work could be lost); removing a kit's files (they may have been changed since). Cost if wrong: an old file stays where the kit had a newer one; the kit says which.
19. Ruling (made for the Owner, 23 November 2026): a design pack lives in `<folder>/design-pack/` with a skill that tells Agents to follow it, one per Workspace. Rejected: several packs at once (Agents would be told two looks). Cost if wrong: a folder name changes.
20. Ruling (made for the Owner, 23 November 2026): "Show the exact instruction" shows every word the Agent is given at the start of a guided Session, and nothing is added that is not shown; "Change it first" turns it into an ordinary Session. Rejected: a summary of the instruction (it is not the exact instruction). Cost if wrong: none. **Corrected 1 January 2027 (brief 370):** all the words the guided Session gives; the Agent also has what the Brain and the folder say, as in every Session.
21. Ruling (made for the Owner, 23 November 2026): saved prompts are kept per Workspace, at most 50, found in Quick actions and among the ways to start, and only fill the message box. Rejected: prompts that send themselves (a press the Owner did not make). Cost if wrong: a prompt the Owner wants everywhere is saved in each Workspace.
22. Ruling (made for the Owner, 23 November 2026): the Library says on every skill that Agents on the plan do not use skills yet, by the ruling of 20 November 2026; guided Sessions and prompts work on the plan. Rejected: turning the plan's skills on for Library skills alone (the program's switch is one for all skills, and the Owner's own folders would come back). Cost if wrong: Agents on the plan miss the Library's skills until that ruling changes.
23. Ruling (made for the Owner, 23 November 2026): the first Library holds 3 skills, 2 starter kits, 2 design packs, 3 guided Sessions and 8 prompts, as listed in paragraph 9. Rejected: an empty shelf with only the means to add (nothing to try). Cost if wrong: an item is rewritten or removed.

## Needs the Owner

Nothing in stage 4 needs a secret, a sign-in, money or a new dependency. Everything is built and checked without him. Three things wait for his word, and the rest is built so that each only has to be switched on:

| What | Why it is his | How it is built up to it |
|---|---|---|
| Starting the engine when he signs in to Windows, so the tidy-up runs after a restart without opening the app | It changes how his computer starts | Not built. The tidy-up already runs whenever the engine runs, and once at the next start after a missed night |
| A tidy-up that reads the Brain with a model | It costs money every night | Not built. The tidy-up's proposals are the place where a model's judgement would later be offered; nothing else changes |
| Online sources of skills, and Library items from other people | A new place on the network, and other people's work inside his product | Not built in stage 4. A Library item has one format and one door for adding; an online source later feeds the same door, behind the store's checks (stage 7) |

The words of the first Library are product copy. They are written to his standing rules and shown to him with the stage's pictures; any item he dislikes is removed in one change.
