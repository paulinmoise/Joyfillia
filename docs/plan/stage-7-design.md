# Stage 7, the online service and the first public release: the design

Status: **written for the Owner on 23 November 2026, not yet approved; corrected after the second reading the same day** (brief 051; see the foot of this page). Under it lies what was read first: [the ground](../engineering/stage-7-ground.md). The plan is [stage 7's plan](stage-7-plan.md). Stage 7 is tier 3 as a whole: accounts, payment, secrets, network calls to new places, releases.

Stage 7 ends when the Owner gives a stranger a download link, and the stranger installs Joyfillia on a clean Windows laptop, finishes a first piece of work, and can buy Pro.

The words are those of the [glossary](../GLOSSARY.md). The features are in [the features](../product/features.md): section 10, and every row marked "(7)" or "Online". The prices and limits are in [Free and Pro](../product/free-and-pro.md).

## The line this design draws

Every part of stage 7 is split in two:

- **Built and proved on this computer.** It needs no account, no money and no outward step. It is built and checked now, against a stand-in for the online service that runs on this computer and holds only what a test puts in it.
- **Ready to switch on.** It needs the Owner: an account, a key, a certificate, a domain, money, or his yes to an outward step. Everything up to that point is built, so his part is to supply one thing and run one switch.

Between the app and the online service there is **one interface**, written down once (below). The app is built against it. The real service is built against it. The stand-in is built against it. So the service can be stood up later, on whichever vendor the Owner picks, without changing the app.

## The screens

| Screen | Kind | What it is |
|---|---|---|
| Sign in | The design system only. Follows New Workspace (JF-05), a dialog over the screen | Step 1: one field "Your email" and "Send me a code". Step 2: "We sent a code to <email>. It works for 10 minutes." An 8-digit field, "Sign in", and "Send it again" (after 60 seconds). Under both: "You don't need an account to use Joyfillia." |
| Your account | **Needs a drawing** | See D1 below |
| Get Pro | **Needs a drawing** | See D2 below |
| The Free line under the Workspaces on Home, and on New Workspace | The design system only. Follows JF-04 and JF-05, where it is already drawn | "Free: 2 of 3 Workspaces". At the limit, the line reads "Free: 3 of 3 Workspaces. Get Pro for more", and "+" on the rail opens Get Pro |
| A limit met elsewhere (a sixth open Session, a fifth Agent, a fourth worker) | The design system only. Follows the message line under a Session's box (JF-07) | One sentence, for example "On Free, a Workspace has 5 open Sessions. Close one, or get Pro." with "Get Pro" |
| Joyfillia credits, on the AI accounts page | The design system only. Follows the account card on JF-10 | A row "Joyfillia credits": balance, "Buy credits" (opens the website), and before switch-on "Not available yet" |
| Credits in the model picker | The design system only. Follows the picker of stage 2 | Beside each hosted model: "about 3 credits a turn" |
| Share to the web | **Needs a drawing** | See D3 below |
| The key check's finding | **Needs a drawing**, as a second state of D3 | See D3 |
| The store, in the Library | **Needs a drawing** | See D4 below |
| A plugin came from your other computer | The design system only. Follows a card on the Approvals screen | "A plugin came from your other computer: Timer. It can: keep notes in its own box. Install it here?" with "Install" and "Not here" |
| An update is ready | The design system only. Follows the banner of stage 1, step 7 | "A new version of Joyfillia is ready. It installs when you restart." with "Restart now" and "Later". Never shown while an Agent works or an Approval waits |
| Help: memory in use, and a report to copy | The design system only. Follows the rows of Settings (`screens/Settings.tsx`) | See "Memory in use and the report" below |
| Light mode | The design system only. A switch in Settings, and a one-time card on Home | Settings: "Light mode. For a computer with 8 GB of memory: two Agents at work at once, the others wait their turn." On a computer with 8 GB or less, a card on Home the first time: "This computer has 8 GB of memory. Light mode is on, so it stays quick." |
| The website: home, and prices | **Needs a drawing** | See D5 below |
| The website: documents, privacy, terms | The design system only. Follows the website's home once drawn | Plain pages of text with the site's header and foot |
| The store's queue of things to check | The design system only. A plain web page of the service, for the person who checks | Not in the app. A list of waiting items, each with its files, what it can reach, the key check's result, "Let it in" and "Turn it away, because …" |

### D1. Your account

A page in the work area, opened from the Owner's round picture at the bottom left. The list shows Home's places. The title is "Your account". Six glass cards, one under the other, on the paper:

1. **Account.** Signed in: "Signed in as maya@greenlend.com", "Sign out", "Sign out everywhere". Not signed in: "You don't need an account. Sign in to use Pro on two computers, buy credits and publish links." and "Sign in".
2. **Joyfillia Pro.** On Free: a short table of what is used, each as words and a thin bar ("Workspaces 2 of 3", "Agents 4 of 4", "Published links 1 of 3", "Live links 0 of 1"), never colour alone; "Get Pro" and "I have a Pro code". On Pro: "Pro, yearly, until 23 November 2027", "Manage on the website", and the "Computers with Pro" list: up to two rows, each a computer's name, "This computer" on one, "Last seen today", and "Remove".
3. **Credits.** "1,840 credits", "Monthly: 2,000, renews on 1 December", "Packs: 500 left, they never run out", "Buy credits" (opens the website), and "A usual turn on the quick model costs about 2 credits."
4. **Your links.** Each published link: its title, its address, "Open", "Update", "Take down". Each live link: its title, "Ends in 1 h 12 min", "Stop now". At the foot: "1 of 3 published links on Free".
5. **Your plugins on your other computers.** One switch, and one line: "Your plugins follow you to your other computer. Keys, sign-ins and the Brain never do."
6. **At the foot, on the paper:** "Delete my account", which asks, sends a new code, and says what is deleted.

With no account and no Pro, every card shows its honest empty state. Nothing on it is sample data.

### D2. Get Pro

A dialog over whatever screen is open, the size of New Workspace (JF-05). Stella faces the front at the top left. The title says why it opened: "You've reached Free's limit of 3 Workspaces", or "Joyfillia Pro" when opened by hand. Under it, two columns, Free and Pro, with the rows of [Free and Pro](../product/free-and-pro.md): Workspaces 3 / no limit; open Sessions in each Workspace 5 / no limit; a team at work 1 Boss with 3 workers / no limit; JoyBot Agents 4 / up to 100; published links 3 / no limit; live links at once 1 / 25; computers no account needed / 2. Then three tiles side by side: "$9.99 a month", "$99 a year, two months free", "$199 once, every later version included". One line: "Refunded within 30 days." The main button: "Buy on the website" (opens the browser; nothing is paid inside the app). A quiet button: "I have a Pro code", which shows one field and "Unlock Pro". The foot: "Nothing you made is locked or deleted on Free." No yellow: a limit is not something waiting on the Owner.

### D3. Share to the web

A dialog over the Session, opened by "Share" on the preview's bar or a file's menu. Two choices at the top:

- **Publish a copy.** "A copy of this goes online, at a link anyone can open. It stays as it is until you press Update." Below: what is published (the folder or file, "12 files, 2.4 MB"), and "Publish". Afterwards: the link with "Copy", "Update" and "Take down". At the foot: "1 of 3 links on Free".
- **Show it live.** "People with the link and the password see what is running on this computer, while Joyfillia is open. It ends by itself." Below: "For" with four chips, 1 hour, 2 hours (chosen), 4 hours, 8 hours; a password, made up for the Owner and changeable ("plum-river-42"); what it shows, read from this computer when the dialog opens: "localhost:5173, run by node", so the Owner sees which program a visitor reaches; "Start". Afterwards: the link, the password, "Ends in 1 h 58 min", "Stop now".

**The second state, when the key check finds something.** Before anything leaves, the files are checked for keys and passwords. If one is found, the publish button is off, and a card lists each finding: the file and line, and what it looks like ("Looks like a key, in `config.js`, line 12"), never the value itself. Each has "Open the file". A finding that matches a key held in the Vault has nothing more: it must be removed. A finding that only looks like a key has "This is not a secret". When an Agent asks to publish, the same dialog's content appears as a card on the Approvals screen.

### D4. The store

A second shelf on the Library page of stage 4 (JF-15), drawn on a copy of it: beside Joyfillia's own shelf, "From other people". A search field and a row of kinds (Plugins, Starter kits, Design packs, Guided Sessions, Prompts). A grid of cards: icon, name, the maker's name, one line, what it can reach as small chips in plain words ("Keeps notes in its own box", "Talks to one service"), and "Free" or "Sold on the maker's site". Every card carries "Checked by Joyfillia". A card opens its page: pictures, what it does, what it can reach (the full list, in plain words), its versions, a link to the maker's page, "Install" (which leads to stage 6's question before a plugin is installed) and "Report it". The maker's page: the name, a few lines about them, and their items as cards.

