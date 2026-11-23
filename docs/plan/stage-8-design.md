# Stage 8, after the first public release: the design

Status: **written for the Owner on 23 November 2026, not yet approved.** Under it lies [the ground](../engineering/stage-7-ground.md), which covers stages 7 and 8. The plan is [stage 8's plan](stage-8-plan.md). Stage 8 starts after [stage 7](stage-7-design.md) has given a stranger a download link.

Stage 8 has five parts: a Mac version, the phone, voice, an Agent's own computer in the cloud, and makers paid from the store. For each, this page draws the same line as stage 7: what this Windows computer can build and prove now, and what needs a Mac, a rented machine, a store with buyers, or the Owner.

The words are those of the [glossary](../GLOSSARY.md). The features are the rows marked "After release" in [the features](../product/features.md).

## The screens

| Screen | Kind | What it is |
|---|---|---|
| Speak instead of typing | The design system only. Follows the message box of JF-01 | A microphone button at the right of the box. While held or clicked on: a thin level line and "Listening… on this computer". The words appear in the box to be read before sending. Each reply gets "Read aloud" beside "Copy" |
| Answer from your phone | The design system only. Follows the rows of Settings | "Answer from your phone. Approvals and what needs you are sent to your chat; you answer there." A choice of messaging app, "Pair", and a six-digit code to send from the phone. Once paired: the chat's name, "Send a test", "Unpair" |
| An Agent's computer in the cloud | **Needs a drawing, later** | The tool panel shows the Agent's own desktop, live, with "Running, $0.04 an hour", "Pause it" and "Turn it off". Drawn when the Owner says yes to part 4 |
| A maker's earnings | **Needs a drawing, later** | A card on Your account for makers: sales this month, what is owed, when it is paid. Drawn when the store has buyers |
| The Mac version | None new | The same screens as on Windows |

## Part by part

### 1. A Mac version

- **Built and proved here.** Joyfillia's own Windows-only parts each get one seam, so a Mac counterpart can be added beside them without touching their callers: the plan's starter (a `.cmd` file today), commands at Low integrity (brief 031), the Vault in Windows' protected storage (stage 5), Windows paths. Tests run Joyfillia's path rules for Mac paths. The Mac half of the build config gets Joyfillia's names under `JOYBOT:` markers, as stage 7 does for Windows. The Mac updater reads the same feed setting as Windows (`electron/main.ts:3492`); stage 7's rule holds for it: a release build ignores the setting and uses its stamp's feed address. The Vault's seam is made by stage 5's own brief, in its own file, not here.
- **Needs a Mac and the Owner.** The Mac build, its signing and its notarising run only on a Mac; the Mac counterparts (the keychain for the Vault, a starter script, a way to run an Agent's commands with less permission) are proved only there; a Mac developer account is needed to sign.

### 2. The phone

**2a. Drive a Session and answer an Approval from a messaging app.**

- **Built and proved here.** The engine already lets a person talk to an Agent from about 25 messaging apps. Joyfillia adds what the engine does not have: its own Approval cards and the lines of Needs you, sent to the Owner's one paired chat, with "Approve" and "Decline" answered there. Pairing is by a six-digit code shown in the app and sent from the phone; the code lasts 10 minutes and allows 5 tries. A chat robot is public, so an answer counts only when it comes from the paired person's own user id, in a private chat with the robot; a group, or another person in any chat, is never heard. The engine's adapter is set to take messages only from that one id (its allow-list, `gateway/run.py:2235-2246`), so the chat is not a command line to Agents for anyone else. A card's words pass the engine's redaction and stage 7's key check before they leave, because a command line can hold a secret and the messaging company reads what it carries; a long card is cut, with "See it in the app". An answer older than 10 minutes is refused, and the card stays on the Approvals screen. Until the Owner decides which kinds may be answered from the phone (Needs the Owner 8), spends, deletes and installs arrive with "Answer this one on the computer" and no buttons. The engine maker's relay is never used. Built and tested with a stand-in for the messaging app.
- **Needs the Owner.** His messaging account, and the token the messaging app gives for a chat robot (a secret, kept in the Vault). The real check is his phone answering a real card.

**2b. A phone paired with the app, and a phone app.**

- **Built here:** nothing until 2a is used. How a phone app reaches the computer is designed with it; it is not stage 7's live-link relay, which by its own wall reaches only a preview's port, never the engine.
- **Needs the Owner.** A phone app is a new program with its own dependencies, published through the two phone stores, each with its own developer account and review. It is designed when 2a has been used for a while and the Owner says what it lacks.

### 3. Voice

- **Built and proved here.** Speak instead of typing, turned into text on this computer by the engine's local speech-to-text; replies read aloud by the engine's local speech. Off until switched on in Settings. Left to itself the engine picks local, then Groq, then OpenAI and others, by which keys it finds (`tools/transcription_tools.py:202-212,249-277`, "No local STT available, using Groq Whisper API"): with a provider key in the data folder and the local model not yet downloaded, the first press of the microphone would send the voice out. So switching voice on pins the local provider as an explicit choice the engine honours (it counts a raw `stt.provider` only when its own selection is recorded, `transcription_tools.py:259-267`); with the model missing, the microphone says so in a plain sentence and sends nothing. Nothing leaves the computer unless the Owner picks a voice provider by key himself. Checked on the real app with this computer's microphone.
- **Needs the Owner.** His yes to download the local voice models on first use (an outward fetch, and space on the disk), after their licences and those of the programs that run them are read. Only MIT or Apache-2.0 code goes inside; a model under another licence is not shipped and is offered only as the Owner's own download, if at all.

### 4. An Agent's own computer in the cloud

- **Built and proved here.** What is sent to a cloud computer, and the rule that nothing secret is: a test that the package for the machine holds no value of the Vault, no plan's sign-in, and no Brain beyond what the Agent's Workspace allows ([decision 0005](../decisions/0005-an-agents-computer-this-one-first-then-the-cloud.md)). The engine's app can already drive an engine on a Linux machine over a secure connection; Joyfillia's side of that is designed here, not run.
- **Needs a rented machine and the Owner.** A machine with a desktop for each Agent, paid while it is on; a way to show its screen live in the app, with a licence of MIT or Apache-2.0 (none chosen yet); models on a key or credits there; his yes, because it costs money every hour it runs.

### 5. Makers paid from the store

- **Built and proved here.** The record of each sale and of what each maker is owed, added to the contract and the stand-in of stage 7, with payouts done by the stand-in in tests only.
- **Needs buyers and the Owner.** A store with buyers first. A payment company that can pay other people, with each maker's identity and tax forms handled by it; terms for makers; his yes.

## The threat model

| What could be abused | Who, and what they gain | What stops it |
|---|---|---|
| **Approval from the phone** | Someone who gets into the Owner's chat, or sends as it, approves a send or a payment; anyone who finds the public robot talks to the Agents through it; a card's command line carries a secret to the messaging company | Only the paired person's user id, in a private chat; pairing by a code shown in the app, 10 minutes, 5 tries; the engine's adapter takes only that id; answers older than 10 minutes refused; a card's words redacted and key-checked, long ones cut; spends, deletes and installs answered only on the computer until the Owner decides (Needs 8); "Unpair" on the computer at once; the robot's token in the Vault |
| **Voice** | Words spoken near the computer are sent somewhere | Local pinned when voice is switched on, so the engine's fallback to a cloud provider never runs; off until switched on; a level line and "Listening… on this computer" whenever the microphone is open |
| **The cloud computer** | A break-in on the rented machine takes keys or sign-ins | No sign-in and no Vault value is ever copied there; models there use a key or credits made for it, which the Owner can revoke; it is turned off when not in use |
| **Makers' payouts** | A maker is paid for sales that were refunded, or someone takes a maker's earnings | Payouts after the refund period only; done by the payment company to the identity it checked; every change of a maker's payout details confirmed by a code sent to the maker |
| **The Mac version** | A forged update on the Mac | A release build ignores the feed setting in `config.yaml` (stage 7, part 8); signed and notarised packages only, checked by the Mac's own updater against Joyfillia's identity |

## Choices made for the Owner

Each is a line ready for the [ledger](../decisions/ledger.md).

1. Ruling (made for the Owner): the phone comes first through one messaging app, with Joyfillia's own Approval cards sent to it; a phone app waits until that has been used. Rejected: a phone app first (two store accounts, a new program, review). Cost if wrong: the Owner answers in a chat, not in an app, for a while.
2. Moved to Needs the Owner (row 8) after the second reading: whether every Approval, spends and deletes included, may be answered from the phone is a risk he holds. Until then (made for the Owner): sends may be answered from the phone; spends, deletes and installs only on the computer. Cost if wrong: he walks to the computer for a spend.
3. Ruling (made for the Owner): voice is local by default and off until switched on. Rejected: a voice provider by default (words would leave the computer). Cost if wrong: local speech is slower on a small laptop.
4. Ruling (made for the Owner): Joyfillia's Windows-only parts each get one seam now, so the Mac work later adds beside them. Rejected: waiting for the Mac to start (the parts would spread further). Cost if wrong: a seam that the Mac does not need.
5. Ruling (made for the Owner): makers are paid only after the refund period, by a payment company that pays others. Rejected: paying makers from Joyfillia's own account by hand. Cost if wrong: makers wait 30 days for their money.

### The vendors: two options each, a recommendation, the choice his

Rough costs from general knowledge on 23 November 2026, read again on the day.

| What | Option A | Option B | Recommended |
|---|---|---|---|
| The messaging app for the phone | Telegram: a chat robot is free to make, and the engine's support for it is the most complete (it has its own setup screen in the engine's app) | WhatsApp, through its business service: wider use, but a business account and a cost per conversation | **A** |
| A Mac for building | Renting a Mac in the cloud by the month: about $50 to $100 a month while needed | Buying a small Mac: about $500 to $700 once | **A** while the Mac version is young; **B** if it becomes regular work |
| Signing on the Mac | The Mac developer program: $99 a year | None: without it a Mac warns every person and may refuse to open the app | **A**, there is no real second option |
| The cloud computer | Hetzner Cloud: about €5 to €15 a month for a small machine | DigitalOcean: about $12 to $24 a month | **A**, cheaper; chosen again when part 4 is designed in full |
| Paying makers | Stripe Connect: pays other people, checks their identity, about 0.25% + $0.25 a payout on top of its fees | PayPal's service for marketplaces | **A**. If stage 7 chose Paddle, this is a second payment company beside it |

## Needs the Owner

| # | What | Kind | Rough cost | The switch it unlocks |
|---|---|---|---|---|
| 1 | Approve this design | Yes | none | Building starts |
| 2 | Yes to downloading the local voice models, after their licences are read | Yes, a download | disk space | Voice is checked on the real app |
| 3 | His messaging account, and a chat robot's token for it | Account, secret | free with option A | Approvals from the phone, really answered |
| 4 | A Mac (rented or bought) and the Mac developer account | Computer, account, money | see above | The Mac build and its proof |
| 5 | A rented machine for one Agent, and a viewer for its screen | Account, money | per hour while on | An Agent's own computer in the cloud |
| 6 | A store with buyers, terms for makers, and a payment company that pays others | Business, account | fees per payout | Makers paid from the store |
| 7 | Two phone store accounts, if a phone app is wanted | Account, money | about $99 a year and $25 once | A phone app |
| 8 | Whether every Approval, spends, deletes and installs included, may be answered from the paired chat, or only sends (the default until he says) | Yes, a risk he holds | none | Spends and deletes answered from the phone |

## What is not in stage 8

| Left out | Comes in |
|---|---|
| Linux | Later, after the Mac |
| Agents that work while every computer is off, apart from the cloud computer | Not planned |
| A Company shared by several people | Not planned |

## What it stands on

- **Stage 7:** the release, the contract and the stand-in, the relay of live links, the store and its records, the payment company.
- **Stage 5:** the Vault (the robot's token, keys for a cloud computer), Approval cards, the Inbox's Needs you.
- **The engine:** its messaging adapters, its local voice, its remote mode, its Mac build. The engine is not edited.

## How it is known to be done

- The Owner speaks a request on this computer, reads it in the box, sends it; a reply is read aloud; nothing left the computer.
- An Approval card reaches his paired chat; he approves it from the phone and the send goes out; an answer from another chat or another person, or older than 10 minutes, is refused.
- Joyfillia's Windows-only parts sit behind their seams, with tests; the Mac build installs and starts on a Mac and finishes a first piece of work.
- An Agent works on its own cloud computer, shown live in the app, with no secret of the Owner's on that machine.
- A maker's sale is recorded and, after the refund period, paid by the payment company.
- The checks pass for Joyfillia's own parts, and the engine's folders are unchanged.

## Changed after the second reading (23 November 2026)

The findings of brief 051 that touch stage 8 (1, 13, 14, 15, 17) are answered one by one at the foot of [stage 7's design](stage-7-design.md#changed-after-the-second-reading-23-november-2026).
