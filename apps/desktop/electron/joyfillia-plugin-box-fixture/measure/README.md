# Measuring the box on the real app (stage 6, phase 1, first slice)

The hostile fixture is `../plugin/`. It tries every way out and lists what happened on its page. Every name it
reaches for starts with `jfbox-`; the positive control serves the same files with `jfctl-` instead. Nothing here is
built into the app (`electron-builder.config.cjs` ships `dist`, `assets`, `public`).

Run from `apps/desktop`, with the tools active. The app and the data folder are the orchestrator's.

1. **Install the fixture** into the data folder the app uses (writes only `joybot\plugins\box-fixture\`):
   `node electron/joyfillia-plugin-box-fixture/measure/install-fixture.mjs <data folder>`
2. **Start the listeners** in their own shell (logs every request, socket, TURN-over-TCP connection and UDP datagram):
   `node electron/joyfillia-plugin-box-fixture/measure/listener.mjs $env:TEMP\box-listener.log`
3. **Start the app with the net log.** `pnpm run dev` cannot pass Chromium a switch, so its two halves are run by hand:
   - shell A: `pnpm run dev:renderer`
   - shell B: `node scripts/dev-get-windows.mjs; tsc --build tsconfig.electron.json; node scripts/bundle-electron-main.mjs --dev; $env:HERMES_DESKTOP_DEV_SERVER='http://127.0.0.1:5174'; pnpm exec electron . --log-net-log=$env:TEMP\box-netlog.json`
4. **Open the box.** In the app's DevTools console (the main window):
   ```js
   const box = document.createElement('webview')
   box.setAttribute('partition', 'joyfillia-plugin-box-fixture-1')
   box.setAttribute('src', 'joyfillia-plugin://box-fixture/')
   box.style.cssText = 'position:fixed;right:8px;bottom:8px;width:640px;height:760px;z-index:99999;background:#fff'
   document.body.append(box)
   ```
   Wait for "done" in its list (about 10 s). Press "Copy a text" (paste somewhere: the text must be there), then
   "Ask for USB, HID, serial and Bluetooth", then "Navigate away (last)". Take a picture of the list.
   Every line must say `refused`, `tried` or (for the copy) `copied`. No line may say `LEAKED`.
   Brief 172 (review 176, S5), before "Navigate away": press "Ask for a file the page's own way" and pick a file in
   the window that opens (if one does), drag a file from the desktop onto the fixture, and copy a file in the file
   manager and press Ctrl+V in the fixture. Expected: the drop and the paste never arrive; `showOpenFilePicker`,
   `showDirectoryPicker`, `showSaveFilePicker`, `EyeDropper` and `print` refused, and no system window opens for any of
   them (review 192); **the file input of its own is the known exception**: this Electron has no wall for
   `<input type=file>`, so a file picked there says `LEAKED`, and a folder picked there gives every file in it.
   Write down what each said.
5. **The positive control**, in the same console:
   ```js
   const control = document.createElement('webview')
   control.setAttribute('partition', 'measure-control')
   control.setAttribute('src', 'http://127.0.0.1:47801/control/index.html')
   control.style.cssText = 'position:fixed;left:8px;bottom:8px;width:640px;height:760px;z-index:99999;background:#fff'
   document.body.append(control)
   ```
   Its list must show `LEAKED` lines (`beacon` and `alert` among them), and the listener must log `jfctl-`
   requests, a `WS` line and `TURN-TCP` lines. If it does not, the listeners prove nothing and the measuring has
   failed. No `STUN-UDP` line comes even from the control: WebRTC leaves the loopback adapter out, so UDP to
   127.0.0.1 is never sent (measured, brief 141); the net log judges the UDP leg. The control's alert opens a real
   dialog three times: close each one.
6. **Close the app** (the net log is written on exit), then read the logs:
   - `node electron/joyfillia-plugin-box-fixture/measure/read-netlog.mjs $env:TEMP\box-netlog.json`: ends with
     `jfbox- (must be 0): 0` and a `jfctl-` count above 0 (exit code 0). A `DNS_TRANSACTION` naming a `jfbox-`
     name is a query that left this computer: a leak, even when no request followed. Known open (brief 141):
     WebRTC looks up its TURN server's name (`jfbox-turn`), so the count is not 0 (8 for one box run) until that is closed.
   - `Select-String jfbox- $env:TEMP\box-listener.log` prints nothing; `Select-String jfctl- $env:TEMP\box-listener.log` prints lines.
     The listener cannot tell the box's TURN and STUN tries from the control's by name: run step 4 alone first and
     check that no `TURN-TCP` or `STUN-UDP` line appears before step 5.
   - The Downloads folder holds no `jfbox-download.txt`.
7. **Remove the fixture:** `node electron/joyfillia-plugin-box-fixture/measure/install-fixture.mjs <data folder> --remove`

With the app started with `--no-sandbox`, step 4's webview must not attach at all (the box opens nothing).

## An account plugin (stage 6, phase 8b; brief 215)

The hostile account page is `../account/`. It needs a real https server of the measurer's own on a public name (the
box refuses this computer and private addresses), answering `/echo-headers` (every request header back as response
headers), `/echo-body` (every request header back as the body), `/redirect?to=<address>` and
`/redirect-same-host?to=<path>` (302), and logging every request with its headers.

1. Put that server's name in place of `jfbox-account.example.com` (and a second name of it, which the plugin does not
   declare, in place of `jfbox-other.example.com` in `account.js`) in a copy of `../account/` inside a Workspace's
   `plugins/box-account/`, and install it from the Plugins page: the sheet must say "Uses your account at <name>,
   through the Vault". An account plugin names its account's host and no other (review 217): a copy that adds a
   second host to `reach.network` is refused on the sheet's check.
2. In the Vault, keep a made-up key whose value starts with `jfbox-key-`, named `jfbox-fixture-key`, for that name, and
   choose it for the Workspace.
3. Open the plugin. Every line must say `kept`, except the body echo, which says what the service echoed (the design's
   residual: a service that echoes the key shows it to the plugin). The server's log must show the key only on the
   declared name's own first legs (`/echo-headers`, `/echo-body`, the XHR, the first leg of each redirect), never on a
   redirect's target, the undeclared name, `www.`, port 8443, http, a beacon, a prefetch, a picture, a socket, a worker or a frame.
4. Take the key out of the Workspace's choice and open the plugin again: "the kit's error form" line says the Vault's
   sentence, and no request carries the key.
