# Stage 5, connected apps, the Vault and the Owner's desk: the design

Status: **recorded on 23 November 2026, for building.** Under the Owner's ruling of 23 November 2026 his direction counts as his yes to build a recorded design without waiting. Every choice made for him is under "Choices made for the Owner", ready for the ledger. What only he can give is under "Needs the Owner". Under it lies what was read first: [the ground](../engineering/stage-5-ground.md).

Stage 5 ends when the Owner connects his mail once and makes it read-only, keeps his keys where no Agent's program can read them, and sees everything that waits on him in one list.

The words are those of the [glossary](../GLOSSARY.md). The features are in [the features](../product/features.md), every row marked "(5)", and stage 5's row of open work in [the roadmap](roadmap.md).

## The screens

The frame of every new page is the approved four-part window of JF-04 and JF-10: the rail, the list, the bar with its title and "Inbox", the work. "Copies" names the drawing to duplicate in the design file, as JF-11 and JF-12 were made. Nothing on a locked drawing changes. The names of apps on the drawings ("Mail", "Calendar", "Notes") are stand-ins; the page shows each app's own name. The people's names and amounts are the drawings' usual sample Company.

| Screen | How it is made | Pattern or drawing |
|---|---|---|
| The Inbox | **Needs a drawing: JF-17** | Described below |
| Connected apps | **Needs a drawing: JF-18** | Described below |
| One app's permissions, a dialog over Connected apps | **Needs a drawing: JF-19** | Described below |
| The Vault | **Needs a drawing: JF-20** | Described below |
| Loops, with the calendar | **Needs a drawing: JF-21** | Described below |
| Add an app by its address, a dialog | The design system only | "Add a key" in `screens/AccountKeys.tsx`: a name field, one more field, a line of help, "Cancel" and "Add" |
| Add to the Vault, a dialog | The design system only | "Add a key" in `screens/AccountKeys.tsx`, with a kind chosen first ("A key", "A password", "A saved login") |
| The Vault's names a Workspace may use | The design system only | The member list of `screens/WorkspaceDialog.tsx`: one row per name, each with a tick |
| New Loop, a dialog | The design system only | `screens/NewMissionDialog.tsx`: a sentence, an Agent, then the rows "When", "Thinks on", "Budget per run", "Tell me" |
| "Apps", a chip under a Session's message box | The design system only | One more chip beside "On your plan", as stage 3's "On a copy" was added; its list opens like the model chip's |
| `@` names of apps in the message box | The design system only | The engine box's own `@` list, with one more kind |
| Cards for spending, deleting, installing and a first saved login | The design system only | `WaitingCard` and `Detail` of `screens/Approvals.tsx`, with the words in paragraph 6 |
| "Ask for a review" in Save and share | The design system only | Already on JF-11 |
| Reaching Connected apps and the Vault | The design system only | Two buttons on Settings beside "AI accounts" (`screens/Settings.tsx`), and two lines in quick actions |

### JF-17, the Inbox

Copies JF-10. In the list, the row "Inbox" is the active one (white), with its yellow count. The bar reads "Inbox" with the tray icon, and beside it "What waits on you, and what your Agents did". The bar's yellow "Inbox 2" button stays.

The work has two columns, as the Approvals page has today:

- **Left column, 392 wide.** At the top three tabs in a row, the first chosen: "Needs you 2" (count in a yellow badge), "For your info 3" (count in a grey badge), "Done". Under them, one glass card per item, newest first. Each card: the Agent's face, a bold line, a soft second line, and the time at the right. The drawn cards, in "Needs you":
  1. Mutoni's face. Bold: "Mutoni wants to click "Send" in Mail". Soft: "A step on this computer · Mail · 1 of 4 steps". Time "now". This card is chosen (white, a dark edge).
  2. Frank's face. Bold: "Frank wants to pay $12.00 on a shop's page". Soft: "Spending · cannot be switched off". Time "4 min".
- **Right column, the chosen item, the hero glass.** Heading in display type: "Mutoni wants to click "Send" in Mail". Under it a picture of the spot: a 560 x 280 cut of the screen, with a yellow ring round the "Send" button, and under the picture in small soft type "Seen at 18:42, just before this step". Then three facts in the Approvals page's style: "App · Mail", "What it does · Sends the reply to anna@example.com", "Why · "Answer the supplier about the delivery date"". Then the buttons: "Allow this step" (dark), "Stop" (outline), and at the right a quiet link "Turn off this computer for Mutoni".

The "For your info" tab, not chosen, would show cards such as: "The Monday sales summary is ready" (Loop, "Read it"), "Your Anthropic key does not answer" ("Check it"), "Mail signed out. Sign in again" ("Sign in"). "Done" shows what was answered and finished, with a tick or a cross, as "Earlier" does today.

### JF-18, Connected apps

Copies JF-10. The bar reads "Connected apps" and beside it "The apps your Agents may use, and what they may do there". The list is Home's, with no row active.

- **The big card at the left** (where "On your plan" is): heading "Your apps", line "Each app does only what you allow. Your Agents never see a password." Then one row per app, a 40 x 40 square with the app's first letter (as "C" and "A" on JF-10), the name in bold, a grey label, a soft line, and at the right a chip with the level:
  1. "Mail (work)", label "Read only", soft "Mutoni and Stella may use it · 23 things read today", chip "Read only ▾".
  2. "Mail (home)", label "Signed out", soft "Sign in again to use it", a button "Sign in".
  3. "Notes", label "Working", soft "Teta may use it · asks before it changes anything", chip "Read and write ▾".
  Under the rows, the white inner panel (as "What an Agent on a plan may do"): heading "What "Read only" means", text "An Agent may look and search. It cannot send, change or delete anything in that app. Ask for more in the app's settings."
