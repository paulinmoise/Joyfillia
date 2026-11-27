# The bridge and who calls it

The bridge is what the app's window may ask of its main process: the object `window.hermesDesktop`, made in `apps/desktop/electron/preload.ts:32`. It has 283 calls. Code running in the window, the app's own page or a driven one, may make any of them with any arguments. This page says which ones Joyfillia's beta screens make. It is a reading of the code (brief 261, the first part of brief 259's step 7), not a measurement on the real app.

**How it was read.** For each call in `preload.ts`, the renderer files (`apps/desktop/src`, tests left out) that name the bridge and use the call's name were listed, then checked by hand. Reachability by imports does not help: Joyfillia's folder reaches 2,237 of the renderer's 2,305 files through the SDK. So "made by Joyfillia's screens" below means a call written in Joyfillia's folder, in the SDK it uses, or in the two engine panes its Tool panel draws. The engine's own shell (start-up, connection, updates, the window itself) runs in the beta too and makes many more calls. Only a run on the real app can say which ones (259, step 7, slice 0).

## 1. Calls in Joyfillia's own folder (`src/plugins/joybot`)

| Call | Where | What for |
|---|---|---|
| `api` (`hermes:api`) | `plugin.tsx:71`, `:73` | Every screen's requests to the engine |
| `openExternal` | `licence/GetPro.tsx:204`, `plugins/PayTheMaker.tsx:263`, `screens/AccountCard.tsx:159`, `screens/ConnectedApps.tsx:306`, `shell/SaveAndShare.tsx:167` | Web addresses only |
| `selectPaths` | `hermes.tsx:224` | Choosing a Workspace's folder |
| `revealPath` (`hermes:fs:reveal`) | `hermes.tsx:745` | Showing a folder in the file manager |
| `capturePreview` | `hermes.tsx:540` | A picture of the preview |
| `notify` | `books/reminders.ts:99` | The system notice for a card that waits |
| `onPluginBoxPress` | `plugins/Box.tsx:152` | A press inside a plugin's box |

## 2. Calls through the SDK (`src/sdk`) that Joyfillia's screens use

`cloud.status`, `connections.list`, `getAgentRoster`, `getProfileRoutes` (`sdk/index.ts`, `sdk/profile-request.ts`), `spellcheckDictionary` (`sdk/spellcheck.ts`).

## 3. Calls of the two engine panes the Tool panel draws

The preview (`PreviewTab`, `sdk/index.ts:155`, the engine's `app/chat/right-rail/`) and the Owner's own terminal (`TerminalPanel`, `sdk/index.ts:156`, the engine's `app/right-sidebar/terminal/`).

| Call | Where | Note |
|---|---|---|
| `terminal.start`, `.attach`, `.write`, `.resize`, `.cwd`, `.dispose` | `terminal-session-attempt.ts:165` (start), `use-terminal-session.ts`, `cwd-tracking.ts` | A shell at the app's own level. Asked for by `ToolPanel.tsx:122` (`wantTerminal`, `hermes.tsx:516`) and drawn at `ToolPanel.tsx:317` |
| `writeTextFile` | `preview-file.tsx:1073`, through `lib/desktop-fs.ts:172` | Saving a file edited in the preview |
| `readFileText`, `readFileDataUrl` | `preview-file.tsx`, through `lib/desktop-fs.ts` | Showing a file |
| `openExternal` with a local path or `file:` | `preview-pane.tsx:1144`, `preview-artifact.tsx:73`, `preview-browser-bar.tsx:106` | Opening a file with its program |
| `saveImageBuffer`, `openPreviewInBrowser` | `preview-artifact.tsx:54-73` | Writes bytes under any short extension into the app's storage, then opens it |
| `readClipboard` | `terminal-input-bindings.ts` | Pasting into the terminal |
| `watchPreviewFile`, `stopPreviewFileWatch`, `onPreviewFileChanged`, `zoom.get`, `profile.get`, `profile.set`, `contextMenuCopyImage`, `contextMenuGuestAddWord`, the preview guest's activity calls, `windowRelay`, `setPreviewGuestHidden`, `onPowerResume` | the same folders | Housekeeping |

## 4. Calls no renderer code makes

Found by the reading, checked by hand: `getGatewayWsUrl` (`preload.ts:73`; the page uses `getGatewayWsUrlFor`) and `stopFindInPage` (`preload.ts:763`). These two can be refused outright, but they reach little. The first scan also listed six others; they are used through an alias (`const api = window.hermesDesktop?.screenshot`) and are not unused.

## 5. Calls made only by engine screens the beta hides: the candidates

Every other call is made by an engine screen. Those that most help a driven window, read as made by no screen of the beta outside sections 1 to 3:

| Call | What a driven window gains | Its engine callers |
|---|---|---|
| `installDesktopPlugin`, `removeDesktopPlugin` (`preload.ts:623`) | Code from a repository put into the app | `app/settings/plugin-install-run.ts` |
| `openDir` (`hermes:fs:openDir`, `preload.ts:521`) | **Makes any folder main may make, then opens it.** A folder named `joybot-low-off` in the data folder switches Low off: `low.py:103` asks only whether the name exists | `capabilities/plugins/plugins-tab.tsx:86`, `chat/preview-attachment.tsx:115`, `thread/assistant-message.tsx:953` |
| `renamePath`, `trashPath` (`hermes:fs:rename`, `:trash`, `preload.ts:526`, `:528`) | Renames any file of the data folder to `joybot-low-off`; puts Joyfillia's settings in the bin | `store/file-actions.ts`, through `lib/desktop-fs.ts` |

Before any of these is refused, a run on the real app (259, slice 0) should confirm that the beta's shell does not make it.
