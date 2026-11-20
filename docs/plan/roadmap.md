# Joyfillia: the roadmap

Status: the order of the stages is approved by the Owner (19 November 2026). There is no date yet for the first public release; one is set after stage 1, when the pace is known.

Joyfillia is built in eight stages. Each ends with something the Owner uses himself. Each gets its own design and its own plan when the one before it has finished, because what is learned changes the details. The features of every stage are in [the features](../product/features.md).

## How it is built

- **One app.** A window, with an engine behind it that runs every Agent on the computer.
- **Three ways for an Agent to think.**
  - *On your plan:* the vendor's own program does the turn (Claude Code, Codex, then the others). This is the main way, because it costs the person nothing extra.
  - *On a key:* the engine calls a model with the person's key, a sign-in to a model marketplace, or a model on the computer.
  - *On credits:* Joyfillia's own hosted models, for a person with no plan and no key.
- **Local first.** Everything that works without the online service is built before the service.
- **Nothing runs on sample data.** A stage is finished when its parts work on the real app.

## What exists today

The ground Joyfillia stands on is built and has run on the real app ([what is built](../engineering/what-is-built.md)):

- The app starts on Windows with its own look: the paper, the glass, the eight characters.
- **JoyBot, the staff:** Agents with a name, a role and a character; hiring; the Chief of Staff; a first run in three steps.
- **The Brain:** Company memory and Workspace memory in one store, keyword search, the Owner's corrections and deleting.
- **Approval** before anything is sent outside the Company, and **Budgets** for the Company and for each Agent.
- **Missions:** a Boss, a Plan, Tasks, a Review by an Agent that did not do the work, Accept, Send back and Stop.
- An Agent's own email address, and the hand-off of one Task to Claude Code (built, not yet started on the real app).

## The stages

| Stage | What is built | The Owner can then |
|---|---|---|
| **1. The workbench** | The app carries the name Joyfillia. A Workspace is a folder. Sessions in it, each with a conversation, a terminal, files and a preview beside it. The queue, quick actions | Ask for a landing page in a folder and watch it appear in the preview |
| **2. Your own plan** | Claude Code and Codex through their own programs; one page for every AI account; a model picker. Then the other vendor programs | Work a whole day on his Claude plan with no key |
| **3. Teams** | A Boss with workers side by side, each in its own copy of the folder, merged back. Saving and sharing in plain words. The roadmap board | Split one job between three Agents and see one merged result |
| **4. The Brain as notes, and the Library** | Readable linked notes and a map on top of the Brain. Skills, starter kits, guided Sessions, saved prompts | Read and edit what his Agents know as pages; install a starter kit |
| **5. Connected apps, the Vault and the Owner's desk** | Connectors and what an Agent may do in each app. The Vault. One Inbox. Loops. An Agent that controls this computer | Connect his mail once and make it read-only; see everything that waits on him in one list |
| **6. Plugins** | Small apps in tabs that Agents can use. An Agent that builds one. The first set. The preview board and comments on a page | Ask for a tool and get it as a tab |
| **7. The online service, and the first public release** | Accounts. Free and Pro with payment. Hosted models paid with credits. Published and live links. The store. Sync. A signed installer with updates. The website. The two letters are sent | Give a stranger a download link |
| **8. After the first public release** | A Mac version. The phone. Voice. An Agent's own computer in the cloud. Makers paid from the store | |

## Open work that each stage starts with

Work already known, placed in the stage it belongs to.

| Stage | Open work |
|---|---|
| 1 | Built from 19 to 20 November 2026. Open: the Owner's own first run on a new data folder, with his key, timed; and what that run finds |
| 2 | Approved by the Owner on 20 November 2026 and in work ([the plan](stage-2-plan.md)). Built and tried on the real app: the AI accounts page, the plan's sign-in in a folder of Joyfillia's own, keys and the model picker, the hand-off to Claude Code, the limit of runs. Open: the Owner signs in to ChatGPT once; then a turn on his plan is tried on the real app, and what hangs on it is finished ("on your plan" beside a reply, "Asks first" on a plan), and he works a day on his plan |
| 3 | The proof workflow, run on two models with quality and cost written down. A Budget for one Mission. Problems reported to the Chief of Staff. A Mission started from the box on the first screen |
| 4 | The nightly tidy-up of the Brain |
| 5 | Loops, with the calendar, quiet runs and Pause. Five checks before an Agent controls the computer ([decision 0005](../decisions/0005-an-agents-computer-this-one-first-then-the-cloud.md)). Keys moved into Windows' protected storage |
| 7 | Light mode for an 8 GB laptop. An install from nothing on a second laptop. The eight proofs below, run again before the release. 100 Agents registered, with the app still usable |

### The four checks before stage 2 is built

1. **Approval and the Budgets still hold.** A send made inside a vendor's program raises Joyfillia's card. If it cannot, an Agent on a plan is limited to reading and writing files.
2. **The engine can run a vendor's program without being edited.**
3. **It works on Windows**, with the programs installed the usual way.
4. **The vendor's conditions are met:** the program is not modified, the person signs in inside it, and Joyfillia never sees the sign-in.

### The proof workflow

"Research a business idea and deliver a sourced market and competitor report with a one-page plan."

1. The Owner states the Mission in one sentence.
2. A Boss writes the Plan and splits it into Tasks for a researcher, an analyst and a writer.
3. They share what they find through the Brain.
4. The Owner watches the work.
5. A second Agent does the Review.
6. The Boss asks for Approval before emailing the document to the Owner.

### The eight proofs before the first release

1. A Memory recorded by one Agent is found by another Member of the same Workspace in a new conversation, after the computer was restarted.
2. An Agent that is neither a Member nor a Reader of that Workspace does not find it.
3. The Owner's correction replaces an Agent's version in search. A deleted Memory no longer appears.
4. With the Company's daily Budget set low, Agents pause and ask when it is reached, and nothing more is spent.
5. An email is not sent until the Owner approves it.
6. Four Agents work at the same time without the app becoming unusable; memory in use is written down.
7. The proof workflow is run on two models; the quality and cost of both are written down.
8. An install on a second Windows laptop, from nothing to a first finished piece of work.

Proofs 1 to 5 have passed once on the Owner's computer. Proof 6 was measured in part. Proofs 7 and 8 have not been run.

## Rules for every stage

1. **A design first, then a plan, then the building.** No code is written for a stage before the Owner has approved its design.
2. **It ends on the real app.** A stage is done when the Owner has used what it built, not when its tests pass.
3. **What gives way is scope, not honesty.** A part that is not ready is left out or shown as an honest empty state.
4. **Every decision is written down** in the [ledger](../decisions/ledger.md) the day it is made.