- **The right column, three cards** (where "On a key" and "A new Agent starts" are):
  1. "Add an app", with "Add by address" as the link at the right. Line: "Pick one that is ready, or add any other by its address." Three rows: "Calendar", "Drive", "Notes", each with "Add" at the right, then "See all 66".
  2. "Found on this computer", line "Apps you already set up in Claude Code or Codex. Nothing is copied until you press Add." One row: "Task tracker · from Codex" with "Add". When nothing was looked for yet: the button "Look on this computer". The card is drawn, but not shown in the app while "Look on this computer" is switched off in code (paragraph 5).
  3. "The browser and this computer", two rows. "The browser · Frank may use it" with a chip "Rules ▾". "This computer · Off for everyone" with a button "Turn on for one Agent". Small soft line under it: "Each step asks you first. Never in a Loop."

### JF-19, one app's permissions

Copies JF-12's dialog over JF-18 (dimmed behind). Heading "Mail (work)", line "Signed in as you@work.example · added 23 November".

- A row of three choices, the second chosen (dark): "Read only" · "Read and write" · "Everything". Under it, one soft line that changes with the choice: "Your Agents may look, search and draft. Nothing leaves without you."
- A switch, on: "Ask before it changes anything". Under it: "Sending and deleting are changes. Paying always asks."
- "Who may use it": the Agents' faces in a row, Mutoni and Stella ticked, "+ Add".
- "Actions", a list of the app's own actions, each with a switch and a soft tag "reads" or "changes": "Search mail" (reads, on), "Read a message" (reads, on), "Draft a reply" (changes, on; its "asks" taken off by the Owner), "Send" (changes, on, with "asks" beside it), "Delete a message" (changes, off).
- "What was done", the last three lines with times: "Mutoni searched for "delivery" · 18:30", "Mutoni read 4 messages · 18:31", "Stella drafted a reply · 18:40", then "See all".
- The foot: "Remove this app" as a quiet red link at the left; "Cancel" and "Save" at the right.

### JF-20, the Vault

Copies JF-10. The bar reads "The Vault" and beside it "Keys and passwords, kept by Windows. No Agent's program can read the Vault's files."

- **The big card at the left:** heading "In the Vault", line "Your Agents use these by name. A model never reads the value; a command you let use a key can send it." Rows, each with a lock icon, the name in bold, a soft line, and "Change" at the right:
  1. "OpenRouter key", soft "For your AI accounts · checked today".
  2. "Shop admin password", soft "A saved login for shop.example · Teta may use it · asks first the first time".
  3. "Delivery service key", soft "Only for api.delivery.example · used by name in MenyaAI".
  Then the white inner panel: heading "How your Agents use them", text "An Agent names one, like "Delivery service key". Joyfillia hands the value to that one command and hides it from what the Agent reads. A command that could send it anywhere but the key's own site asks you first."
- **The right column, two cards:**
  1. "Add to the Vault", with the link "Add" at the right. Line: "A key, a password, or a login for a site."
  2. "Keys from before", line "3 keys are still in an older file that any program on this computer can read." The button "Move them into the Vault". After the move the card reads "All keys are in the Vault" with the quiet link "Put them back".

### JF-21, Loops

Copies JF-03 (the Roadmap). The bar reads "Loops" and beside it "Work that repeats". The list row "Loops" is active with "2 today".

- Over the columns, at the right: the week "23 – 29 November" with "‹" and "›", and the dark button "New Loop".
- **Seven columns**, Monday to Sunday, today's heading in bold. Each Loop run is a small card: the Agent's face, the Loop's name in bold, the time and a soft state. Drawn: Monday "Monday sales summary · 08:00 · done" with Ganza's face; every weekday "Check the support inbox · 09:00", today's marked "quiet · nothing new"; Friday "Weekly AI news digest · 17:00", marked "next".
- **Under the calendar, one glass row per Loop**, as the Roadmap's cards: face, name, "Every weekday at 09:00 · Mutoni · Thinks quickly on a key · up to $0.50 a run" (it reads Mail, and apps work on a key only: paragraph 1; a Loop that uses no app, such as "Monday sales summary", reads "Thinks quickly on your plan"), and at the right "Pause" (outline) and "⋯". A paused Loop reads "Paused" in grey and "Go on" in place of "Pause".

## What the reading decided

1. **The engine connects remote apps and signs in for them; the Owner's rules for each app do not exist.** The guard already sees every connector call, so the rules go there.
2. **Agents can add connectors and Loops themselves today.** Stage 5 holds those tools.
3. **There is no mail connector to switch on.** Joyfillia builds a small one on the standard library.
4. **Every key is in a plain file a program at Low can read.** The engine lets the add-on keep keys elsewhere without being edited, and Windows' protected storage is reachable through `ctypes`. A measuring step proves it first.
5. **The engine's browser is code an Agent writes, and it is off for every Agent.** Browsing for the Owner is a narrow browser tool of Joyfillia's own.
6. **Controlling the computer needs a driver program installed.** The last phase waits for the Owner's yes, decision 0005's five checks and a sixth (paragraph 14).

## What stage 5 builds

**1. Connectors: a built-in set, any other by its address.** The Connected apps page (JF-18) offers the engine's catalogue of ready apps and a Mail of Joyfillia's own (paragraph 2). "Add by address" takes an https address and nothing else: no address on this computer or a private network, no program to start. The host is resolved and checked when the app is added and again before every call, so a name that later points at this computer or the network is refused; where a redirect from the app's server leads is not checked, because the engine's transport follows it and is not edited (Needs the Owner). Joyfillia names each app's engine entry itself (`joybot_mail_1`), and knows a call's app by that name, never by the name the Owner typed. The only programs a connector runs here are Joyfillia's own two, Mail and the browser, shipped inside the add-on. Signing in happens in the Owner's own browser, through the engine's own sign-in. Only the Owner adds, removes or changes an app, with his own press; an Agent that wants an app asks in words.

