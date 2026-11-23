# Joyfillia's release

This folder holds what makes a build of the app Joyfillia's, and nothing of the engine. It is `joyfillia-release/` in [stage 7's plan](../../docs/plan/stage-7-plan.md) and moves there on the Owner's yes to new top folders (ledger, 23 November 2026).

## What is here

| File | What it does |
|---|---|
| `identity.cjs` | The one place Joyfillia's release values live: display name, publisher display name, installer title, link scheme, the package's Name and Publisher, the test Name and test Publisher, the feed address, the online service's address and the public keys by purpose. `releaseValues(env)` gives the values a build is made with. |
| `identity.d.cts` | Its types, for the app's TypeScript. |
| `check-identity.mjs` | The check of phase 7a. Run from the repository root: `node joybot-engine/release/check-identity.mjs`. |

## Release or test

A build is a release only when `JOYFILLIA_RELEASE=1` is set when it is built; any other value than `1`, `0` or unset fails. Nothing else is read. The build step (which writes the install stamp) and the packaging step must agree: `before-build.mjs` refuses to package when the stamp's release values are not the ones the packaging step uses. A signing service whose publisher (`AZURE_SIGN_PUBLISHER`) is not the package's Publisher fails the build.

- **A release** takes Joyfillia's Name (`Joyfillia.Joyfillia`), its Publisher and its feed address from `identity.cjs`. The Publisher is a placeholder until the Owner's signing identity gives the real one (Needs the Owner 5 and 6), and the feed address is empty until his download host exists; a release build with either fails. A Publisher changed after the first release leaves every install without updates, so it is fixed once.
- **The online service** a release's add-on talks to (`serviceUrl`, a canonical https base) and the **public keys** it checks signed things with (`publicKeys`, the public halves by purpose in `signing.py`'s shape: `{ pro, notice, store }`, each a list of `{ id, key }`) come from `identity.cjs` like the feed. Both are optional: a release without them is offline. A plain-http address, or keys `signing.py` could not fully read, fail the build. Only public halves are ever written here. The app's version is not in the stamp block: the app knows it.
- **Every other build** carries the test Name `Joyfillia.JoyfilliaTest` and the test Publisher `CN=Joyfillia Test`, and publishes no feed, no service address and no keys. A test install never shares Joyfillia's identity.
- Joyfillia has two variants of its own, held to the same rules: the default one, and its bundled one, with Python inside and the App Installer updater (`HERMES_DESKTOP_VARIANT=bundled` with `JOYFILLIA_BUNDLED=1`, so `cross-env JOYFILLIA_BUNDLED=1 pnpm run dist:bundled`). The engine's variants (light, bundled without the flag, store, channel builds) keep their own names; a release asked of one of them fails. `isJoyfilliaVariant(env)` and `isJoyfilliaBuild(env, channelRequest)` in `identity.cjs` are the one rule.

The build config (`apps/desktop/electron-builder.config.cjs`), the product identity (`apps/desktop/product-identity.cjs`, for the bundled variant's names) and the stamp writer (`apps/desktop/scripts/write-build-stamp.mjs`) read these values under `JOYBOT:` markers. The stamp of Joyfillia's own builds carries them in its `joyfillia` field (`release`, `packageName`, `publisher`, `feedBaseUrl`, `serviceUrl`, `publicKeys`), read in the app only by `joyfilliaReleaseFromStamp` (`apps/desktop/electron/updater/feed-config.ts`); `scripts/bundle-electron-main.mjs` names a bundled build from its stamp, never from the environment. The engine's `scripts/msix-shared.mjs` and its publisher are not edited, and Joyfillia's builds do not read them.

## Where an update may come from

- A build stamped release reads its feed only from its install stamp and ignores `updates.desktop_feed_base_url` in the data folder's `config.yaml`, on Windows and the Mac. A build stamped non-release honours that setting, held to https or plain http on this computer's own address. A stamped build with no release values counts as a release with no feed: it does not update by itself. (`apps/desktop/electron/updater/feed-config.ts`.)
- Before App Installer opens a downloaded descriptor, the app checks it (`verifyJoyfilliaDescriptor`, `apps/desktop/electron/updater/app-installer.ts`). A refused descriptor is deleted and never opened. It must:
  - give as its own `Uri` exactly the address the app fetched it from: `<feed>/win32/<channel>/<channel>.appinstaller`;
  - name exactly one `MainPackage` or `MainBundle`, with this build's Name and Publisher, served from the same origin as the descriptor and under the feed's own path;
  - give both versions as four numbers;
  - add nothing else: no dependencies, optional or related packages, and **no `UpdateSettings`**. With update settings, Windows would update the package by itself from the registered address, around the app's check. Joyfillia's descriptor writer (phase 7d) therefore writes none.
  - be plain: UTF-8, no document type, comments, prefixes, entities beyond the five plain ones, line breaks inside values, or text between elements.

The check runs again when the descriptor is opened, and App Installer gets a fresh copy, in a new folder, of the very bytes that passed: a descriptor changed during the backend's teardown is refused.

A build of one of the engine's channels made from this repository has no release values in its stamp, so it counts as a release with no feed and does not update by itself. That is intended: such builds are not Joyfillia's.

## The link scheme

The running app registers `joyfillia://` (`joyfillia-dev://` from source) and accepts nothing else; the Copilot key opens `joyfillia://copilot-key/…`. The scheme comes from `identity.cjs` through `apps/desktop/electron/deep-link-protocol.ts`.
