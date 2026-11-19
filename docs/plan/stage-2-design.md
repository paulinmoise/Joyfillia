# Stage 2, your own plan: the design

Status: **approved by the Owner on 20 November 2026**, with one change made the same day: Joyfillia keeps a folder of its own for the plan's program and never opens his own settings file (see "Switching a plan on"). Under it lies what was measured first: [the ground](../engineering/stage-2-ground.md).

Stage 2 ends when the Owner can work a whole day on a plan he already pays for, with no key, and always knows which of his Agents thinks on what, and what it costs him.

The words are those of the [glossary](../GLOSSARY.md). The features are in [the features](../product/features.md), section 2.

## The screens

| Screen | Picture |
|---|---|
| AI accounts | ![AI accounts](../../design/screens/JF-10-ai-accounts.png) |
| The choice in the message box ("On your plan") | Already on the approved drawings of a Session and of Home. Its list is described below and not drawn yet |

## What the measuring decided

Three things stage 2 cannot wish away:

1. **An Agent can think on a ChatGPT plan today.** The engine can hand an Agent's whole turn to the plan's own program. It was not switched on yet.
2. **An Agent cannot think on a Claude plan today.** A Claude plan is reached only by handing its program one Task. A whole Agent on a Claude plan needs a piece the engine does not have.
3. **Inside a plan's program, Joyfillia's Approval does not see what happens.** The program has its own lock: it lets an Agent read and change files in its folder, and stops it from sending anything. That lock was tried on this computer and held.

## What stage 2 builds

**1. AI accounts**, one page, reached from Settings and from quick actions. Two groups:

- *On your plan.* One row for each plan found on this computer: its name, the program it works through, whether it works, how many Agents think on it, how many runs today. A switch turns each off for the whole Company. A plan whose program is not installed says so, with one button that installs it.
- *On a key.* One row for each key: the provider, whether it answers, how many Agents use it, what it cost today. "Add a key" for OpenRouter, Anthropic, OpenAI, Gemini, and a custom provider. A key is checked with its provider before it is kept, as the first run does since stage 1.

The page says in plain words what an Agent on a plan may do: read and change files in its Workspace's folder, and send nothing.

**2. Switching a plan on.** Joyfillia keeps a folder of its own for the plan's program, inside the data folder: its own settings and its own sign-in. The Owner's own setup of that program is never opened, and none of his plug-ins come along. The first time, the Owner presses "Sign in to ChatGPT"; the program opens its page in his browser, and the row turns to "Works" when he has finished there. "Take Joyfillia out again" signs out and removes the folder.

**3. How each Agent thinks.** A choice in the message box and in the Agent's own page: "On your plan · ChatGPT", or a model on a key. A new Agent starts on the Company's default, which is set on the AI accounts page. Changing it takes effect with the Agent's next Session, and the box says so.

**4. A model picker** for an Agent on a key: search, the models the key offers, pinned favourites, what each costs. The engine's own picker, in Joyfillia's look.

**5. "On your plan" shown wherever cost is shown.** A reply on a plan says "on your plan" beside the time, as drawn. Home and Settings show runs, not dollars, for that work. Budgets do not count it; a limit of runs a day per plan does, and stops an Agent with the same plain message a Budget gives.

**6. "Asks first" on a plan.** For an Agent on a plan the three levels become two honest ones: "Works in its folder" (the program's lock: files in the folder, nothing sent) and "Reads only". "Changes freely" is not offered there, because Joyfillia could not ask before a send.

**7. Hand-offs to Claude Code, on the real app.** The hand-off that is built and tested is started for the first time: an Agent gives Claude Code one Task, held to file tools, in the Workspace's folder; two at once at most; each is shown in the Terminal tool and counted on the AI accounts page.

**8. A switch for each vendor's program**, to turn it off for everyone if its vendor says no.

## What is not in stage 2

| Left out | Comes in |
|---|---|
| A whole Agent that thinks on a Claude plan | When the engine can run that program as it runs the other, or stage 3 if a way is found |
| The other vendors' programs (Gemini, Cursor, Copilot, Grok and the rest) | After the first two work for a whole day; one at a time |
| Sending from an Agent on a plan, with the Owner's Approval | Stage 5, with connected apps, if the plan's program can be made to ask Joyfillia |
| Joyfillia's own hosted models and credits | Stage 7 |
| A default per Workspace | Stage 3, with teams |

## What it stands on

- The engine's runtime for the ChatGPT plan's program, its list of sign-ins, its model picker, and its counting of calls "on plan". Stage 2 shows them in Joyfillia's window; it does not write them again.
- The guard's hand-off rules, built in the stage before.
- The engine is not edited. A change to one of its app's files carries the marker.

## The order of building

1. The Codex runtime on the real app, on the development data folder, in Joyfillia's own folder for the program, once the Owner has signed in there: one turn, its steps, its card, the lock, the run counter, the Brain. What this finds may change the steps after it.
2. AI accounts: the page, reading what is there. Nothing can be changed from it yet.
3. Switching a plan on and off from the page, with the dialog.
4. How each Agent thinks: the choice, the default, "on your plan" in the conversation.
5. "Asks first" on a plan, and the limit of runs.
6. Keys: add, check, remove; the model picker.
7. A hand-off to Claude Code on the real app.
8. The Owner works a day on his plan.

## How it is known to be done

- With no key on the computer, the Owner hires an Agent, starts a Session and gets a page built, on his ChatGPT plan.
- A send tried by that Agent does not go out, and the Agent says so in plain words.
- The AI accounts page shows that Agent under the plan, and the runs it made.
- Switched off on the page, the plan is used by no Agent, and the program's settings are as they were before Joyfillia.
- An Agent on a key still asks before a send, and a Budget still stops it.
- A hand-off to Claude Code writes its file in the Workspace's folder and is counted.
- The checks pass for Joyfillia's own parts, and the engine's folders are unchanged.

## Answered by the Owner

On 20 November 2026 he said yes to all three: Joyfillia may write into his Codex settings file (not used: see "Switching a plan on"); "files in the folder, nothing sent" is acceptable for an Agent on a plan; a Claude plan is for hand-offs only in this stage.
