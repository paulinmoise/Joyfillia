# Stage 1, the workbench: the design

Status: written for the Owner's yes on 19 November 2026. Its nine screens are approved. No product code is written until this page is approved; then comes the plan.

Stage 1 ends when the Owner can open a folder as a Workspace, start a Session, ask for a landing page in his own words, and watch it appear in the preview, in an app that says GwizaApp.

The words are those of the [glossary](../GLOSSARY.md). The features are in [the features](../product/features.md), the rules of the look in [the design](../../design/README.md).

## The screens

| Screen | Picture |
|---|---|
| A Session with its preview | [GA-01](../../design/screens/GA-01-session-preview.png) |
| A team at work, with the terminal (the terminal panel is stage 1; the team is stage 3) | [GA-02](../../design/screens/GA-02-team-terminal.png) |
| The Roadmap (stage 3) | [GA-03](../../design/screens/GA-03-roadmap.png) |
| Home | [GA-04](../../design/screens/GA-04-home.png) |
| New Workspace | [GA-05](../../design/screens/GA-05-new-workspace.png) |
| A Session with the files panel | [GA-06](../../design/screens/GA-06-session-files.png) |
| A new Session | [GA-07](../../design/screens/GA-07-new-session.png) |
| Quick actions | [GA-08](../../design/screens/GA-08-quick-actions.png) |
| The layout for a small laptop | [GA-09](../../design/screens/GA-09-small-laptop.png) |

## What stage 1 builds

**1. The name.** The window, its title, the first run and every message say GwizaApp. GwizaBot stays as the heading of the staff in the list.

**2. The window in four parts.** The rail, the list, the work under one bar, the tool panel. The screens that exist today (Approvals, the Brain, Settings, a Mission's page) open in the place of the work, as they are, until their own stage redraws them.

**3. Home.** The greeting, what needs the Owner, the Workspaces with what each spent today, the Missions, and the box to tell the Chief of Staff what is needed. It takes the place of Mission Control.

**4. A Workspace is a folder.** New Workspace as drawn: the folder, the name, the tile. Each Workspace has its tile on the rail, with the "!" and the dot. The Workspaces that exist today get a folder the first time they are opened.

**5. Sessions.** Several in a Workspace, each a conversation with one Agent and a terminal of its own. In the list each shows New, Working, Needs you or Ready. Rename, reorder, close; closed ones are kept to read; all come back after a restart. A new Session opens as drawn, with the conversation alone.

**6. The conversation.** No bubbles: every line starts with a face and a name. Under the Agent's reply, what it made and ran, with "Show". The line of what it is doing now, with "Open the terminal". On each reply: copy it, reply to it, the time it took. A dial for how full the conversation is; a long one summarises itself.

**7. The message box.** Type while the Agent works: what is typed waits its turn in the queue, where it can be reordered, held or sent now. "Asks first" sets how much the Agent asks: change freely, ask first, or read only. "Thinks hard" sets the effort.

**8. The tool panel.** Preview: the page the Agent is building, at the size of a desktop, a tablet or a phone, with a picture of it sent into the conversation. Files: as drawn. Terminal: every command as it runs, and a terminal of the Owner's own. A panel is shown only when it has something to show, opens by itself when the Agent first makes something, and can fill the window.

**9. Quick actions.** Ctrl K, as drawn, and commands typed with `/` in the message box.

**10. When an Agent finishes or needs the Owner.** A banner and a sound, and the mark on the Session and on the rail.

**11. A small window.** The list folds away by itself, as drawn.

**12. The Owner's first run** on a new data folder, with his own key, ends in a first Session: it is timed against "a first finished piece of work in under 15 minutes".

## What is drawn on these screens and is not in stage 1

A part that is not built is not shown. It appears in the stage that builds it.

| On the screens | Comes in |
|---|---|
| "On your plan" in the message box and in New Workspace. In stage 1 the choice there is the key the Owner has | Stage 2 |
| A Lead with its workers, "Merge what is done", the Roadmap and its place in the list | Stage 3 |
| The Brain and plugins in the bar's tools as panels; the Library tile; starter kits behind the starting points | Stages 4 and 6 |
| The Inbox as one list (until then the yellow button opens Approvals); Loops | Stage 5 |
| "Comment" on the preview | Stage 6 |
| "Share" on the preview; "Free", "See Pro" and the count of Workspaces | Stage 7 |
| Speaking instead of typing | Stage 8 |
| Extra folders for one conversation, saved prompts, a short-answer mode, reading a reply aloud, tabs that sleep | Left out of stage 1's first building; each is added in stage 1 only if the Owner asks, else with the stage nearest to it |

## What it stands on

- The engine's app already has conversations that survive a restart, a terminal, a file editor, a preview and a command search. Stage 1 shows them in GwizaApp's window; it does not write them again. How far each goes is measured first, in the plan.
- The Workspace register, Approval and the Budgets exist. "Asks first" is built on Approval.
- Folder limits are rules GwizaApp applies in its tools, not walls ([foundations](../engineering/foundations.md)). New Workspace says "Agents change files in this folder only"; the app must hold to that for the tools it knows, and the page that explains it says what it cannot stop.
- The engine is not edited. Every change to one of its app's desktop files carries the marker.

## The order of building

Each step ends on the real app, with its checks run.

1. The name, and the four engine tests it puts right.
2. The window in four parts, with today's screens inside it, and the small window.
3. Home.
4. Workspaces as folders, and New Workspace.
5. Sessions in the list, the new Session, the conversation and the message box with its queue.
6. The tool panel: terminal, files, preview.
7. Quick actions, the banner and the sound.
8. The Owner's first run, timed.

## How it is known to be done

- The Owner, on a new data folder, makes a Workspace from an empty folder, starts a Session, asks for a landing page and sees it in the preview, without help.
- He closes the app in the middle and finds the Session as he left it.
- A send from a Session still waits for his Approval, and a Budget still stops spending.
- In a 1280 x 720 window everything can be reached.
- The checks in [GWIZAAPP.md](../../GWIZAAPP.md) pass for GwizaApp's own parts, and the engine's folders are unchanged.
- Everything can be reached by keyboard, and nothing on the screens runs on sample data.

## Open, for the plan

- What the engine's preview, file editor and terminal can do as they are, measured on the real app.
- Whether a Session's Agent can be held to the Workspace's folder for every tool the engine gives it.
- Where the starting points of a new Session lead before the Library exists: a plain first message.