### D5. The website: home and prices

**Home.** The paper and glass of the app. Stella at the top beside the name Joyfillia. One sentence: "Get real work done with AI agents, in one place." One button: "Download for Windows 11", with the version and size under it. Three blocks: "Work hands-on" (a folder, a Session, the preview), "Run a staff" (JoyBot, Missions, Approval), "The AI you already pay for" (your plan, your key, or Joyfillia credits). A picture of the app (JF-01). At the foot: Documents, Prices, Privacy, Terms.

**Prices.** The Free and Pro table and the three prices of D2. Under it, credits: the three monthly sizes, the two packs, the starter credit, and "What a usual turn costs" per model. Every number is read from [Free and Pro](../product/free-and-pro.md) when the site is built.

## Part by part: built here, and ready to switch on

### 1. An account (sign in with a code sent by email; optional)

- **Built and proved here.** The Sign in dialog and Your account; the add-on's calls for the code, sign in, sign out, sign out everywhere and delete; the account's token kept in the Vault (stage 5), never on the screen, in a file or a log; the app working fully with no account. Proved against the stand-in: a code read from the stand-in's outbox file, five wrong codes lock the request, sign out removes the token.
- **Ready to switch on.** The real service (its host, chosen by the Owner), and an email sender with the Owner's domain. **Switch:** the service's address is written into the release build, and the email sender's key goes into the service's secret store (never into this repository).

### 2. Free and Pro, with payment

- **Built and proved here.** The limits of Free, counted in the add-on (`licence.py`): 3 Workspaces, 5 open Sessions in each, 1 Boss with 3 workers, 4 Agents with the Chief of Staff. Workspaces and teams are refused at the add-on's own doors. Sessions and Agents are started by the plugin through the engine (`hiring/hire.ts`, [the ground](../engineering/stage-7-ground.md), section 1), so for them the plugin asks `licence.py` before the step: a check, not a wall, which choice 5 accepts. The published and live link limits, checked by the service and shown by the app. The Free line on Home and New Workspace; Get Pro; the Pro code; a Pro token checked on the computer (signed by the service with the Pro key, checked by `signing.py`, tied to this computer, works 30 days without a connection); two computers, with "Remove"; a move to a third computer at most once in 7 days for a code, the computer that loses Pro told why. Proved against the stand-in with signing keys made for each test run.
- **Ready to switch on.** A payment company account, the website's checkout pages, receipts and refunds (the payment company's), and the service's signing keys (see "Signatures", under the interface). **Switch:** the payment company's keys and callback secret go into the service's secret store; the public halves of the signing keys go into the release build's install stamp; the website's "Buy" buttons get the checkout addresses. A first purchase and refund in the payment company's test mode, then one real purchase by the Owner, refunded.

### 3. Credits for hosted models

- **Built and proved here.** "Joyfillia credits" as one more AI account; the model picker's credits per usual turn; a turn on credits priced from what the service charged, counted in the Budgets at $0.01 a credit; a Budget reached pauses the Agent as today. Proved in tests against the stand-in, whose models endpoint answers only in tests. On the real app the row reads "Not available yet" until switch-on.
- **The path of a turn on credits.** The engine calls the model itself, as it does any provider; the add-on does not sit in the turn. So: (1) the credits account is a provider entry in the engine's settings whose address is the release's service address; the add-on (`online.py`) writes that entry from the address it was handed at every load, and the guard asks before an Agent changes it (the same rule as the update settings, part 8). (2) The credits token reaches the engine only through stage 5's secret source, never `.env` or `config.yaml`. (3) The engine prices a call from its token counts (`guard.py:149-164`); no field carries the credits charged. So the service answers each turn with its request id, and `books.py` reads the credits charged back by that id (`GET /v1/credits/charges`) and replaces the engine's estimate for that call. Stated plainly: between loads, a writer of the data folder can point the entry elsewhere; what it can take is one credits token, good for a day and for the models only, which "Sign out everywhere" ends.
- **Ready to switch on.** An account with a model marketplace or model companies, with money on it; the Owner's reading of their terms for selling usage inside an app; the payment company (part 2). **Switch:** the marketplace key goes into the service's secret store; the list of offered models and their credit prices is set in the service; the row in the app turns on by itself when the service says credits are open.

### 4. Published links

- **Built and proved here.** Share to the web, Publish a copy, Update, Take down; the key check first; the files packed on the computer and sent to the stand-in; Free's 3 links; an Agent's publish waits on the Approvals screen. Proved against the stand-in, which serves the published copy on this computer's own address.
- **Ready to switch on.** Storage for the copies on a web address of their own, kept apart from the service's address, and the Owner's yes to publish anything at all. **Switch:** the storage's address and key go into the service; the release build knows the pages' address.

### 5. Live links

- **Built and proved here.** Show it live: the add-on connects outward to the service and passes a visitor's request, after the password, to the one address of the preview on this computer and nothing else; it ends at its time or at "Stop now". "The preview's one address" is the loopback address and port of what the Session's preview shows, most often an Agent's development server; the dialog and an Agent's Approval card both name the port and the program listening on it before "Start". The password is checked by the service: the app sends it once, over https, when the link opens; the service keeps only a slow salted hash of it, and five wrong tries close the link. Proved against the stand-in's relay on this computer, with a measured page load.
- **Ready to switch on.** The relay on the real service, under the service's domain. **Switch:** none beyond the service; the relay ships with it.

### 6. The store

- **Built and proved here.** The store's tab in the Library, an item's page, a maker's page, Report it; installing an item only when the service's signature (with the store key, which is not the Pro key, checked by `signing.py`) and the package's fingerprint match; then a plugin through stage 6's question before install, and a skill, starter kit, design pack, guided Session or prompt through stage 4's "Add to" a Workspace, which shows exactly what it adds. The queue of things to check, as a page of the stand-in. Proved with packages the test makes and signs itself.
- **Ready to switch on.** The real service, and a person to check every item before it appears (the Owner at first). **Switch:** the store opens on the service; the Owner names who checks.

