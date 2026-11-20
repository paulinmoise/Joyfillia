# Stage 3, Teams: the design

Status: **written for the Owner's yes, 21 November 2026.** No code of stage 3 is written before it. Under it lies what was read first: [the ground](../engineering/stage-3-ground.md).

Stage 3 ends when the Owner splits one job between three Agents, watches them work side by side without getting in each other's way, and gets one merged result that he saves and shares in plain words.

The words are those of the [glossary](../GLOSSARY.md). The features are in [the features](../product/features.md), section 4, every row marked "(3)".

## The screens

| Screen | Picture | State |
|---|---|---|
| A team at work, with the terminal | ![A team at work](../../design/screens/JF-02-team-terminal.png) | Approved on 19 November 2026 |
| The Roadmap | ![The Roadmap](../../design/screens/JF-03-roadmap.png) | Approved on 19 November 2026 |
| Home, with the box that starts a Mission | ![Home](../../design/screens/JF-04-home.png) | Approved on 19 November 2026 |
| Save and share, in the Files tool | ![Save and share](../../design/screens/JF-11-save-and-share.png) | New, for the Owner's yes |
| Split this into workers, a dialog over a Session | ![Split this into workers](../../design/screens/JF-12-set-up-a-team.png) | New, for the Owner's yes |
| "On a copy", a choice under a new Session's message box | Described below, not drawn: one more chip beside "On your plan" on the approved drawing of a new Session | For the Owner's yes |

## What the reading decided

1. **The engine already makes a copy of a folder for one piece of work, and keeps it until its work is safe.** Nothing merges a copy back, and nothing says what a clash looks like. Joyfillia builds both.
2. **Every saving and sharing call exists in the engine's app, outside JoyBot's guard.** Pull and merge do not exist. Joyfillia's own Save and share goes through the add-on, so that a share made by an Agent waits for Approval like any send.
3. **A Mission's Tasks today run in a scratch folder that is thrown away.** In stage 3 a worker's Task runs in its own copy of the Workspace's folder, inside that folder, so the hold on the folder keeps working.
4. **Nothing in a Mission reacts by itself.** The Boss acting on reports, and a failure reaching the Chief of Staff, need Joyfillia to look at the Mission's state every few seconds.

## What stage 3 builds

**1. A Session becomes a Boss.** In any Session the Owner asks in his own words: "split this into three workers". The Agent proposes the split, and the dialog "Split this into workers" opens with it filled in: one row per worker, with its Agent, its job in a few words, how it thinks ("On your plan" or "On a key") and how hard ("Thinks quickly", "Thinks it through", "Thinks hard"). The Owner changes what he likes and presses "Start 3 workers". The Session is marked BOSS in the list, and its workers fold under it, as drawn on JF-02.

**2. Each worker in its own copy of the folder.** A worker's Task runs in a copy of the Workspace's folder that Joyfillia makes inside it, in a hidden folder the engine already uses for copies. It reads and changes only its copy. Its commands show in the Terminal tool, one pane each, as drawn.

**3. Reports, and the Boss acting on them.** When a worker finishes it reports to the Boss: what it did and which files. With "acts on reports by itself" on, the Boss reads the report and goes on (merges, or sends the worker back) at most 6 times an hour; the next report waits its turn above the message box. With it off, each report is a line in the conversation that waits for the Owner's click. A switch on each worker says whether it reports at all. When the Boss steps down, its workers are kept and listed as Sessions of their own.

**4. Merging back, one at a time.** "Merge what is done" brings each finished copy into the Workspace's folder, one after the other. Where two changes touch the same lines, the merge stops, nothing is changed, and a yellow card asks the Owner, as drawn ("Keep the price list", "Show me both"). The work of a copy that is not merged is never thrown away unless the Owner presses "Throw this away" and answers yes. A merged copy is removed.

**5. A Session on its own copy.** Under a new Session's message box a chip offers "In the folder" or "On a copy". On a copy, the Agent tries something without touching the real folder; "Merge into the folder" or "Throw it away" closes it.