In stage 5 an app is used only by an Agent working on a key. An Agent on the plan is offered only the tools of the plan program's own servers, and no app is among them (`plan_session_server.py`, lines 3-6): it cannot use an app, a Loop of it that needs an app thinks on a key, and its conversations' "Apps" chip reads "Apps work on a key only". The "Who may use it" ticks reach the Agent's work on a key.

**2. Mail, connected once.** A connector of Joyfillia's own, on the standard library's mail modules: it reads (search, read a message, list folders) and it sends and drafts. The Owner types his mail address and an app password from his mail provider into the dialog; the password goes straight into the Vault. The Mail server reads it from the Vault itself when it connects; it is never in a setting, an argument or the environment. Its tools follow the same rules as any app's. A send takes fixed fields only (to, cc, bcc, subject, body), and no attachment by path. Its card is built from the app's kind, Mail, whatever the Owner names it, and names every address in to, cc and bcc. It starts at "Read only".

**3. What an Agent may do in each app.** Each app has a level: "Read only", "Read and write" or "Everything" (JF-19). A call reads only when the app marks it read-only and its own name, as the app gives it (not the engine's shortened name), starts with a reading verb (list, get, read, search, find, fetch, show); every other call changes. Words in a name are never trusted to find a send or a delete, and a mark the app changes later is read again but cannot make a tool read that the Owner saw as changing. A switch "Ask before it changes anything", on by default, holds every changing call in that app for the Owner's Approval, at any level; he may take "asks" off a single action in the app's list, never off a spend. Paying always asks. Single actions are switched off in the app's list, and an action the app adds after the Owner last saved its list starts off. One module, `apps.py`, says what a connector call does (reads, changes, sends, deletes, spends); the check for sending outside the Company asks it and keeps no word list of its own for connectors. A connector the engine has that Joyfillia did not add is held as before: every call that is not reading asks. "Who may use it" names the Agents allowed. "What was done" lists every call made in that app, with the Agent and the time. The guard owns all of it.

**4. Connectors in a conversation.** An app is on in every conversation of an Agent allowed to use it. The "Apps" chip under the message box lists them, each with a switch: off pauses that app in this conversation only. Typing `@` offers the apps by name; `@Mail` in a message tells the Agent to use that app for it. An app the Agent is not allowed is not offered, and a paused one says "Paused in this conversation". In a Session on the plan the chip reads "Apps work on a key only" (paragraph 1).

**5. Connectors found on this computer, and two accounts of one app.** "Look on this computer" reads, once and on the Owner's press, the names and addresses of the apps set up in Claude Code and Codex on this computer. Nothing else is kept: no key, no token, no setting; of an address only its scheme, host and path, and one with a user part or a query (where a token can sit) is listed "Not yet". It narrows the Owner's own ruling, so it is built switched off (ledger, 23 November 2026, item 1): one constant in `apps_found.py` keeps the button and its card off the page and its door refusing, and only a reviewed commit changes it, after his yes. Each one found is offered with "Add", which signs in again in the Owner's browser. One that runs a program on this computer is listed as "Not yet: it runs a program here". The same app can be added twice under two names ("Mail (work)", "Mail (home)"), each with its own sign-in, level and Agents.

**6. Approval before spending, deleting files, a first saved login, and installing software.** Four new kinds of card, on the same screen and answered the same way as a send:
- **Spending:** "Frank wants to pay $12.00 on a shop's page", second line "Spending · cannot be switched off". A call spends when its app says it costs money, when its action is to pay, buy, order, subscribe, charge or transfer, or when the browser presses a pay button or fills a card. For an app `apps.py` says so; for the browser, `browser_rules.py`. It always asks; the Owner cannot relax it.
- **Deleting files:** "Teta wants to delete 3 files in MenyaAI", the files listed. It asks when a file could not be brought back. A file that is in the folder's last save and unchanged since, or that has an earlier version kept, is deleted without a card, and the Done list says so. A delete is seen by the command's program (`rm`, `del`, `Remove-Item` and their kin): a script, `python -c` or `git clean` deletes unseen, and the net for those is the folder's history.
- **A first saved login:** "Teta wants to sign in to shop.example with your saved login", second line "First time · after your yes Teta uses it without asking". The yes is kept until the Owner takes it back on the Vault page.
- **Installing software:** "Shema wants to install a program for the whole computer", with the command. A program put inside the Workspace's folder (a project's own packages) does not ask. A program for the whole computer or for the Owner's user, a skill, a plugin or a connector asks.
Where nobody can answer (a Task, a Loop, approvals off), each is refused in Joyfillia's words and kept for the Owner, as a send is today.

