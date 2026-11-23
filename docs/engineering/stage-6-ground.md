# Stage 6, Plugins: the ground

What the engine's app and Joyfillia already have for stage 6, read from the code on 23 November 2026 at `origin/main` `b4ef9536a66`. Nothing was run, installed or changed: this is a reading, not a measuring. It names the engine, as this folder may. Words are the [glossary](../GLOSSARY.md)'s. No drawing of stage 6 exists yet; the design folder lists "plugins" under "Not designed yet" (`design/README.md`), and the tool panel is already described as showing "preview, files, terminal, Brain or a plugin".

## 1. The engine app's own plugins

**They exist, and they are not a box.**

- **Two kinds.** Bundled plugins are files under `apps/desktop/src/plugins/<name>/plugin.tsx`, found by a glob at build time (`src/plugins/README.md:3-5`, `src/contrib/plugins.ts`). Joyfillia's screens are one of them (`src/plugins/joybot/plugin.tsx:37-118`). Runtime plugins are plain script files loaded after start from `<data folder>/desktop-plugins/<name>/plugin.js` (`src/contrib/runtime-loader.ts:564-580`, `electron/desktop-plugins-root.ts:1`, `:25`).
- **A runtime plugin has the whole app's authority.** The loader says so in its header: "this is NOT a capability boundary … evaluated as ESM in the renderer realm with FULL app authority … The isolation here is *error* isolation only" (`runtime-loader.ts:21-35`). It may import only the app's plugin kit and its UI library (`:5-6`, `:395-405`), which stops a second download, not what the code does. The engine's own lint for its catalogue repeats it: "It is a tripwire for review, not a sandbox" (`hermes_cli/plugin_validate_desktop.py:1-8`).
- **What a plugin is handed** (`src/contrib/plugin.ts:115-193`): the app's registry, the engine's live events, timers, calls to its own web address `/api/plugins/<id>`, a door to the operating system (notifications, opening a link in the browser, revealing a path, file pickers, the clipboard, `:61-89`), running a script in the preview page (`:178-182`), storage under its own key prefix (`:53-59`), and files in its own folder or folders the person grants (`:185-189`, `electron/plugin-files.ts`).
- **"Capabilities"** are declared strings; today only `preview.executeJavaScript` is gated, and the app asks once per page origin (`plugin.ts:206-209`, `src/contrib/plugin-preview.ts:1-20`). Nothing else is gated, because nothing else could be: the code runs beside the app.
- **A standalone runtime plugin starts switched on.** A folder in `desktop-plugins` without the engine's package marker is enabled unless the person switched it off (`runtime-loader.ts:538-541`, `:672-683`). Saving `plugin.js` reloads it in place (`:570-574`).
- **Installing from a git address** exists in the engine's app (`electron/desktop-plugin-install.ts:1-5`): it probes a repository, reads one commit and holds the install to it (`:45-55`). It writes into the same `desktop-plugins` folder, so what it installs has the full authority above.
- **Who can write that folder.** It is in the data folder. Agents on a key run their commands at Windows' Low level and cannot write the data folder (ledger, 22 November 2026, brief 030). Agents on the plan are held by their program's own sandbox to their folders (ledger, 22 November 2026). A program the Owner runs himself can write it.

## 2. Windows, frames and walls in the engine's app