### 7. Sync, and sharing a plugin with named people

- **Built and proved here.** A person's own plugins sent to the service after the key check, and offered on their other computer with a card that installs nothing until the Owner says yes there. Sharing a plugin with named people by their email. Never keys, sign-ins or the Brain. Proved with two data folders on this computer as two computers.
- **Ready to switch on.** The real service. **Switch:** none beyond the service.

### 8. A signed installer, with updates

- **Built and proved here.** Joyfillia's own publisher name, update feed, link scheme `joyfillia:` and titles in the release build, under `JOYBOT:` markers. The link scheme is not only the build config's: the running app registers `hermes:` itself at every launch (`electron/main.ts:17357-17359`, `electron/deep-link-protocol.ts`) and the package's manifest names `hermes://copilot-key` (`scripts/before-build.mjs:123`); all three are changed, marked and tested, so a Joyfillia install never takes the engine maker's links on a computer that has both. The publisher: the engine's build reads the engine maker's (`OUT_OF_STORE_PUBLISHER`, `scripts/msix-shared.mjs:44`, used at `electron-builder.config.cjs:252`); Joyfillia's build sets its own from `identity.cjs` under a marker and leaves `scripts/` untouched. The package's Name and Publisher make its identity, and the real Publisher is known only from the signing identity (Needs the Owner 5 and 6); until then the identity file holds a placeholder that fails a release build, and every test build uses a test Name, so a test install never shares Joyfillia's identity. The add-on inside the package, copied into a new data folder at first start. A package built here and signed with a test certificate made on this computer and trusted only here for the trial, then removed. Installed, started, a first run done. Two versions built; the newer one found and installed through a feed read from this computer's own address.
- **Where an update may come from.** Today the app builds the descriptor's address from `config.yaml`'s `updates.desktop_feed_base_url` (`electron/main.ts:3667`), downloads it, and opens it in Windows' App Installer with no check of what it names (`electron/updater/app-installer.ts:188`; `electron/app-installer-file.ts:10`, "Windows verifies the referenced package, not this file"). App Installer then installs any package signed by any certificate the computer trusts. Two rules stop that. (1) A release build ignores `updates.desktop_feed_base_url`: its feed address is the constant of its install stamp (one marked change in `resolveDesktopFeedBaseUrl`). The setting is honoured only by a build stamped non-release, which is how the trial below runs. The same rule holds for the Mac updater, which reads the same setting (`main.ts:3492`). (2) Before App Installer is opened, the descriptor is checked: its main package's Name and Publisher equal the release identity, its address is the feed's own, and it adds nothing else, as the engine already does for its pinned channel (`electron/updater/channel-windows-host.ts:9-60`). A refused descriptor is never opened. The guard asking before an Agent writes the update settings (phase 7e of the plan) is a second layer, not the stop.
- **The trial of a forged update.** Both test certificates are trusted for the trial, so a refusal is for identity, not trust. The second has a different subject. Three forgeries are offered: a package of Joyfillia's test Name signed with the second certificate; a descriptor naming a package of another Name; a descriptor naming another Publisher. Each refusal, the app's or Windows', is recorded word for word.
- **Ready to switch on.** A code-signing certificate in the Owner's name or his business's, the package's Name and Publisher fixed once from it, and a public place for the downloads and the feed. **Switch:** the signing service's details go into the build computer's environment, never into this repository; the identity file gets the real Name and Publisher; the release build is made with the public feed address; the first signed package is uploaded with the Owner's yes. A Publisher changed after the release would leave every install without updates, so it is fixed once.

### 9. The website

- **Built and proved here.** Home, Prices, Documents, Privacy and Terms as plain files in the design system, served from this computer's own address for the check. Every number read from Free and Pro; every link checked; no other product named. Privacy and Terms are drafts for the Owner.
- **Ready to switch on.** A domain, a host for the files, and the Owner's yes to the Privacy and Terms words (and a lawyer's reading, if he wants one). **Switch:** the files are uploaded to the host and the domain pointed at it.

### 10. The two letters