**6. Save and share, in plain words.** A second view of the Files tool, reached from "See what changed" (JF-11). It lists what changed since the last save, each change in a sentence the Agent writes, with the file and who changed it. "Save" keeps them with a line the Agent proposes. "Undo all" goes back to the last save. Under "Saved", each save says whether it is only on this computer or shared. "Get the latest", "Share them" and "Ask for a review" appear only when the Workspace's folder has an online copy, and only the Owner's own press shares; an Agent that wants to share asks first, on the Approvals screen. On a team: "Save, merge and close all" does every step in one press.

**7. The Roadmap**, as drawn on JF-03: five columns (Idea bank, Backlog, In progress, Testing, Done), each card with a priority (Must-have, Nice-to-have, Considering, Unlikely) and an area. Agents move their own cards when they start and finish work. "Hand to a Session" starts a Session on a card in one press. "Tidy" asks the Chief of Staff to compare the board with what was really done and move what is wrong, saying what it moved.

**8. A Budget for one Mission.** Set in the dialog, $2.00 unless changed. Work on a key counts against it; work on a plan counts as runs. When it is reached, every worker of that Mission pauses and the Owner is asked, as with the Company's Budget.

**9. Problems go to the Chief of Staff.** A worker whose run fails or stalls is tried once more. If it fails again, the Chief of Staff says so in plain words in Needs you, and says whether it can try another way or what only the Owner can fix.

**10. A Mission from the box on Home.** The box sends to the Chief of Staff as today. When what is asked is a job for a team, the Chief of Staff answers with a card: "This is a job for a team. Start a Mission in MenyaAI?", with the split proposed. Nothing starts, and nothing is paid for, until the Owner presses it.

**11. The proof workflow** ("research a business idea and deliver a sourced report with a one-page plan") is run on two models, and the quality and cost of both are written down in what is built.

## What is not in stage 3

| Left out | Comes in |
|---|---|
| Sharing to a place other than the folder's own online copy | Stage 7, with published links |
| A program of a vendor other than the two of stage 2 for a worker | After those two work in a team |
| Stars, filters and saved views on the Roadmap beyond "Any priority" | When asked for |
| Comments on a page sent to an Agent | Stage 6 |

## What it stands on

- The engine's copies of a folder and its rule of clean-up; the engine's task board for a worker's Task; the engine app's git calls, read only from the add-on's side where they can be guarded.
- The guard, Approval and the Budgets built in the stages before, and the hold on a Workspace's folder.
- The engine is not edited. A change to one of its app's files carries the marker.

## The order of building

1. Measuring first: a worker's Task in a copy of the folder, on the real app, on a key and on the plan. What this finds may change the steps after it.
2. Merging back and the clash card, with nothing thrown away.
3. Save and share: what changed, Save, Undo all, the list of saves; then Get the latest, Share and Ask for a review behind Approval.
4. A Session becomes a Boss: the dialog, the BOSS mark, workers under it, the terminal panes.
5. Reports and the Boss acting on them; the switch per worker; workers kept when the Boss steps down.
6. A Budget for one Mission, and problems to the Chief of Staff.
7. The Roadmap.
8. A Session on its own copy; a Mission from the box on Home.
9. The proof workflow on two models.

## How it is known to be done

- The Owner asks one Session to split a job into three workers; three copies are made; each worker changes only its copy; "Merge what is done" brings all three into the folder.
- Two workers that change the same lines stop the merge with the yellow card, and the folder is as it was before the merge.
- A copy with unmerged work is still there after the app is closed and opened again.
- Save keeps the changes with the proposed line; Undo all brings the folder back to the last save; an Agent's share waits on the Approvals screen.
- A Mission's Budget, set low, pauses its workers and asks the Owner.
- A worker made to fail twice reaches the Chief of Staff, who says so in Needs you.
- The Roadmap shows the cards Agents moved, and "Hand to a Session" starts one.
- The proof workflow's two runs are written down with quality and cost.
- The checks pass for Joyfillia's own parts, and the engine's folders are unchanged.

## For the Owner

1. **Yes to this design and the two new screens?**
2. **A Workspace's folder that has no history yet gets one** (a hidden `.git` folder, made by the engine's own way), the first time Save, a copy or a team is used in it, and Joyfillia says so once. Recommended: yes. Without it there is nothing to save or merge.
3. **The proof workflow costs money on a key.** Recommended: one run on his ChatGPT plan (no cost) and one on a key with a cheap model, at most $3.00 for that run.