- **The main window** runs with `contextIsolation: true`, `sandbox: true`, `nodeIntegration: false` and `webviewTag: true` (`electron/session-windows.ts:50-58`). The window's page has **no content security policy**: `apps/desktop/index.html:4-7` holds four `meta` lines, none a policy, and only the embed host sets a policy header (`electron/embed-host.ts:80`).
- **Electron 44.9.3** (`apps/desktop/package.json:197`).
- **The preview is a `<webview>`** on a partition of its own family, `persist:hermes-preview…` (`src/app/chat/right-rail/preview-pane.tsx:1125`). The main process gives a preload only to guests of that partition family, by name (`electron/preview-guest-throttle.ts:60-99`, attached at `electron/main.ts:11990-11994`). A guest of another partition gets nothing from that hook; nothing else in the main process checks other webviews.
- **One custom scheme** is registered as privileged, for media (`main.ts:1804-1815`); Electron allows that list to be set once, before the app is ready.
- **A sandboxed frame already exists**: an HTML artifact is shown in `<iframe sandbox="allow-scripts">` with its page as `srcDoc` (`src/app/chat/right-rail/preview-artifact.tsx:79-104`). It has no content policy of its own, so its scripts can still reach the network; the file says only that the app is out of its reach.
- **Smaller windows** the app opens for sign-ins and titles use `sandbox: true` and no node (`electron/challenge-window.ts:122-125`, `link-title-window.ts:22-33`).
- **Not found:** any `will-frame-navigate`, `setPermissionRequestHandler` or `webRequest` filter that applies to a frame or a webview other than the preview. Not measured: whether a sandboxed frame in this window can reach the network by WebRTC or by navigating itself.

## 3. Joyfillia's tool panel

- **Three tools**, one at a time: `type Tool = 'files' | 'preview' | 'terminal'` (`src/plugins/joybot/shell/ToolPanel.tsx:22`), chosen from the bar (`shell/Bar.tsx:40-47`). The panel is one sheet of glass right of the conversation, with a header (title, note, buttons, `:143-174`) and a white card under it (`:176`). The preview shows its pages as tabs when there are several (`:177-197`).
- **Preview sizes exist.** Desktop, tablet and phone (`ToolPanel.tsx:24`, `:145-160`); tablet is 820 px and phone 390 px wide (`shell/Sidebar.tsx:475-477`, `ui/shell.css:104-110`).
- **A picture of the page into the conversation**: `sendPicture` captures the preview's webview and pastes it into the message box (`src/plugins/joybot/hermes.tsx:547-569`).
- **The tabs of the preview** come from the engine's `host.toolPanel.tabs` (`hermes.tsx:514-516`); one page is drawn by the engine's `PreviewTab` (`src/sdk/index.ts:155`), which renders the engine's whole preview pane (`src/app/chat/right-rail/preview.tsx:27-60`).
- **A board of every tab side by side: not found.** Only one page is drawn at a time (`ToolPanel.tsx:191-194`).
- **No plugin tab.** Nothing in `src/plugins/joybot/` opens a plugin, a frame or a webview of its own (searched for `iframe`, `webview` and `plugin`).

## 4. Comments on a page

**The engine has them; Joyfillia hides them.**

- The engine's preview pane has an "Annotate" mode: numbered pins on elements of the page, each with a note (`src/lib/preview-annotate/stack.ts`, `in-page.ts`, overlay driven by `src/app/chat/right-rail/preview-annotate-host.ts:1-40`, state at `preview-pane.tsx:341-346`).
- Sending them puts **each pin's picture of its spot** (`Comment_<n>.png`) and one written prompt into the message box, and never sends the turn by itself (`src/lib/preview-annotate/flush.ts:18-40`).
- An engine tool lets an Agent mark elements too (`tools/annotate_preview_tool.py:1-8`).
- **Joyfillia hides the button**: `ui/shell.css:88-95` sets `button[aria-label='Annotate']` in the panel's preview to `display: none`, with the console and DevTools buttons. Not tried on the real app: whether the mode works inside Joyfillia's panel once the button shows.

## 5. What an Agent can call, and the guard