- The record says what they are: one to Anthropic and one to OpenAI, about a public product that starts a person's own vendor program on that person's plan, and whether a staff of Agents on one plan is ordinary use ([the ground](../engineering/stage-7-ground.md#10-the-two-letters)).
- **Built here:** the notice the app reads from the service, so a vendor program can be switched off for everyone at once if a vendor says no (stage 2's switch is per Company). It is signed with the notice key, carries a serial and an end date, and a notice with a serial lower than one already seen is ignored, so an old notice cannot be replayed to undo a newer one. Proved with signed notices against the stand-in.
- **The Owner's.** He sends the letters before the first public release. This design does not write them.

### 11. The broker for many connected apps

- **Built here:** the place in the interface (connect an app, call it), and in the stand-in, so stage 5's Connectors page can show broker apps beside its own. A broker call is a send, so Approval and each app's limits from stage 5 apply.
- **Ready to switch on, after the release.** A broker vendor holds the person's sign-ins to those apps on its servers. That is a new kind of data online, and the release does not wait for it.

### 12. The check for keys and passwords before anything leaves

- **Built and proved here, entirely.** One module of the add-on (`secretscan.py`) packs what is to leave and checks the packed bytes, and the sender sends exactly those bytes. So a file an Agent changes after the check is not what goes out. Packing refuses links, junctions, hard links and alternate data streams, so nothing from outside the folder is taken. The check reads every byte; nothing is skipped by its name or its first bytes. Archives (zip, and what is built on it: docx, xlsx, pptx) are opened and each file in them checked; compressed streams in PDF and PNG are opened and checked. Pictures are let through only when their structure is read to its end mark by the standard library with nothing after it. Any other binary file is refused with "Joyfillia cannot check this kind of file". It looks for shapes of keys, the JWT shape, a plan's sign-in tokens by their shapes, `NAME=value` lines for secret names, `.env` files, and, once stage 5 is in, every value held in the Vault, matched exactly through the Vault's match call (see "What it stands on"). It reports the file, the line and the kind, never the value. Tests plant made-up key shapes, a PNG header followed by a key, a zip holding a `.env`, and a junction to the data folder, and check each is found or refused and never printed.

### 13. Memory in use, and a report to copy when something breaks

- **Built and proved here, entirely.** In Settings, under Help: "Memory in use: Joyfillia 820 MB, the engine 410 MB, 2 Agents at work (Stella 310 MB, Frank 290 MB). In all 1.8 GB of 16 GB." and "Copy a report". The report is made on the computer and put on the clipboard. It is built from named fields only: versions, memory, settings that are not secret. The engine's logs hold tool results (`agent/tool_executor.py:1101`), so log lines are left out unless the Owner asks for them; then they are shown to him in full before copying, after the key check and the engine's own removal called with `force=True` (the removal can be switched off by config otherwise, `agent/redact.py:104-111`). Without log lines it holds no words of a conversation, no Memory, no file. It is never uploaded. "Copied. Paste it in a message to whoever helps you. It holds no keys and no words of your conversations."

### 14. Light mode for an 8 GB laptop

- **Built and proved here.** The switch; on by default at 8 GB or less; at most two Agents at work at once (the Chief of Staff and one more), the others waiting their turn with a line that says so; the preview's page put to sleep when its tool is hidden; keyword search, as today. Memory written down on this computer with light mode on.
- **Needs the Owner:** an 8 GB laptop for the real check. It can be the second laptop of proof 8.

### 15. An install from nothing, the eight proofs, and 100 Agents

- **Built and proved here.** 100 Agents registered on a data folder made for it, with the app still usable: Home draws in under 5 seconds, an Agent opens in under 2, memory written down. Proofs 1 to 6 run again on the release build. An install from nothing rehearsed on a clean Windows on this computer (the Windows feature that gives a throwaway desktop), if the Owner says yes to turning it on.
- **Needs the Owner.** Proof 7 is stage 3's proof workflow, on his plan. Proof 8 needs a second Windows laptop, from nothing to a first finished piece of work, timed.

## Every row, and where it is

| Row of the features | Where |
|---|---|
| Memory in use, and a report to copy (7) | Part 13, built here |
| Joyfillia's own hosted models, paid with credits; a starter credit (Online, 7) | Part 3, built here, ready to switch on |
| A check for keys and passwords before anything is published (7) | Part 12, built here |
| Many hundreds of apps through one broker (Online, 7) | Part 11, ready to switch on after the release |
| An Agent's own computer in the cloud (After release) | Stage 8 |
| The store; a page for each maker; report a plugin (Online, 7) | Part 6 |
| Share a plugin with named people; plugins follow a person (Online, 7) | Part 7 |
| Makers are paid from the store itself (After release) | Stage 8 |
| Publish a page or a note; update; take down (Online, 7) | Part 4 |
| Show something running through a link, for a few hours, with a password (Online, 7) | Part 5 |
| Drive a Session and answer an Approval from the phone (After release) | Stage 8 |
| A phone paired with the app; a phone app (After release) | Stage 8 |
| Speak instead of typing; replies read aloud (After release) | Stage 8 |
| A Mac version (After release) | Stage 8 |
| Section 10: Account | Part 1 |
| Section 10: Free and Pro (limits, a code on two computers, payment, receipts, refunds) | Part 2 |
| Section 10: Credits | Part 3 |
| Section 10: Links | Parts 4 and 5 |
| Section 10: Store | Part 6 |
| Section 10: Sync | Part 7 |
| Section 10: Updates | Part 8 |
| Section 10: Connectors | Part 11 |
| Section 10: Website | Part 9 |
| The roadmap's stage 7: the two letters are sent | Part 10, the Owner's |
| Open work: light mode for an 8 GB laptop | Part 14 |
| Open work: an install from nothing on a second laptop | Part 15 |
| Open work: the eight proofs, run again before the release | Part 15 |
| Open work: 100 Agents registered, the app still usable | Part 15 |

## The interface between the app and the online service

**One module of the add-on makes every call the add-on makes**: `joybot-engine/addon/joybot/online.py`. The screens never call the service; they call the add-on's own doors, as today. One call is not the add-on's: a turn on credits (`/v1/models/…`) is made by the engine itself, as to any provider (part 3). Every call is https, JSON, with a time limit, and carries the app's version.

**Where the service's address and keys come from.** The add-on cannot read the app's install stamp (it is compiled into the app's main bundle, `electron/install-stamp.ts:1-10`), and it runs from a writable copy in the data folder (`joybot-engine/install.py:1-8`). So the app hands the add-on, in the engine's environment at spawn (`electron/backend-env.ts`, marked), three things from its stamp: whether this is a release build, the service's address, and the public keys by purpose. `online.py` accepts a different address only when the flag says non-release, and only this computer's own address: that is how the stand-in is reached. The engine loads the data folder's `.env` over its environment (`hermes_cli/env_loader.py:652-659`), so `online.py` refuses all three values, and goes offline with a sentence, when that file names them. Stated plainly: signatures defend against the network and the service; they do not defend against a program that can write the data folder, which can change the add-on itself.

**Signatures.** One module checks every signature: `signing.py`. There is a key for each purpose, Pro tokens, notices and store packages, and the store key is not the Pro key. Each signed thing names its purpose, its key's id, a serial and an end date; a key is checked only for its own purpose, so a Pro token cannot pass for a notice. A key is replaced by shipping the next one in a release before the old one is retired. Keys come in the install stamp, as above.

The written contract lives in `joyfillia-online/contract/`, with tests that run against any address: the stand-in today, the real service at switch-on.

| Call | What it carries | What comes back |
|---|---|---|
| `POST /v1/account/code` | an email, this computer's name (40 characters at most, letters, digits and `-_. ` only; anything else is left out of the email) | a request id. The same answer whether or not the email has an account. At most 3 codes for an email in an hour and 10 from one address; at most 20 wrong tries for an email in a day |
| `POST /v1/account/sign-in` | the request id, the code, this computer's id | an account token, the email |
| `GET /v1/account` | the account token | email; Pro and its computers; credits; links used |
| `POST /v1/account/sign-out` | the token; "everywhere" or not | done |
| `POST /v1/account/delete` | the token and a fresh code | done; the service deletes the account and everything it holds for it |
| `POST /v1/pro/activate` | a Pro code or the account token; this computer's id and name | a Pro token signed with the Pro key. A third computer moves Pro at most once in 7 days for a code; the computer that loses it is told why at its next renewal |
| `POST /v1/pro/renew` | the Pro token, this computer's id | a new Pro token, or "not Pro any more" |
| `POST /v1/pro/release` | the Pro token, a computer's id | done |
| `GET /v1/credits/prices` | nothing | each offered model and its credits per usual turn |
| `POST /v1/credits/token` | the account token, this computer's id | a credits token that can only call the models, for a day |
| `POST /v1/models/…` (called by the engine, not `online.py`) | the credits token, and the turn: what the model must read | the model's answer, the tokens used, a request id |
| `GET /v1/credits/charges` | the account token; request ids | the credits charged for each |
| `POST /v1/links/publish`, `PUT`, `DELETE /v1/links/{id}`, `GET /v1/links` | the account token; for publish and update, the packed files (25 MB at most) and a title | the link; the list |
| `POST /v1/live/open`, `DELETE /v1/live/{id}` | the account token, the hours, the password (kept by the service only as a slow salted hash) | the link |
| `GET /v1/live/{id}/next`, `POST /v1/live/{id}/answer` | the live link's ticket; a visitor's request, an answer | the next visitor request |
| `GET /v1/store/items`, `/items/{id}`, `/items/{id}/package`, `/makers/{id}` | a search; nothing personal | items; a package with the service's signature |
| `POST /v1/store/report` | an item's id, a reason | done |
| `POST /v1/store/submit` | the maker's account token, a package that passed the key check | in the queue |
| `GET`, `PUT`, `DELETE /v1/sync/plugins/{name}`; `POST /v1/share/plugin` | the account token; a plugin's package that passed the key check; for sharing, emails | the list; done |
| `POST /v1/broker/connect`, `POST /v1/broker/call` | the account token; an app's name; an action and what it needs | a sign-in address; the result |
| `GET /v1/notices` | nothing but the app's version | a list signed with the notice key, with a serial and an end date: vendor programs switched off for everyone, the lowest version still served |

**What it never carries.** A person's keys or anything in the Vault. A plan's sign-in. The Brain, or any Memory. A Workspace's files, except what the Owner publishes, syncs or submits, after the key check. Usage statistics: none are collected. No device fingerprint: this computer's id is a random number made at install, used only for Pro and credits.

**One honest exception.** On credits, the turn's words go through the service to the model company, as on a key they go to the provider. The service passes them on and keeps no copy; it keeps the tokens counted and the credits charged.

**The download feed is not an interface call.** Windows' own installer reads the feed's files from the download host; the add-on is not involved.

**The stand-in.** `joyfillia-online/standin/` is a small service on the standard library that does what the contract says, on this computer's own address, with an empty database in a temporary folder. It starts empty for every test. Email goes to an outbox file the test reads; payment callbacks are signed with a secret made for that run; the models endpoint answers only in automated tests. It is never reachable from a release build (above). When the real app is run from source against it for a check, a line at the top of Your account reads "Test service on this computer", and what shows is only what the person doing the check typed. So no sample data reaches a screen.

## The threat model

| What could be abused | Who, and what they gain | What stops it | How it is proved |
|---|---|---|---|
| **An account by email code** | Someone who guesses or steals a code takes an account: its Pro, credits, links. Or someone uses Joyfillia's own sender to mail a stranger words of their choosing | 8 digits, 10 minutes, 5 tries, then a new code; at most 3 codes for an email in an hour, 10 from one address, 20 wrong tries for an email in a day; codes kept only as a hash; the same answer for any email, so accounts cannot be listed; the email names the computer that asked only when its name is 40 characters of letters, digits and `-_. `, and otherwise leaves it out; tokens are random, kept hashed on the service and in the Vault on the computer; "Sign out everywhere" | Contract tests against the stand-in: the sixth try fails, the fourth code in an hour is refused, a computer name with a link in it is not in the outbox's email, the answer for an unknown email is the same, a token is unreadable in the service's database |
| **The Pro code on two computers** | A code shared on a forum unlocks Pro for everyone; or someone with a leaked code throws the buyer off again and again by moving it | A code is bound to two computers' ids; a third asks to move it, and the oldest loses it, at most once in 7 days for a code, and that computer is told why; the buyer can renew the code from the purchase email, which ends the old one; Pro tokens are signed with the Pro key and checked by `signing.py`; renewal every 7 days, 30 days without a connection. Stated plainly: a person who changes the app's code can skip any check on their own computer. That is accepted; nothing more is spent on it | Tests: a third computer moves Pro; a second move inside 7 days is refused; a renewed code ends the old one; a token edited by one byte is refused; a token past 30 days falls back to Free with nothing lost |
| **Payment callbacks** | A forged "paid" message gives Pro or credits for nothing; a replayed one gives them twice | Only the payment company's callbacks change Pro or credits, checked by their signature with the secret in the service; each event counted once by its id; amounts read from the event, never from the app; the app never says "I paid"; a refund or chargeback takes Pro or credits back | Contract tests: an unsigned callback is refused; the same event twice credits once; a refund removes Pro |
| **Credits** | A stolen credits token, or misuse of the starter credit, runs up model costs. Or the credits provider's address in the engine's settings is changed, and the token goes elsewhere | The add-on writes the provider's address from the release's address at every load, and the guard asks before an Agent changes it; the token reaches the engine only through stage 5's secret source; credits held only on the service; each turn reserves its largest cost first and settles after; the credits token can only call the models and lasts a day; a daily cap per account ($5 unless raised on the website); the starter credit once per account and per computer id, on the quick model only, ending after 30 days; disposable email domains get no starter credit | Contract tests: a turn larger than the balance is refused before the model is called; a second starter credit on the same computer is refused. Add-on tests: a changed address is written back at load; an Agent's write to it waits for the Owner; the token is in no file |
| **A published page that holds a key** | A key in a page reaches the whole internet; or a file from outside the folder, or one changed after the check, goes out | The key check runs on the packed bytes that are sent; links, junctions, hard links and streams are refused; archives are opened; an unknown binary file is refused; a value held in the Vault can never be waved through; pages are only files (no code runs on the service), on an address of their own, so a page cannot read the service's sign-ins | Tests: a planted key shape blocks publishing; a PNG header followed by a key, a zip holding a `.env` and a junction to the data folder are each caught; the report never contains the value |
| **A live link to the Owner's computer** | A visitor reaches the engine's own address on this computer and drives the Agents, or another program | The add-on connects outward; nothing is opened on the computer; it passes requests only to the preview's one address and port, chosen when the link starts and shown with the program listening on it, never the engine's address and never another port; a password always, checked by the service against a slow salted hash, five wrong tries close the link; 8 hours at most; "Stop now"; on Free one at a time; an Agent that wants one asks on the Approvals screen | Tests: a request for the engine's port, or with a changed host name, is refused; a wrong password five times closes the link; the link ends at its time |
| **The update feed** (a forged update) | Someone who controls the feed, or the data folder's settings, installs their own program as Joyfillia | A release build ignores the feed setting in `config.yaml` and reads only the feed address of its install stamp, on Windows and on the Mac; before App Installer is opened, the descriptor's Name, Publisher and address are checked against the release identity, and a refused one is never opened; the signing key is held by the signing service, never as a file; the feed is https. A second layer: the guard asks before an Agent writes the update settings | The trial on this computer, with both test certificates trusted: a package of Joyfillia's test Name signed by the second, a descriptor naming another Name and one naming another Publisher are each refused, word for word; a release-stamped build ignores a feed setting written in `config.yaml`; the guard's test |
| **A program that writes the data folder** | Anything running as the person (a program an Agent wrote, a harmful plugin outside its box) changes the add-on, its settings or `.env`, and so the service's address or the keys it checks with | The release values come from the app's install stamp, handed at spawn; `online.py` refuses them when the data folder's `.env` names them. Beyond that, nothing on this computer stops it: the add-on runs from the data folder. Signatures defend against the network and the service, not against this writer | A test: `.env` naming the address makes `online.py` refuse to call, with its sentence |
| **A replayed or swapped signature** | An old notice undoes a vendor "off" or forces a lowest version; a Pro token is passed off as a notice | `signing.py`: a key per purpose, key ids, serials, end dates; a serial lower than one seen is ignored; the store key is not the Pro key | Tests: an old notice after a newer one is ignored; a Pro token offered as a notice is refused; an expired notice is ignored |
| **Sync** | Someone with a stolen account token pushes a harmful plugin to the person's other computers | Nothing installs from sync without the Owner's yes on that computer, after stage 6's question shows what it can reach; packages carry their fingerprint; sync carries plugins only, after the key check | Tests with two data folders: a synced plugin waits for the yes; a changed package is refused |
| **The store** | A maker uploads a harmful plugin | A person checks every item before it appears; the key check on submission; stage 6's box and question before install; Report it; the service signs what it lets in and the app checks the signature | Tests: an unsigned or changed package is refused |
| **A skill or guided Session from the store** | Its words are read by an Agent as instructions (stage 4), so a harmful one tells Agents to send, spend or delete | A person reads every word before it appears; adding it is the Owner's own press, which shows exactly what it adds; an Agent's write among a Workspace's skills waits for the Owner (stage 4); Approval and the Budgets still stand before any send, spend or delete | Tests: an item changed after it was checked is refused; adding needs the Owner's press |
| **The service's own data** | A break-in reads emails and payments | The service holds only email, Pro, credits, links, store items and synced plugins; no card numbers (the payment company holds them); secrets in the host's secret store; personal data deleted with the account; logs without personal data | The contract tests check what each call stores; a review of the real service before switch-on |

## Choices made for the Owner

Each is a line ready for the [ledger](../decisions/ledger.md).

1. Ruling (made for the Owner): every call the add-on makes to the online service is made by one module, `online.py`; the screens reach it through the add-on's doors. A turn on credits is the one call the engine makes itself, to a provider entry whose address `online.py` writes. Rejected: calls from the screens (tokens would sit in the window's storage); calls from the engine app's main process (outside Joyfillia's two places). Cost if wrong: one module to move.
2. Ruling (made for the Owner): the service is built contract first: a written contract, a stand-in on this computer and tests that run against both, so the vendor is chosen later without changing the app. Rejected: building on a vendor first (the app would wait for the Owner's accounts). Cost if wrong: the stand-in drifts from the real service; the same contract tests run against both to stop that.
3. Ruling (made for the Owner): an account stays optional; Pro is unlocked with a code that needs no sign-in, and signing in also shows Pro. Rejected: Pro only with an account. Cost if wrong: support questions about lost codes; the code is also sent by email at purchase.
4. Ruling (made for the Owner): when Pro ends, nothing stops, is hidden or deleted; only making more than Free allows is refused until the count is under the limit. Rejected: locking what is over the limit. Cost if wrong: a person keeps ten Workspaces without paying; it is the "easy yes" the pricing asks for.
5. Ruling (made for the Owner): Free's limits are held on the computer and are not defended against a person who changes the app. Rejected: an online check at each start (it breaks the app without a connection and makes the account required). Cost if wrong: some people skip the limits.
6. Ruling (made for the Owner): a monthly or yearly Pro token is signed by the service, tied to a random computer id, renewed every 7 days and valid 30 days without a connection; a third computer moves Pro after asking, at most once in 7 days for a code, and the computer that loses it is told why; the buyer can renew the code from the purchase email. Rejected: a check at every start; a code with no limit on computers; moves with no limit (a leaked code could throw the buyer off again and again). Cost if wrong: a person offline for more than 30 days is on Free until online again, with nothing lost. Whether the same 30 days applies to the lifetime price is the Owner's (Needs the Owner 11).
7. Ruling (made for the Owner): 100 credits for each dollar paid; one credit buys $0.008 of the model company's price, so a fifth stays with Joyfillia. The monthly sizes give 2,000, 5,000 and 10,000 credits; the packs 1,000 and 2,500. The starter credit is 50 credits, once, on the quick model only, for 30 days. In the Budgets, a credit counts $0.01. Rejected: credits priced per model (harder to read). Cost if wrong: one number in the service.
8. Ruling (made for the Owner): on credits the service passes a turn's words to the model company and keeps no copy. Rejected: keeping them to improve the service (against "usage statistics: none"). Cost if wrong: a misuse is harder to investigate; the counts are kept.
9. Ruling (made for the Owner): published copies are served from an address of their own, apart from the service's, as files only, 25 MB at most. Rejected: one address for both (a page could reach the service's sign-ins). Cost if wrong: one more address to buy.
10. Ruling (made for the Owner): a live link lasts 2 hours unless set to 1, 4 or 8, always has a password, and reaches only the preview's one address. Rejected: no password (anyone with the link reaches this computer). Cost if wrong: a longer demo needs a new link.
11. Ruling (made for the Owner): the key check blocks publishing, sync and store submissions; it runs on the packed bytes that are sent; a value held in the Vault can never be waved through; a finding that only looks like a key can be, by the Owner, one at a time; a binary file it cannot read is refused, and pictures pass only when their structure reads to the end. Rejected: a warning only; skipping binary files by their first bytes (anything can follow a picture's header). Cost if wrong: a false finding needs one press; a PDF or file of an unusual kind cannot be published until it is taken out.
12. Ruling (made for the Owner): nothing synced or shared installs without the Owner's yes on that computer. Rejected: silent install of one's own plugins. Cost if wrong: one press per plugin per computer.
13. Ruling (made for the Owner): the report to copy is made on the computer from named fields, has keys removed, holds no conversation, Memory or file, and is never uploaded; log lines are added only on the Owner's press, shown to him in full first, after the key check and the engine's removal with `force=True`; the engine's own share command is never used. Rejected: an upload button; the last log lines by default (they hold tool results). Cost if wrong: the Owner pastes it himself, and a helper sometimes asks for the log lines.
14. Ruling (made for the Owner): light mode is on by default at 8 GB or less and allows two Agents at work at once. Rejected: a fixed limit for every computer. Cost if wrong: a person with 8 GB waits more; the switch turns it off.
15. Ruling (made for the Owner): the installer is Windows' own package format with its own update feed, as the engine's app builds it; Joyfillia's publisher, feed and link scheme `joyfillia:` are set under `JOYBOT:` markers, in the build config and in the three places the running app and its manifest name the scheme; the engine's `scripts/` are not edited. Rejected: a classic setup program (untested in this fork). Cost if wrong: a person on a managed work computer that forbids such packages cannot install.
16. Proposed to the Owner (Needs the Owner 2; ledger, 23 November 2026, (4)): two new folders of Joyfillia's own: `joyfillia-online/` (the contract, the stand-in, the service, the website) and `joyfillia-release/` (Joyfillia's packaging steps, which call the engine's scripts without editing them), and two rows in the folder map of `CLAUDE.md`. Until his yes they are built as `joybot-engine/online/` and `joybot-engine/release/`, where Joyfillia's code already may live; this design and its plan name them by their proposed names. Rejected: keeping them in `joybot-engine/` for good (that folder is the add-on). Cost if wrong: two folders moved once.
17. Ruling (made for the Owner): the first public release does not wait for the broker; it is switched on after. Rejected: holding the release for it. Cost if wrong: the long tail of apps comes later; stage 5's Connectors cover the common ones.
18. Ruling (made for the Owner): a vendor program can be switched off for everyone by a notice signed by the service, read at start and once a day. Rejected: switching it off only by an update (too slow after a "no"). Cost if wrong: one read a day to the service, carrying only the version.
19. Ruling (made for the Owner): the live link's connection in the add-on uses only the standard library (a waiting https request). Rejected: the engine's bundled library for open connections (its licence is outside MIT and Apache-2.0). Cost if wrong: a live page is slower; it is measured in its phase.
20. Recorded in the ledger (23 November 2026): signatures (Pro tokens, store packages, notices) are checked in `signing.py` with the cryptography library already installed with the engine (Apache-2.0). It is not a new dependency and needs no yes. Rejected: writing signature checks by hand. Cost if wrong: a row in [licences](../engineering/licences.md).
21. Ruling (made for the Owner): the first public release is version 1.0.0 of Joyfillia; the engine's release stays pinned and is named only in the engineering notes. Cost if wrong: one number.
22. Ruling (made for the Owner, after the second reading): a release build ignores `updates.desktop_feed_base_url` in `config.yaml`, on Windows and the Mac, and reads its feed address only from its install stamp; before App Installer opens a descriptor, the app checks that it names Joyfillia's Name and Publisher at the feed's own address and adds nothing else. The setting is honoured only by builds stamped non-release, for the trial. Rejected: trusting Windows to refuse (it installs any package signed by any trusted certificate); the guard alone (a tripwire, and blind outside a Workspace). Cost if wrong: a person cannot point a release at a mirror; one marked change brings the setting back.
23. Ruling (made for the Owner, after the second reading): every test build carries a test Name, and the identity file's Publisher is a placeholder that fails a release build until the Owner's signing identity exists. Rejected: building with the engine maker's publisher until then (an install would claim another maker's identity). Cost if wrong: none beyond one line to change.
24. Ruling (made for the Owner, after the second reading): the app hands the add-on, at spawn, whether it is a release build, the service's address and the public keys, from its install stamp; `online.py` refuses them when the data folder's `.env` names them. Rejected: constants in the add-on's own files (they live in the writable data folder). Cost if wrong: one marked change in the app's environment builder.
25. Ruling (made for the Owner, after the second reading): one module, `signing.py`, checks every signature, with a key per purpose (Pro, notices, store), key ids, serials, end dates, and rotation by shipping the next key in a release. Rejected: one key for all three, checked in three places. Cost if wrong: a key rotation waits for a release.
26. Ruling (made for the Owner, after the second reading): on credits, the add-on writes the credits provider's address from the release's address at every load and the guard asks before an Agent changes it; the token reaches the engine only through stage 5's secret source; the credits charged are read back from the service by request id into `books.py`. Rejected: putting the add-on in the path of every turn (it would have to proxy the engine's calls). Cost if wrong: a changed address between loads can take one day's credits token.
27. Ruling (made for the Owner, after the second reading): the sign-in email names the computer only when its name is 40 characters at most of letters, digits and `-_. `; at most 3 codes for an email in an hour, 10 from one address in an hour, 20 wrong tries for an email in a day. Rejected: any name the caller sends (Joyfillia's sender would carry anyone's words). Cost if wrong: a person with an unusual computer name sees no name in the email.
28. Ruling (made for the Owner, after the second reading): a live link's password is sent once, over https, when it opens; the service keeps only a slow salted hash and checks each visitor, closing the link after five wrong tries; the dialog and the Approval card name the port and the program behind it. Rejected: the app sending a fast hash (it can be tried offline by whoever reads the service's data). Cost if wrong: none.

