# Stage 2, your own plan: the plan

Status: **in work.** It follows [the design](stage-2-design.md), approved on 20 November 2026. Steps 2 and 3 are built before step 1 is measured, because step 1 needs the Owner's sign-in and the sign-in is on the page those steps build.

## How every step is worked

As in stage 1: the step is built, its tests are written with it, it is tried on the real app with a real Agent, what it left behind is removed, and it is committed and pushed. A choice the Owner would have been asked is made, written in the [ledger](../decisions/ledger.md), and shown at the end.

## Step 1. The plan's program on the real app

**Needs the Owner:** he signs in to ChatGPT once, from the AI accounts page, into Joyfillia's own folder for the program.

**Done.** On the development data folder, for one Agent only: the runtime is switched on; a Session is started; the Agent is asked for a page.

**Measured.** That the page is written in the Workspace's folder and shows in the preview. How long the first step takes. What the Agent's steps look like in the conversation and in the Terminal tool. That a send does not go out, and what the Agent and the screen say. Whether a card appears and whose it is. Whether the run is counted "on plan". Whether the Agent finds a Memory in the Brain. What switching it off again leaves on the computer.

**Done when.** Each line above has an answer in [the ground](../engineering/stage-2-ground.md), and the design is corrected where an answer disagrees with it.

## Step 2. AI accounts, to read

**Done on 20 November 2026**, but for a program that is not installed, which only the tests have seen. The page, in the place of the work: plans found on this computer, keys, the default. A door in the add-on that finds the programs (installed or not, their version, signed in or not) without starting a turn. The engine's own list for the keys.

**Done when.** The page shows this computer's two programs and its one key as they are. With a program taken off the path it says "not installed".

## Step 3. Switching a plan on and off

**Done on 20 November 2026**, but for a sign-in carried through, which is the Owner's. Joyfillia's own folder for the program, with its settings. "Sign in to ChatGPT", which starts the program's own sign-in. The switch for the whole Company. "Take Joyfillia out again", which signs out and removes the folder.

**Done when.** The Owner's own settings file of the program is the same before and after, byte for byte. Taken out again, the folder is gone.

## Step 4. How each Agent thinks

**Partly done on 20 November 2026**: the choice in the message box and in the list on the AI accounts page, and the Company's default for new hires. The two that follow wait for step 1. The choice in the message box and on the Agent's page. The Company's default. "on your plan" beside the time of a reply. Runs in the place of dollars on Home and in Settings.

**Done when.** Two Agents, one on the plan and one on a key, work in the same Workspace and each shows what it thinks on.

## Step 5. "Asks first" on a plan, and the limit of runs

**Partly done on 20 November 2026**: the limit of runs, in Settings. The two levels wait for step 1. Two levels for an Agent on a plan. The engine's setting for the program's lock, set from the chip. A limit of runs a day for each plan, in Settings beside the Budgets, with the same message when it is reached.

**Done when.** On "Reads only" the Agent changes no file. With the limit at 2 the third run does not start and says why.

## Step 6. Keys and the model picker

**Done on 20 November 2026.** Add, check, replace and remove a key for four providers; any other provider stays in the engine's own settings. The model picker in Joyfillia's look, with search, pins and list prices. The list "How each Agent thinks" came with it.

**Done when.** A wrong key is refused in plain words for each provider. An Agent is moved to another model and its next reply comes from it.

## Step 7. A hand-off to Claude Code

**Done on 20 November 2026.** The guard now asks that the program is shut in (its restricted mode, and none of the Owner's connected apps). Agents are told the form. The hand-off is named in the Terminal tool and counted on AI accounts.

**Done when.** An Agent hands over one Task; its file is written in the Workspace's folder; a third hand-off at the same time is refused in the guard's words.

## Step 8. The Owner's day

The Owner works a day on his plan, with no key. What he finds is put right.

## What can go wrong

| Risk | What is done |
|---|---|
| The plan's program is too slow to feel like a conversation (three minutes for two small steps when run by itself) | Measured in step 1 before anything is built on it. If it is that slow inside the engine too, plans are kept for hand-offs and stage 2 is cut to steps 2, 6 and 7 |
| The program's lock lets more through than was seen | Step 1 tries a send in four ways. If one goes out, an Agent on a plan is set to "Reads only" until it is closed |
| The Brain does not reach an Agent on a plan | Said on the AI accounts page, and such an Agent is not offered as a Boss |
| A vendor says its program may not be started by another app | The switch for that program is turned off for everyone |
| Switching on changes the Owner's own Codex setup in a way he does not expect | It cannot: Joyfillia's folder for the program is its own, and a test compares his file before and after |