- **Joyfillia's tools for Agents** come from the add-on's memory provider: `brain_remember`, `brain_search`, `mission_plan` and the Roadmap's tool (`joybot-engine/addon/joybot/__init__.py:202-212`). A new tool is added there.
- **The guard sees every tool call first** (`guard.py:869-967`): a stopped Mission, the Budgets, read only (a call not on `READERS` is refused, `:647-661`), a hand-off, a send outside the Company or a change outside the folder (an Approval card, `:930-967`). In a Task, a run nobody watches, or with approvals off, a send is refused, not asked (`:940-950`).
- **What counts as a send** is read from the call by `outside.py` (`:1-6`, `Send` at `:28-35`). A plugin's own network call is not an Agent's tool call, so the guard would never see it.
- **The add-on's doors** trust the app's sign-in (ledger, 22 November 2026, brief 015), withhold the dashboard's token from `/` and refuse loopback callers below Medium where the engine lets them (ledger, 23 November 2026, 031).
- **Where a reply waits**: a tool call of the add-on runs inside the Agent's turn and may wait for an answer (the Roadmap and `mission_plan` answer at once; the plan's small tool servers answer in 2.4 to 3 s, ledger, 22 November 2026).

## 6. The store, files and keys

- **The store** is one database, `<data folder>\joybot\brain.db` (foundations). It has no table for plugins.
- **The add-on reads and writes a Workspace's files** through its own doors (`dashboard/plugin_api.py:349-406`), only inside the Workspace's folder.
- **Keys**: today an Agent's model key goes to the engine's key store (`plugin.tsx:44-47`). The Vault (keys in Windows' protected storage, handed out by name) is stage 5 and not built (`features.md`, section 6).
- **Approval before spending and before installing software** is stage 5 and not built (`features.md`, section 6). Approval before a send exists.

## 7. What is installed that the first set could use

Read from `apps/desktop/package.json`; the licence of each was not read from its installed files, because this worktree has no `node_modules`.

| Need | Installed | Licence to confirm |
|---|---|---|
| QR codes | `qrcode` 1.5.4 (`:147`) | MIT, as published |
| Icons | `@tabler/icons-react` 3.49.0 (`:109`), which brings `@tabler/icons` 3.49.0 (`pnpm-lock.yaml:2664`) | MIT, as published |
| Icons, other | `lucide-react` 0.577.0 (`:141`) | ISC: not MIT or Apache-2.0, so not used |
| Cleaning drawn markup | `dompurify` 3.4.17 (`:128`) | Offered under Apache-2.0 or MPL-2.0 |
| Fonts | Outfit, Figtree, JetBrains Mono (`licences.md:29-31`) | SIL Open Font License, allowed for fonts |

The board, colours, a data table, pictures, a timer, a notepad and a timeline need no library: a page, its script and a canvas do them.

## What this means for the design

1. **Joyfillia must build the box.** The engine's plugins run with the whole app's authority, by the engine's own words. A plugin of Joyfillia's never uses that door.
2. **The box needs the main process.** A sandboxed frame in the window keeps the app out of a plugin's reach, but the window has no content policy, and a frame's own navigation and other network paths are not walled from the page. A wall on the network needs a session of the plugin's own, which only the main process can set. The edits it needs: a new file of Joyfillia's in `apps/desktop/electron/`, one marked line in `main.ts` to start it, and one marked line in the privileged-scheme list (`main.ts:1804`).
3. **An Agent's action must be a Joyfillia tool**, so that the guard sees it. A plugin's network call is never an Agent's tool call; its reach is fixed when it is installed and walled by the box.
4. **The engine app's disk door is open by default.** An Agent cannot write it today (Low level, plan sandbox), but a plugin found there runs unboxed and switched on.
5. **Comments on a page exist in the engine** and are hidden by one rule of Joyfillia's stylesheet. Showing them is small; the look is new.
6. **Preview sizes exist; a board of all tabs does not.**
7. **Two parts wait on stage 5**: a plugin with its own account needs the Vault, and a paid plugin's money step needs Approval before spending.
8. **The first set can be built on what is installed**: `qrcode` and `@tabler/icons` (MIT, to be confirmed from their installed files), and nothing at all for the other seven.