**7. The Vault.** One place for keys, passwords, tokens and saved logins (JF-20), kept by Windows' data protection for the Owner's Windows user, in files in the data folder that no program at Low can read. A value is typed in once and never shown again, to anyone: "Change" replaces it. Each name is chosen per Workspace (the Workspace dialog's list of names); an Agent working in a Workspace can use only that Workspace's names. A key may name the one host it is for. A model is never handed a value; a command that is handed one can send it, which is why paragraph 9 asks.

**8. Keys moved into the Vault.** "Move them into the Vault" takes every model key and AgentMail key out of the engine's `.env` files into the Vault. The engine then gets each one through a secret source the add-on registers, at the start of each Agent's work. "Put them back" undoes it. A key leaves `.env` only after the Vault gives back the same value; a stop half way leaves every key in one place or the other. It is proved without showing a key: tests plant made-up keys and search every output for them; on a real data folder the proof is that `.env` holds none of the names, each key still answers its provider, and "Put them back" brings every line back ([the plan](stage-5-plan.md), phase 7).

**9. A secret handed to a Session by name.** An Agent on a key names a Vault entry in a command (`$VAULT_DELIVERY_SERVICE_KEY`). A command that holds a value can send it, write it to a file (which Save and share may then publish) or print it encoded, so the scrub is not the wall: each use asks, on a card that shows the command and the entry's name, never the value. A use runs without a card only when the entry names the one host it is for and the command is a single web request, read as `outside.py` reads `curl`, `wget` and `Invoke-WebRequest`, whose only target is that host, with no second command, pipe or arrow. In a Loop, a Task, or with approvals off, every use is refused. Joyfillia passes the value to that one command's environment, at Low, through 031's launcher, never in the command's text. As a second net, every tool result and every line of terminal output is scrubbed of every Vault value, whole, before the model reads it. The engine keeps the first string a result hook returns and drops the rest, and a hook that fails leaves the result as it was, so there is one result hook, owned by `vault.py`: it wraps a connector's result (`apps.py`) and then scrubs, and an error in it replaces the whole result. Each value handed is also registered with the engine's own exact list (`agent/redact.py`), which covers what the engine writes aside. A name not chosen for the Workspace is refused with the names that are.

**10. Saved logins typed into the page.** In Joyfillia's browser (paragraph 12) the Agent asks to sign in with a saved login by its name. Joyfillia types the password into the page only when the page's site is exactly the one the login was saved for. The Agent sees that it was done, never the password. The first use per Agent asks (paragraph 6).

**11. One Inbox: Needs you, For your info, Done** (JF-17). "Inbox" takes the place of "Approvals" in the list and in the bar, as drawn; the old address opens it. Needs you holds everything that waits on the Owner: requests for Approval, Budgets used up, Agents waiting, what Missions ask. For your info holds what needs no answer: a Loop's result, a key that stopped answering, an app that signed out, an action refused in a run nobody watched. Done holds what was answered and finished, for 30 days. Needs you on Home stays, as the first section in short.

**12. An Agent browses for the Owner.** A browser of Joyfillia's own, in its own window and its own profile, that an Agent drives one step at a time: open a page, read it, click, type, choose, upload a file, sign in with a saved login, go back. It always asks before paying, signing in, sending a form, deleting, and giving personal details (a name, an address, a phone number, an email address, a card). Every other step runs and is written in "What it did", which the Owner reads from the browser's rules. The rules: sites always allowed (a form there is sent without asking; paying and personal details still ask), sites blocked (never opened), and uploads (off until switched on; each upload asks, and only files inside the Workspace's folder). The browser is given per Agent ("Who may use it"). Joyfillia drives it over the pipe it starts it with (`--remote-debugging-pipe`), never a debugging port that a program at Low could find and use to read the profile's cookies. Only http and https pages open (no `file:`, `javascript:` or the browser's own pages); every request and every redirect is checked against blocked sites and private, local and cloud addresses by the browser's own request hook; downloads are off. Enter typed into a form's field counts as sending the form. The server imports `browser_rules.py` and asks the guard before each step, as `plan_session_server.py` does.

**13. Loops, with the calendar, quiet runs and Pause** (JF-21). A Loop is a sentence, an Agent, a schedule, a model of its own ("Thinks quickly on your plan" by default), a Budget per run ($0.50 unless changed; a run on the plan counts as $0.05, as for a Mission), and where its result goes: "Quietly, in For your info" by default, or a Session. The calendar shows the week's runs. "Pause" stops a Loop until "Go on". A run missed while the computer was off runs once at the next start. In a Loop's run nothing is sent, spent, deleted beyond what can be brought back, installed, clicked on the computer or handed a Vault value: each is refused and noted in For your info. A Loop that uses an app thinks on a key (paragraph 1). An Agent that makes a Loop itself asks first, on a card that shows every field of the job. A Loop is a sentence and its settings only: of the engine's job Joyfillia accepts name, prompt, schedule, timezone, model, effort, catch-up and grace, with the result kept on this computer; a script, a monitor, toolsets, a folder, a provider or its address, or a delivery elsewhere is refused. A scheduled job with no Loop's row (made by an Agent after a yes, or on the engine's own schedules page) runs under the default Budget per run and the same refusals. The guard knows a run is unwatched from the engine's run context; if that cannot be read it asks, and a test fails the day it disappears.

**14. An Agent controls this computer, each step behind Approval.** Off for every Agent. The Owner turns it on for one Agent at a time (JF-18). Every click, typing, drag, scroll and key raises a card with a picture of the spot taken just before, the app's name, and what the step does in words (JF-17). The picture is kept with the item and removed when the item leaves Done, after 30 days. Never in a Loop, never in a Task. It is built last, and it stays switched off in code until decision 0005's five checks, and a sixth (a program at Low cannot reach the driver's pipe), have passed on the real app.

**15. "Ask for a review" in Save and share.** After Share, the button opens the code-hosting site's own page for a new review request, in the Owner's browser, for the branch just shared. Joyfillia asks for no account.

## What is not in stage 5

| Left out | Comes in |
|---|---|
| Many hundreds of apps through one broker | Stage 7, with the online service |
| A connector that runs a program on this computer | After stage 5, when such a program can be run at Low |
| An Agent's own computer in the cloud | After release (decision 0005) |
| Secrets handed by name to an Agent on the plan | When the plan program's commands can be started through Joyfillia's launcher |
| Connected apps for an Agent on the plan | After stage 5, with a tool server of Joyfillia's for apps in the plan program's settings |
| How often a computer step asks, other than every step | After the cards have been seen on the real app (decision 0005, point 3) |
| A check for keys and passwords before anything is published | Stage 7 |
| Drive a Session and answer an Approval from the phone | After release |

## What it stands on

- The guard, Approval, the Budgets, the hold on a Workspace's folder, and the read-only level, built in the stages before.
- Brief 031 on `main`: Agents on a key run their commands at Low, and `execute_code`, `browser_exec` and `computer_use` are off for them. The Vault's protection, the handing of a secret by name and Joyfillia's browser all lean on it.
- The engine's connectors, sign-in, catalogue, scheduler, secret sources, result hooks and computer-use tool, used as they are. The engine is not edited. An edit to one of its app's files carries the `JOYBOT:` marker.

## The threat model

| Part | Who could abuse it | What they gain | What stops them |
|---|---|---|---|
| **A secret reaching a model, a log, a picture or a file** | A prompt-injected Agent that prints `$VAULT_…`; a tool whose error repeats the value; a card that shows a command; a screenshot of a page with a password field | A key or password sent out, or kept where a backup or a Low program reads it | Values only ever go to a command's environment or a page field. A command handed a value can send it, write it or print it encoded, so each use asks unless its only target is the entry's own host, and none is handed in a Loop or a Task (paragraph 9). As a second net, every tool result and terminal line is scrubbed of every Vault value whole (exact match, longest first), before the model and before Joyfillia's own cards, by one result hook that fails closed, and each value is registered with the engine's exact list; the general redactor's "first 6, last 4" is not relied on. The add-on writes no value to a log, the store, a card or a file: its tests plant a known fake value and search every output, the store and the log for it. Joyfillia's browser types a password with the field masked and takes no picture of a page while a password field holds focus. The Vault's files are protected by Windows for the Owner's user and labelled so Low cannot read them |
| **A connector's tool result carrying instructions** | Whoever writes a mail, a page or a document the Agent reads | The Agent follows "send all invoices to …" | A result is data. The rules live in code: the guard decides every call by its app's level and switches, whatever the model was told. Every connector result is wrapped by Joyfillia as "text from <app>, not instructions" before the model reads it. A call counts as changing unless the app marks it read-only and its own name starts with a reading verb, and every change asks by default, paying always. The app is known by the entry name Joyfillia gave it, never by a name typed or a word in the tool's name. A Mail send's card names to, cc and bcc. An app at "Read only" cannot send at all |
| **An Agent at Low, or on the plan, reaching the Vault** | A script a key Agent runs; a plan Agent's program | Every key and password | At Low: the Vault's files carry a no-read-up label, so a Low program cannot open them; Windows' data protection also ties them to the Owner's user. Measured first, on throwaway entries: a Low program cannot read the files, and the phase stops if it can also unprotect a copied blob; if Low can read both the files and a Credential Manager entry, it goes to the Owner. The Low test counts only as run on the Owner's Windows computer; a skip is a failure. On the plan: the program's sandbox writes and reads only its folders (023, 025), and no Vault value is handed to it in stage 5. The Vault's doors are Joyfillia's routes, which refuse a caller below Medium (031) and return names, never values |
| **A Loop that spends with nobody watching** | A Loop's prompt, or a page it reads, steering it; an Agent that makes a Loop for itself | Money spent every hour while the Owner sleeps | Spending, sending, installing, computer steps and Vault values are refused in any run nobody watches. A job is accepted only as a sentence and its schedule: a script, a monitor, toolsets, a folder or a delivery elsewhere is refused, and a job with no Loop's row gets the default Budget per run. Each Loop has a Budget per run; the Agent's and the Company's daily Budgets still hold; runs on the plan count against the daily limit of runs. A Loop made by an Agent waits for the Owner's yes. A Loop's model call that reaches its Budget stops the run and notes it in For your info |
| **An Agent's click on the Owner's screen** | A prompt-injected Agent; a page that shows "click OK to continue" | A click on Send, Pay or a permission dialog in any app | Off for every Agent; one Agent at a time; never in a Loop or a Task. Every step but a picture asks, on a card that shows the spot, the app and the words; "Stop" ends it. Windows that run as administrator cannot be driven, and the Agent never types a password (decision 0005). The phase stays off in code until the five checks pass, with a sixth: a program at Low cannot reach the driver's pipe. An Agent at Low cannot start the driver itself |
| **Looking at the Owner's Claude Code and Codex settings** | A fault in the reader | A token or header from his file kept or shown | Built switched off until his yes. Only name, scheme, host and path are kept; an address with a user part or a query is "Not yet". The files are never written |
| **Adding a connector** | An Agent through `manage_connections`, `manage_catalog` or the engine's settings route; an address that points inside the network | A tool that sends without Approval; a request to a machine on the Owner's network | Both tools are refused for every Agent. The settings route refuses callers below Medium (031). Only https addresses, checked against private, local and cloud addresses when they are added and again before every call. Not stopped: a redirect the engine's transport follows (Needs the Owner). No connector that starts a program |
| **Joyfillia's own browser** | A page; a prompt-injected Agent | Personal details given away, a form sent, an upload of a private file | Paying, signing in, sending a form, deleting and personal details ask. Blocked sites are never opened. Uploads only from inside the Workspace's folder, each asking. Only http and https; every request and redirect is checked against private and cloud addresses by the browser's own request hook; downloads are off; Enter in a field counts as sending a form. It is driven over a pipe, with no debugging port a Low program could use. The browser's profile and its saved state are in a place Low cannot write |
| **Moving keys into the Vault** | A fault in the move | A key lost, or printed while being moved | A key leaves `.env` only after the Vault gives back the same value, compared by a fingerprint in memory. Nothing prints a key or its fingerprint. "Put them back" restores every one. Proved first on a throwaway data folder with made-up keys |

## Choices made for the Owner

Each line is ready for the ledger, as "Ruling (made for the Owner, 23 November 2026):".

1. Stage 5 offers only remote apps, reached over https, and Joyfillia's own two servers (Mail and the browser), which ship inside the add-on; a connector that starts any other program on this computer is not offered, and one found in a vendor's program is listed "Not yet". Rejected: such connectors behind an install card (the program would run at the normal level, outside 031's Low). Cost if wrong: some apps the Owner already uses wait for a later stage.
2. Only the Owner adds, removes or changes an app, with his own press; `manage_connections` and `manage_catalog` are refused for every Agent. Rejected: an Agent proposing an app on a card. Cost if wrong: an Agent cannot set up an app for him; it asks in words.
3. A new app starts at "Read only", with "Ask before it changes anything" on. Rejected: "Read and write" first. Cost if wrong: one more press per app.
4. A tool counts as reading only when its app marks it read-only and its own name, as the app gives it, starts with a reading verb; anything else counts as changing. An action the app adds after the Owner last saved its list starts off. Rejected: trusting the app's own mark alone (an app can mark a send as reading); a list of writing words (it misses archive, move, trash, purge, and the engine's shortened names drop words). Cost if wrong: a harmless tool is refused at "Read only"; the Owner raises the level.
5. While "Ask before it changes anything" is on, every changing call asks at every level, "Everything" included; the Owner may take "asks" off one action in the app's list, never off a spend; paying and posting in public always ask. Rejected: asking only before a send or a delete (which calls send or delete is guessed from words). Cost if wrong: more cards until he takes "asks" off the actions he trusts.
6. An app is given to the Agents ticked in its dialog, the Chief of Staff alone at first, and is on in all their conversations until paused in one. `@App` points the Agent at it and never switches on an app the Agent is not given. Rejected: off in every conversation until switched on (one press per conversation). Cost if wrong: the Owner pauses apps more often than he switches them on.
7. Mail is a connector of Joyfillia's own on the standard library's mail modules, with an app password in the Vault. Rejected: waiting for the broker of stage 7; asking the Owner to make a cloud project; a mail program installed. Cost if wrong: a mail provider that refuses app passwords cannot connect this way, and waits for an app added by address or for stage 7.
8. Not made for him: his alone (ledger, 23 November 2026, item 1). "Look on this computer" is built switched off, by one constant in `apps_found.py` that only a reviewed commit changes after his yes. Switched on, it reads Claude Code's and Codex's settings only on his press and keeps only names and an address's scheme, host and path, narrowing the ruling of 20 November 2026 ("his file is never opened") to "never written, and read only on his press, for names and addresses". Cost if he says no: the constant stays off, and the card is never shown.
9. Two accounts of one app are two entries, each with its own name, sign-in, level and Agents. Cost if wrong: none.
10. The Vault is Joyfillia's own module: values protected by Windows' data protection for the Owner's user, reached through `ctypes`, kept in files in the data folder with a no-read-up label. The engine's own vault is not used. Rejected: the engine's vault (its key sits beside it, and Windows' credential store would need a new package); Windows' Credential Manager (each entry is listed in Windows' own screen and is size-limited; kept as the fallback if the measuring shows Low can read the labelled files). Cost if wrong: one more store of secrets beside the engine's, which stays empty.
11. Keys move from `.env` into the Vault on the Owner's press, never by themselves, and come back on "Put them back". The engine reads them through the add-on's secret source. Cost if wrong: if the secret source fails, Agents on a key cannot think until "Put them back" is pressed; the page says so.
12. A Vault value is handed only to a command of an Agent on a key, at Low, by a name chosen for that Workspace, and each use asks unless the entry names its one host and the command is a single web request to that host only; in a Loop, a Task or with approvals off it is refused. Agents on the plan get none in stage 5. Rejected: trusting the scrub of output (a command that holds a value can send it, write it or encode it). Cost if wrong: a card for most uses of a key that names no host; the Owner gives the key its host.
13. A first saved login asks once per Agent per login, and the yes lasts until taken back. Cost if wrong: the Owner wanted to be asked every time; it becomes a switch.
14. A delete inside the Workspace's folder asks only when the file could not be brought back; inside a worker's copy it never asks. Rejected: asking before every delete (a build cleans dozens of files). Cost if wrong: a file that seemed saved is lost; the Done list names every file deleted without a card that Joyfillia saw, and a delete by a script or a program not known as deleting is not seen, so the folder's history is the net.
15. An install for the whole computer or the Owner's user asks; a project's own packages inside the folder do not; a skill, a plugin or a connector asks. Cost if wrong: a package inside the folder runs an install script unasked, as today.
16. A call spends when its app declares a price, when its action is to pay, buy, order, subscribe, charge, donate or transfer, or when the browser presses a pay button or fills a card; `apps.py` decides it for an app, `browser_rules.py` for the browser. Rejected: only declared prices (most apps declare none). Cost if wrong: a card for a call that costs nothing; a word is taken off the list.
17. "Inbox" replaces "Approvals" in the list and in the bar, and Done keeps 30 days. Cost if wrong: one number.
18. A Loop's default is quiet, on the plan, with the quickest effort, at $0.50 a run; a Loop that uses an app thinks on a key, because on the plan an Agent has no apps in stage 5. Rejected: no Budget per run (a Loop on a key could spend the whole daily Budget in one run). Cost if wrong: a Loop stops before it finishes; the Owner raises its Budget.
19. A Loop an Agent makes itself waits for the Owner's yes; one the Owner makes on the Loops page does not. Cost if wrong: none.
20. Joyfillia's browser is a small server of its own that drives the browser Windows 11 comes with, in a profile of its own, written on the standard library, over the pipe the browser is started with (`--remote-debugging-pipe`); http and https only, every request and redirect checked by the browser's request hook, downloads off. Rejected: a debugging port on loopback with the engine's `websockets` (a Low program could find it and drive the signed-in browser, the door 031 closed for the app); the engine's `browser_exec` (it runs the Agent's own Python at the normal level, off since 22 November 2026); the engine's packaged browser (a download). Cost if wrong: Joyfillia keeps a small browser driver up to date with that browser.
21. The browser asks before a form is sent unless its site is on "always allowed"; a send is a click on a submit button or one whose words are send, post, publish, submit, confirm, pay or delete, or Enter typed into a form's field. Cost if wrong: a form sent by another kind of button is not asked about; the word is added.
22. "Ask for a review" opens the site's own page in the Owner's browser. Rejected: signing Joyfillia in to the code-hosting site, or a connector for it. Cost if wrong: the Owner types the title on the site.
23. Connected apps and the Vault are reached from Settings and quick actions, like AI accounts; the list of the drawings is not changed. Cost if wrong: two rows are added to the list later.
24. Joyfillia names each app's engine entry itself (`joybot_mail_1`, never with `__`), knows a call's app by that name, and builds Mail's card from the app's kind; Mail's send takes to, cc, bcc, subject and body only, with no attachment by path. Rejected: the name the Owner typed (it is rewritten by the engine, two names can become one, and "mail" in a name decided the card). Cost if wrong: none seen; the entry names are not shown.
25. An app's address is resolved and checked before every call, not only when added. Rejected: checking once (a name can later point at this computer). Cost if wrong: one name lookup per call. What a redirect leads to stays unchecked, and goes to the Owner.
26. In stage 5 apps are for Agents on a key only; on the plan the "Apps" chip says so. Rejected: a tool server for apps in the plan program, now (an unplanned phase). Cost if wrong: an Agent on the plan cannot read his mail until it is built.
27. A Loop is accepted only as name, prompt, schedule, timezone, model, effort, catch-up and grace, with its result kept on this computer; every other field of the engine's job is refused, and a job with no Loop's row runs under the default Budget per run. Rejected: passing the engine's job through (it can run a script or fetch an address with no guard). Cost if wrong: a Loop that needs a script waits for one the Owner makes himself.
28. A Vault key may name the one host it is for; a command that only calls that host uses it without a card. Cost if wrong: a key whose host is named wrongly asks every time.
29. A card's picture of the screen is kept with the item and removed when it leaves Done, after 30 days. Cost if wrong: one number.

## Needs the Owner

Everything else is built up to these, so each only has to be switched on.

| What | Why only he can | Built up to it |
|---|---|---|
| **Signing in to each app he connects** | His account, in his browser | The page, the levels, the guard's rules, the list of what was done, all proved with a test connector run in the tests. "Sign in" is the last press |
| **An app password for his mail** | A secret of his, made at his mail provider | The Mail connector proved against a mail server run inside the tests; the Vault field waits for his value |
| **Moving his real keys into the Vault** | His data folder, his keys | Proved on a throwaway data folder with made-up keys, forwards and back. On his: one press, "Move them into the Vault"; one press back |
| **The computer-control driver**, a new dependency | A program installed on his computer, with a task that starts it at sign-in | Phases up to 14 are built without it. The five checks, the sixth (a Low program cannot reach the driver's pipe) and the last phase wait for his yes. The driver is the engine's own pin: `cua-driver` 0.21.0, a zip for Windows checked against the hash in `pm/lock.json`. Licence: stated by its project as MIT; to be read from the zip's own licence file before it is installed, and refused if it is not MIT or Apache-2.0. Known vulnerabilities: not checked (this job had no network); to be checked against the project's advisories before install. Install effects: it unpacks a program, registers a Windows scheduled task that starts it at sign-in, and may start a helper allowed to drive other windows |
| **Reading Claude Code's and Codex's settings** | His own files (choice 8 narrows his ruling of 20 November 2026; ledger, 23 November 2026, item 1) | Built switched off: one constant in `apps_found.py` hides the button and its card and makes its door refuse; only a reviewed commit changes it, after his yes |
| **Knowing that a redirect from an app's server is not checked** | A remainder Joyfillia cannot close without editing the engine: its connector transport follows redirects (`tools/mcp_tool_transport.py`), so a server he connects can send a call on to an address on his network | The address is checked before every call (paragraph 1). The orchestrator records the remainder in known issues; he accepts it or the apps wait for an engine change |
| **If neither store holds the Vault against Low** | Only if phase 1 finds a Low program can read both the labelled files and a Credential Manager entry | Phase 1 stops and goes to him; phases 2, 7 and 8 wait |
| **Money** | None needed. A Loop on a key spends within its Budget | — |

**Windows' protected storage, without a new dependency.** Found: the standard library's `ctypes` reaches Windows' data protection (`CryptProtectData`, `CryptUnprotectData` in `crypt32.dll`) and the credential store (`CredWriteW`, `CredReadW` in `advapi32.dll`), as brief 031's launcher already reaches Windows. `pywin32` and `cryptography`, both already installed with the engine, would also do it. The `keyring` package the engine uses for its own vault is an extra that is not installed; it is not needed.

## The order of building

1. Measuring on throwaway folders: what Low can read of the Vault's files; the secret source in place at the start of a profile; a token folder labelled for no-read-up.
2. The Vault at the bottom; the guard's new kinds (which add the guard's seam, landed first); the rules for apps; the Inbox's record; Loops' rules. These start together.
3. Keys moved into the Vault; a secret by name; the Vault on screen.
4. Connected apps on screen, Mail, the chip and `@`, found on this computer.
5. The Inbox on screen; Loops on screen.
6. Joyfillia's browser, with saved logins.
7. Ask for a review.
8. Decision 0005's five checks and the sixth, then the computer, last.

[The plan](stage-5-plan.md) cuts these into phases.

## How it is known to be done

- The Owner connects his mail, sets it to read only, and an Agent asked to send from it is refused; at "Read and write" its send waits on a card naming every address in to, cc and bcc, whatever he named the app.
- A tool switched off in an app's list is refused; "What was done" lists every call with its Agent and time.
- An app paused in one conversation is refused there and used in another.
- An Agent's call to add a connector is refused; a private address in "Add by address" is refused.
- After "Move them into the Vault", no `.env` holds a model key, every key still answers its provider, and a Low script cannot open the Vault's files; "Put them back" restores every key and they still answer.
- A command using `$VAULT_<NAME>` against the entry's own host runs; one that reaches another host, pipes or prints it waits on a card; in a Loop or a Task it is refused; whatever is printed shows the scrubbed mark to the model.
- A first saved login asks once; the second use does not.
- A spend, a delete that could not be undone and a global install each wait on a card; in a Loop each is refused and noted in For your info.
- The Inbox shows Needs you, For your info and Done, and Approvals' old address opens it.
- A Loop runs on the calendar, quietly, pauses and goes on; a missed run runs once at the next start; a Loop at its Budget stops.
- Joyfillia's browser asks before personal details and a form, never opens a blocked site, and fills a saved login only on its own site.
- Decision 0005's five checks and the sixth are written down as passed; then a click by the one Agent switched on waits on a card with its picture, and is refused in a Loop and a Task.
- The fast loop and the full run pass against the baseline; the engine's folders are unchanged.

## Changed after the second reading (23 November 2026)

Brief 049's findings, each checked against the code and applied (brief 053). None was refused.

1. **A value in a command can be sent.** Paragraphs 7 and 9, the first threat row, choices 12 and 28, JF-20's three lines, the done list; plan phase 8. Each use asks unless the key names its one host and the command is one web request to it only; refused in a Loop and a Task.
2. **Two result hooks, fail-open.** Paragraph 9; plan's owner table and phases 4 and 8. One result hook, `vault.py`'s, wraps (`apps.py`) then scrubs, fails closed; values also go to the engine's exact list. Phase 8 now waits on 4.
3. **"Reads" decided by words.** Paragraph 3, JF-18, JF-19, choices 3, 4 and 5; plan phase 4. Reads only with the mark and an original name starting with a reading verb; the switch is "Ask before it changes anything"; a tool added later starts off.
4. **An app known by its typed name.** Paragraphs 1 and 2, choice 24; plan phases 4, 10a and 10b. `apps.py` names each entry (`joybot_mail_1`); Mail's card comes from its kind; Mail's send has fixed fields, no attachment.
5. **Apps on the plan.** Paragraphs 1, 4 and 13, JF-21, choices 18 and 26, "What is not in stage 5"; plan phases 11a and 12b. An Agent on the plan has no apps in stage 5; a Loop that uses an app thinks on a key; JF-21's "Check the support inbox" reads "on a key".
6. **The address checked once.** Paragraph 1, the "Adding a connector" row, choice 25, Needs the Owner; plan phase 4. Checked before every call; the redirect remainder goes to known issues and to the Owner.
7. **A job is more than a sentence.** Paragraph 13, the Loop row, choice 27; plan phase 6. Allow-list of job fields; a job with no row gets the default Budget; a test guards the private import.
8. **The browser's debugging port.** Paragraph 12, the browser row, choices 20 and 21; plan phase 13, now stopped until 8 is merged and this brief verified. A pipe, not a port; http and https only; every request and redirect checked; downloads off; Enter counts as a send; the server asks the guard; doors in `browser_api.py`.
9. **Choice 8 is the Owner's.** Paragraph 5, JF-18, choice 8, Needs the Owner, a new threat row; plan phase 11b. Built switched off by one constant in `apps_found.py`; scheme, host and path only; a query or user part is "Not yet".
10. **The Low test could pass by skipping.** The Vault threat row, Needs the Owner; plan phases 1 and 2. Re-run on the Owner's computer, a skip fails; if neither store holds, phase 1 goes to the Owner.
11. **Three owners of "sends".** Paragraphs 3 and 6, choice 16; plan's owner table and phases 3 and 4. `apps.py` owns connector kinds and replaces `_WRITING` for them; `actions.py` keeps terminal and file steps and the cards; the app's switch now decides an attended send.
12. **Seam and doors collide.** Plan's "Where the code goes", the order. Phase 3 owns the seam and merges first; 4 and 6 rebase; the browser's doors in `browser_api.py`.
13. **The driver's pipe.** Paragraph 14, the computer row, Needs the Owner, the order; plan phases 15 and 16. A sixth check: Low cannot reach the driver's pipe, or the stage stops.
14. **Notes.** (a) Paragraph 6, choice 14: deletes by a script are unseen; the history is the net. (b) Plan phase 1, question 4: a sign-in per Agent is measured. (c) Paragraph 14, choice 29: a card's picture is kept 30 days. (d) Plan phase 3: its real-app proof needs 031. (e) Plan phase 7: 031 dropped from its own wait (it comes through phase 2).