### The vendors: two options each, a recommendation, the choice his

Costs are rough, from general knowledge on 23 November 2026, and are read on the vendor's own page on the day of his yes. No vendor's code goes inside the app.

| What | Option A | Option B | Recommended |
|---|---|---|---|
| Where the service runs | Cloudflare Workers with its database (D1) and storage (R2): no server to look after, about $5 a month to start. Its development tool (wrangler, MIT or Apache-2.0) is a new dependency for builders | One rented server (for example Hetzner Cloud), about $5 to $10 a month, running the stand-in's code made strong; someone must keep its system up to date | **A**, because nobody has to look after a server, and the engine's feed layout already expects that storage |
| Downloads, the update feed, published copies | Cloudflare R2 storage: no charge for downloads, about $0.015 per GB stored a month | Releases on the code host: free, but the repository's releases must be public | **A**, same reason; the engine's config already supports it |
| Payment | Paddle, which sells on Joyfillia's behalf and handles sales taxes worldwide, receipts and refunds: about 5% + $0.50 a sale | Stripe: about 2.9% + $0.30 a sale, plus its tax product; the Owner registers for sales taxes himself where needed | **A**, because the country of the business is not known and taxes are the larger risk for one person. Cost if wrong: stage 8's payouts to makers need a payment company that pays others, which A does not; that would add B then |
| Email for codes | Postmark: about $15 a month for 10,000 emails, known for emails that arrive | Amazon SES: about $0.10 per 1,000 emails, more to set up | **A**, for codes that arrive |
| Code signing | Azure Trusted Signing: about $10 a month, the identity checked by the vendor; open only to some countries and business ages | A certificate from a certificate authority, held on a cloud key: about $200 to $400 a year | **A** if he is eligible, because the engine's build already signs with it; otherwise B |
| Hosted models | OpenRouter: one account for many model companies, about 5.5% on money added; already used by Joyfillia for keys | Accounts with each model company (Anthropic, OpenAI): no middle fee, one contract and bill each | **A** at the release, because it is one account and already supported |
| The broker | Pipedream Connect | Composio | **None yet.** Their prices and terms were not read in this job; the test on the day: can a person's sign-ins be deleted by one call, where are they kept, and the price per connected person |

