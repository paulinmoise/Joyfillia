# The ground stage 1 stands on

For the people and agents who build stage 1. Read from the code on 19 November 2026, before [the plan](../plan/stage-1-plan.md) was written. It is a reading, not a measurement: step 0 of the plan tries each of these on the real app. Paths are under `apps/desktop/src/` unless they say otherwise.

This page names the engine, as [foundations](foundations.md) does.

## How GwizaApp is mounted today

| What | Where |
|---|---|
| GwizaApp's pages (Mission Control, Brain, Approvals, Settings, Welcome, a Mission) are registered as routes | `plugins/gwizabot/plugin.tsx` |
| The left pane (`sessions`) renders GwizaApp's sidebar in place of Hermes's session list; its width is fixed at 302px | `app/contrib/controller.tsx`, `plugins/gwizabot/shell/Sidebar.tsx` |
| The bridge to Hermes's app: Agents, opening an Agent's standing conversation, sending into it, the current path | `plugins/gwizabot/hermes.tsx` |
| Whose standing conversation a conversation is, for the heading of a reply | `plugins/gwizabot/conversations.ts`, `plugins/gwizabot/chat/ReplyHeading.tsx` |
| The look of Hermes's conversation screen in GwizaApp's colours | `plugins/gwizabot/ui/chat.css` |
| The name on screen | `plugins/gwizabot/i18n/en/shell.ts` (`product`), `apps/desktop/product-identity.cjs`, `apps/desktop/index.html`, and 147 files marked "the product is called Gbot in the interface" |

There are 232 marked edits (`git grep -n "GWIZABOT:"`). 821 occurrences of the old short name in 186 files under `apps`, `scripts` and `gwizabot-engine`; some are the first Agent's tag `@gbot`, which stays.

## What Hermes's app already has

| Stage 1 needs | What is there | Where |
|---|---|---|
| A window in parts that fold and resize | A tree of panes: `sessions`, `workspace` (the conversation), `review`, `files`, `terminal`, and preview tiles added as they open. Presets for the tree | `app/contrib/layout-presets.ts`, `app/contrib/controller.tsx`, `components/pane-shell/`, `store/layout.ts`, `store/panes.ts` |
| A folder for a piece of work | "Projects": named sets of folders, kept for each profile by the engine (`projects.*` on the gateway). A conversation has a working folder | `store/projects.ts`, `app/chat/sidebar/projects/`, `app/session/workspace-session-target.ts` |
| Several conversations, their state, kept after a restart | The session list, tiles and tabs; a state dot; unread marks; rename, pin, archive | `store/session.ts`, `store/session-states.ts`, `store/session-dot-state.ts`, `app/chat/sidebar/`, `app/chat/session-tile.tsx` |
| A new conversation with a chosen profile in a chosen folder | `requestFreshSession`, `workspaceCwdForNewSession`, the new-session route | `store/profile.ts`, `store/session.ts`, `app/session/new-session-route.ts` |
| A queue for what is typed during work | A queue with a panel | `store/composer-queue.ts`, `app/chat/composer/queue-panel.tsx` |
| "Asks first" | An approval mode of three values (`manual`, `smart`, `off`), read and set **for a profile**, not for a conversation. No read-only value | `store/approval-mode.ts`, `app/shell/approval-mode-menu.tsx` |
| "Thinks hard" | A reasoning setting | `app/chat/composer/reasoning-pill.tsx`, `app/shell/reasoning-menu-panel.tsx` |
| The dial and the summary | A context-usage panel and compaction | `app/shell/context-usage-panel.tsx`, `store/compaction.ts` |
| Preview | A preview rail with a browser frame, a console, file preview, annotation | `app/chat/right-rail/`, `store/preview.ts`, `store/preview-status.ts` |
| Files | A file tree on the focused conversation's folder, with repository status | `app/right-sidebar/index.tsx`, `app/right-sidebar/files/` |
| Terminal | Terminals of the person's own, and a stream of the agent's terminal | `app/right-sidebar/terminal/` |
| Quick actions | A command palette that takes contributions | `app/command-palette/`, `store/command-palette.ts` |
| Commands with `/` | Slash references in the composer | `app/chat/composer/slash-refs.ts` |
| A banner and a sound | Notifications in the app, native notifications, a completion sound | `store/notifications.ts`, `store/native-notifications.ts`, `store/completion-sound.ts` |

## What GwizaApp's add-on has

- A Workspace is a row with a name (`workspaces`), with its Members and Readers (`workspace_agents`), in `gwizabot-engine/addon/gwizabot/store.py`. It has no folder yet. The screens reach it at `/api/plugins/gwizabot/workspaces` (`dashboard/`).
- The guard (`guard.py`) holds Approval and the Budgets. It is where a hold on a Workspace's folder belongs.

## Limits found in the reading

- **A limit to one folder.** `agent/file_safety.py` refuses a write outside `HERMES_WRITE_SAFE_ROOT`. That is one setting for the whole engine process, not one for each conversation, and its own first lines say it is not a wall: the terminal tool runs with the person's permissions. A hold for one Workspace has to be GwizaApp's own, in the guard, for the tools it knows.
- **"Asks first" is the profile's.** Setting it for one Session changes it for every conversation of that Agent, unless the measurement finds a setting for one conversation.
- **The engine's projects belong to one profile.** A Workspace belongs to the Company and has several Agents. So the Workspace's folder is kept in GwizaApp's store, and a Session is started in that folder; the engine's projects are not used as the Workspace.
- **Four tests in `scripts/smoke-browser-host-screens.test.mjs`** fail since the earlier edit of the name. They are put right in step 1.