## Needs the Owner

In the order he will meet them. Nothing here is done without his yes; no secret is ever typed into a chat, a brief or this repository.

| # | What | Kind | Rough cost | The switch it unlocks |
|---|---|---|---|---|
| 1 | Approve this design and the five drawings to be made (D1 to D5) | Yes | none | Building starts |
| 2 | The two new folders (choice 16) and the rows in `CLAUDE.md`. Until then they are built inside `joybot-engine/` (ledger, 23 November 2026) | Yes | none | The service, website and packaging move to their own homes |
| 3 | Trust two test certificates made on this computer for the installer trial, removed after (two, so a forged update is refused for its identity, not for trust); or turn on the Windows feature that gives a throwaway desktop and run the trial inside it | Yes, a change to his computer | none | The installer and updates are proved here |
| 4 | The country the business is registered in | A fact | none | The signing vendor and the payment company can be chosen |
| 5 | The code-signing identity check and the signing account or certificate. Started first: it is the slowest item, and everything signed waits on it | Account, secret, money | about $120 to $400 a year | Signed packages |
| 6 | The package's Name and Publisher, fixed once, from the signing identity. A Publisher changed after the release leaves every install without updates | Yes, not undoable after the release | none | A release build can be made |
| 7 | Choose and buy the domain (and a second one for published pages, choice 9) | Account, money | about $15 to $30 a year | The website, emails and links have an address |
| 8 | Choose where the service runs and open the account; if option A, yes to its development tool as a builders' dependency | Account, money, dependency yes | about $5 to $10 a month | The real service can be stood up; contract tests run against it |
| 9 | Open the email sender's account and add its records to the domain | Account, secret, money | about $15 a month | Codes are sent by email |
| 10 | Open the payment company's account; its test keys first | Account, secret | a fee per sale | Test purchases and refunds; then real ones |
| 11 | Whether the lifetime price ($199) also falls to Free after 30 days without a connection, as monthly and yearly do (choice 6), or keeps Pro offline for longer | Yes, a pricing rule | none | The lifetime tile on Get Pro and the Terms say what it buys |
| 12 | Read and accept Privacy and Terms (a lawyer's reading is his choice) | Yes | a lawyer, if wanted | Payment may be taken |
| 13 | Open the model account, put money on it, and read its terms for selling usage inside an app | Account, secret, money | a first $50, refilled from sales | Credits open |
| 14 | Send the two letters, to Anthropic and to OpenAI | Outward step | none | The release may go out (it waits for sending, not for answers) |
| 15 | Name who checks store items (himself at first) | Yes | his time | The store opens |
| 16 | A second Windows laptop, ideally with 8 GB, for proof 8 and light mode | A computer | his or borrowed | Proof 8 and the 8 GB check |
| 17 | Yes to publish the website and the first signed release, and to give a stranger the link | Outward, not undoable | none | The first public release |
| 18 | After the release: the broker vendor | Account, money | to be read | Hundreds more apps |

## What is not in stage 7

| Left out | Comes in |
|---|---|
| A Mac version, the phone, voice, an Agent's own computer in the cloud, makers paid from the store | Stage 8 |
| A Company shared by several people | Not planned |
| Other languages; Linux | Later |
| Hosted pictures, video and voice on credits | After the release, the same way as models |
| The engine maker's catalogue of plugins and its relay for messages | Not used |
| Usage statistics | Never |

## What it stands on

- **Stage 5:** the Vault, by its interface only (its insides are stage 5's, and are being corrected at the same time, brief 053). Stage 7 asks of it: keep a value under a name and take it back for `online.py` (the account's token); its secret source, through which the engine reads the credits token; and a match call that says whether a text holds a Vault value, and where, without returning the value (the key check). Stage 5's plan names three calls by which a value leaves; the first and third here are added to that list by stage 5's brief, not by stage 7. Also the Connectors page the broker adds to; the guard's rules for each connected app.
- **Stage 6:** the contract of a plugin and the question before install, by their interface only (brief 054 corrects stage 6 at the same time); the store and sync carry plugins in that shape.
- **Stage 4:** the Library page (JF-15), where the store is a second shelf, and `library.py`, which adds an item to a Workspace.
- **Stages 1 to 3:** Workspaces, Sessions, teams, the Approvals screen, the Budgets, the hold on a folder; the AI accounts page and the model picker; stage 2's switch for each vendor program.
- **The engine's app:** its package format, its updater, its signing hooks and its bundled Python, used as they are. The engine is not edited. A change to one of its app's files carries the marker.

## How it is known to be done

- A packaged Joyfillia, signed, installs on a second Windows laptop from nothing; the stranger's first piece of work is finished, timed (proof 8).
- On that laptop, Free stops a fourth Workspace with Get Pro; a Pro code unlocks it; a third computer asks to move Pro.
- A real purchase and its refund change Pro, on the real service.
- Sign in with a code sent by email; sign out everywhere ends it on both computers.
- A page is published, opened from a phone, updated and taken down; a planted key blocks a publish and its value is shown nowhere.
- A live link shows the preview to a phone with the password for its hours, and nothing else on the computer is reachable through it.
- A store item is checked by a person, appears, is installed after stage 6's question; a changed package is refused.
- A plugin follows the Owner to his second computer and installs there only after his yes.
- A newer signed version is offered by the banner and installs; a package signed by anyone else is refused.
- A turn on credits is charged on the service and counted in the Budgets.
- Memory in use is shown; the report is copied and holds no key.
- Light mode is on at 8 GB, and two Agents work while the others wait.
- 100 Agents are registered and the app is still usable, with the numbers written down.
- Proofs 1 to 8 are run again on the release build and written in [what is built](../engineering/what-is-built.md).
- The checks pass for Joyfillia's own parts, and the engine's folders are unchanged.

## Changed after the second reading (23 November 2026)

The findings of [brief 051](../process/briefs/051-review-stages-7-and-8-design.md), each checked against the code before it was applied. Every one held; none was refused.

1. **A forged update.** Applied. Part 8 ("Where an update may come from"), the update feed's threat row, choices 15 and 22, plan 7a: a release build ignores the feed setting (Windows and Mac), and the descriptor's Name, Publisher and address are checked before App Installer opens it. Plan 7e is now a second layer. Stage 8: part 1, the Mac threat row, plan phase 3.
2. **7d passing for the wrong reason.** Applied. Part 8 ("The trial of a forged update"), plan 7d: both certificates are trusted, the second has another subject, and three forgeries are each recorded word for word. Needs the Owner 3 now says two certificates.
3. **The link scheme.** Applied. Part 8, choice 15, plan 7a: `main.ts`, `deep-link-protocol.ts` and `before-build.mjs` are in 7a's Files, and `check-identity.mjs` greps the built bundle. The owner table has a row for the scheme.
4. **The publisher.** Applied. Part 8, choice 23, Needs the Owner 5 and 6 (the identity check moved up and started first; Name and Publisher fixed once), plan 7a (a placeholder that fails a release; test builds get a test Name) and phase 17.
5. **Credits.** Applied. Part 3 ("The path of a turn on credits"), the interface (`/v1/models` is the engine's call; new `GET /v1/credits/charges`), the credits threat row, choices 1 and 26, plan 12 (stopped until the contract has the charges call and 7e is merged) and phase 1.
6. **No install stamp in the add-on.** Applied, with one line more than the finding: the engine loads the data folder's `.env` over its environment (`hermes_cli/env_loader.py:652-659`), so `online.py` refuses the handed values when `.env` names them. See the interface ("Where the service's address and keys come from"), a new threat row ("A program that writes the data folder"), choice 24, plan 2 (`backend-env.ts` added) and the owner table.
7. **Signatures.** Applied. The interface ("Signatures"), a new threat row, choice 25, the owner table row `signing.py`, new plan phase 2b. 3c, 13 and 14a wait on 2b. Parts 2, 6 and 10 name a key for each purpose.
8. **The ledger of 23 November.** Applied exactly. (a) Needs row 3 (cryptography) is deleted, choice 20 is rewritten as recorded, and the Owner's yes is removed from what 3c and 13 wait on. (b) The plan's header maps `joyfillia-online/` to `joybot-engine/online/` and `joyfillia-release/` to `joybot-engine/release/` until Needs 2; choice 16 is a proposal; stage 8's plan carries the same line.
9. **The key check.** Applied. Part 12, the published-page threat row, choice 11, plan 4 (the owner table: `secretscan.py` packs too), plans 10 and 14b. "Images that decode" is done with the standard library: Pillow, installed with the engine, is outside MIT and Apache-2.0.
10. **The report.** Applied. Part 13, choice 13, plan 5: named fields; log lines only on a press, shown first, redaction with `force=True`.
11. **The sign-in email.** Applied. The contract row `/v1/account/code`, the account threat row, choice 27, plan 1. Numbers: 40 characters; 3 codes per email per hour; 10 per address per hour; 20 wrong tries per email per day.
12. **A leaked Pro code.** Applied. Part 2, the contract row `/v1/pro/activate`, the Pro threat row, choice 6, plans 1 and 3c. The lifetime rule is Needs the Owner 11.
13. **Live links.** Applied. D3, part 5, the contract row `/v1/live/open`, the live threat row, choice 28, plans 1 and 11. Stage 8 part 2b's sentence about the relay is deleted.
14. **Phone approvals.** Applied in stage 8: part 2a, its threat row, choice 2 (moved to stage 8's Needs the Owner 8, with a safe default until then), plan phase 2.
15. **Voice leaving the computer.** Applied in stage 8: part 3, the voice threat row, plan phase 1 with a new owner `voice.py` (owner table).
16. **Free's limits.** Applied. Part 2 says the Session and Agent limits are a check in the plugin. Plan 3a's check tests all four counts.
17. **The waits.** Applied. Plan 9 and 12 build against the Vault's interface, as the diagram says. Stage 8's phase 7 waits on stage 7's phase 1. Stage 8's phase 3 leaves the Vault's seam to stage 5's brief. The shared files are listed, and the phases that raise `VERSION` merge one after another.

Also, so that stage 7 leans on stage 5 by its interface only ([brief 055](../process/briefs/055-stage-7-design-corrected.md), item 6): "What it stands on" names the three Vault calls stage 7 needs. Two of them, taking a value back for `online.py` and the match call, are not among the three exits stage 5's plan lists today. Stage 5's brief adds them.
