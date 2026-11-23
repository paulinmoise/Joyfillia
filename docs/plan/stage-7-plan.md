# Stage 7, the online service and the first public release: the plan

Status: **written for the Owner on 23 November 2026, not yet approved; corrected after the second reading the same day** (brief 051; what changed is at the foot of [the design](stage-7-design.md#changed-after-the-second-reading-23-november-2026)). It follows [the design](stage-7-design.md) and stands on [the ground](../engineering/stage-7-ground.md). Stage 7 is tier 3 as a whole.

**The two new folders, until the Owner's yes** (Needs the Owner 2; ledger, 23 November 2026, (4)): wherever this plan writes `joyfillia-online/x`, build `joybot-engine/online/x`; wherever it writes `joyfillia-release/x`, build `joybot-engine/release/x`. They move once, on his yes.

**Stage 5 and stage 6 by their interfaces.** Their designs are corrected at the same time (briefs 053, 054). A phase here that leans on the Vault or the plugin contract uses the interface named in the design's "What it stands on", against a fake of it until that stage lands, and never reaches into its files.

## How every phase is worked

Each phase is cut into briefs in `docs/process/briefs/`, one per worker, each with a board row. A brief's "Done when" is a command, and for anything on screen a picture of the real app beside its drawing. The orchestrator runs every check again before a result counts. A phase ends with the fast loop of `CLAUDE.md`; the stage ends with the full run. Every tier 3 phase gets a security review by a different model from the one that built it. A choice the Owner would have been asked is made, written in the [ledger](../decisions/ledger.md), and shown at the end.

**Where the rules live**, so builders working at the same time do not collide:

| Rule | The one module that owns it |
|---|---|
| Every call the add-on makes to the online service; the service's address; the credits provider's entry in the engine's settings, written from that address | `joybot-engine/addon/joybot/online.py` |
| The release values the add-on is given (release or not, the service's address, the public keys) | the app's install stamp, handed at spawn by `apps/desktop/electron/backend-env.ts` (marked); read by `online.py` and `signing.py` |
| Every signature check: keys by purpose, key ids, serials, end dates, rotation | `joybot-engine/addon/joybot/signing.py` |
| Free's limits, what a Pro token means, two computers | `joybot-engine/addon/joybot/licence.py` |
| Packing what leaves, and the check for keys and passwords on the packed bytes | `joybot-engine/addon/joybot/secretscan.py` |
| Memory in use, the report to copy | `joybot-engine/addon/joybot/health.py` |
| Light mode's limit on Agents at work | `joybot-engine/addon/joybot/attach.py` (where the limit of Tasks already is) |
| Publishing a copy | `joybot-engine/addon/joybot/publish.py` |
| A live link | `joybot-engine/addon/joybot/live.py` |
| The store's client, sync | `joybot-engine/addon/joybot/shelf.py`, `sync.py` |
| The price of a call on credits | `joybot-engine/addon/joybot/books.py` (where call prices already are) |
| What counts as a send (publish, live link, broker call) | `joybot-engine/addon/joybot/outside.py` |
| The contract between app and service | `joyfillia-online/contract/` |
| The stand-in | `joyfillia-online/standin/` |
| The real service | `joyfillia-online/service/` |
| The website | `joyfillia-online/site/` |
| Joyfillia's release identity and packaging steps | `joyfillia-release/`, plus marked lines in `apps/desktop/electron-builder.config.cjs` |
| Where an update may come from (a release ignores the feed setting; the descriptor's Name and Publisher checked) | `joyfillia-release/identity.cjs` for the values; marked lines in `apps/desktop/electron/main.ts` (`resolveDesktopFeedBaseUrl`) and `electron/updater/app-installer.ts` |
| The link scheme the running app registers | `joyfillia-release/identity.cjs`; marked lines in `electron/main.ts`, `electron/deep-link-protocol.ts`, `apps/desktop/scripts/before-build.mjs` |
| The guard asking before an Agent writes the update settings or the credits provider's entry | `joybot-engine/addon/joybot/folder.py` (a second layer, not the stop) |

Every change to the add-on raises `addon/joybot/VERSION`. **Shared files: only one brief at a time may hold each**, and the board says which: `dashboard/plugin_api.py`, `online.py`, `VERSION`, `folder.py` (7e, 12), `apps/desktop/electron/main.ts` (7a; stage 6's two marked lines), `apps/desktop/electron-builder.config.cjs` (7a; stage 8's phase 3), `apps/desktop/electron/backend-env.ts` (2). So the phases that touch `VERSION` or `plugin_api.py` (2, 2b, 3a, 4, 6a, 7e, and later 5, 9, 12, 13) are merged one after another, even where the order below lets them start the same day. The checks named below are run from the places `CLAUDE.md` gives, with the tools active.

## Phase 0. The five drawings

D1 Your account, D2 Get Pro, D3 Share to the web (with the key check's state), D4 the store, D5 the website's home and prices, drawn in the design file as the design describes them, in the design system, by duplicating the nearest approved drawing. Pictures saved in `design/screens/` once approved, numbered after the numbers stages 4 to 6 have taken (stage 4 takes JF-13 to JF-16); D4 is drawn on a copy of stage 4's Library (JF-15); per the ledger of 23 November, the Owner's direction counts as his yes to build.

- **Owner module:** `design/` (the design file and its pictures).
- **Files:** the design file's five new artboards; their five pictures in `design/screens/`; the table in `design/README.md`.
- **Check:** each picture beside the design's description; no colour or size that is not a token; yellow nowhere but where the Owner is needed.
- **Tier** 1. **Model:** the orchestrator (Fable 5.2, medium), who draws. **Review:** the Owner's look. **Waits on:** nothing. **Real app:** not needed.

## Phase 1. The contract, and the stand-in

The written contract (every call of the design's table, its fields, its errors, what it stores, its limits in numbers) and a stand-in on the standard library that does exactly that on this computer's own address, with an empty database in a temporary folder for each run. Contract tests that run against any address. The threat model's service rows are tests here: the sixth wrong code fails; the fourth code for an email in an hour is refused; a computer name with a link in it is not in the outbox's email; an unknown email gets the same answer; an unsigned payment callback is refused; the same event twice counts once; a turn larger than the balance is refused before the model is called; the credits charged come back by request id (`GET /v1/credits/charges`); a second starter credit on the same computer id is refused; a second move of a Pro code inside 7 days is refused; a renewed code ends the old one; a live link's password is stored only as a slow salted hash and five wrong tries close the link; every signed answer names its purpose, key id, serial and end date.

- **Owner module:** `joyfillia-online/contract/`, `joyfillia-online/standin/`.
- **Files:** `joyfillia-online/contract/v1.md`, `joyfillia-online/contract/tests/conftest.py`, `joyfillia-online/contract/tests/test_contract.py`, `joyfillia-online/standin/server.py`, `joyfillia-online/standin/books.py`.
- **Check:** `& $env:__HERMES_TEST_PYTHON -m pytest joyfillia-online/contract/tests -q -p no:cacheprovider` passes, with the stand-in started by the tests on a free port of this computer's own address and stopped after.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review of the contract and the stand-in by Sonnet 5.5, high. **Waits on:** nothing; day one. **Real app:** not needed.

## Phase 2. The add-on's one client

`online.py`: every call of the contract the add-on makes, with a time limit; the service's address and the release flag read from the environment the app hands it at spawn, from its install stamp; an override of the address only when the flag says non-release, and only to this computer's own address; all three refused, with a sentence, when the data folder's `.env` names them (the engine loads that file over the environment, `hermes_cli/env_loader.py:652-659`); nothing sent that the contract does not list. On the app's side, `backend-env.ts` adds the three values from the stamp, under a marker.

- **Owner module:** `online.py`; the app's `backend-env.ts` for what is handed.
- **Files:** `joybot-engine/addon/joybot/online.py`, `joybot-engine/tests/test_online.py`, `joybot-engine/addon/joybot/dashboard/plugin_api.py` (doors under `/online/`), `addon/joybot/VERSION`, `apps/desktop/electron/backend-env.ts` (marked) and its test.
- **Check:** `pytest joybot-engine/tests/test_online.py`: every request body is caught and compared with the contract's list of fields; a key and a Memory put in the store first appear in no request; an override is refused when the flag says release, and refused when it is not this computer's address; `.env` naming the address makes every call refuse with the sentence; a service that does not answer ends in the add-on's own sentence; the add-on's whole suite still passes. vitest of `backend-env.ts`: a stamped build hands the three values, an unstamped one hands "non-release".
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** phase 1. **Real app:** not needed.

## Phase 2b. Signatures, in one module

`signing.py`: checks a signed thing for one purpose (Pro token, notice, store package) with that purpose's public key, by key id; refuses another purpose's key, an end date passed, and a serial lower than the highest already seen for that purpose (kept in the store); takes the public keys from the environment the app hands (phase 2), with the next key accepted beside the current one so a key can be replaced by a release. Uses the cryptography library already installed with the engine (ledger, 23 November 2026: no yes needed).

- **Owner module:** `signing.py`.
- **Files:** `joybot-engine/addon/joybot/signing.py`, `joybot-engine/tests/test_signing.py`, `store.py` (the highest serial per purpose; migration by the store's own pattern), `VERSION`.
- **Check:** `pytest test_signing.py` with keys made for the run: a thing edited by one byte is refused; a Pro token offered as a notice is refused; an old serial after a newer one is refused; an expired one is refused; a thing signed by the next key passes once that key is shipped.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** nothing to start (a fake of phase 2's environment until it lands); day one. **Real app:** not needed.

## Phase 3. Free and Pro on the computer

**3a, Free's limits in the add-on.** `licence.py` counts Workspaces, open Sessions of a Workspace, workers of a team and Agents, and answers "may" or the exact sentence. The doors `/workspaces` and `/teams` ask it, and refuse; a new door `/licence` gives the counts and answers for the screens. Sessions and Agents are started by the plugin through the engine, so for them the plugin asks `/licence` before the step (3b): a check, not a wall (design, choice 5). When Pro has ended, what exists stays; only more is refused.

- **Owner module:** `licence.py`.
- **Files:** `joybot-engine/addon/joybot/licence.py`, `joybot-engine/tests/test_licence.py`, `dashboard/plugin_api.py`, `VERSION`.
- **Check:** `pytest test_licence.py`: the fourth Workspace and the second team's fourth worker are refused at their doors on Free with their sentences; `/licence` answers "no" with its sentence for the sixth open Session and the fifth Agent; with Pro there is no limit; with eleven Workspaces and Pro ended, all eleven still open and a twelfth is refused.
- **Tier** 2. **Model:** Sonnet 5.5, high. **Review:** first review by Sonnet 5.5, medium, in another thread. **Waits on:** nothing; day one. **Real app:** not needed.

**3b, Free on screen.** The Free line under Home's Workspaces and in New Workspace, as drawn on JF-04 and JF-05; the one-sentence message when a Session, Agent or worker limit is met; the check before hiring's `create` step and before a new Session.

- **Owner module:** the plugin's `licence/` (it shows; the add-on decides).
- **Files:** `apps/desktop/src/plugins/joybot/licence/model.ts` and its test, `screens/HomeWorkspaces.tsx`, `screens/NewWorkspaceDialog.tsx`, `hiring/hire.ts`, `i18n/en/licence.ts`.
- **Check:** `pnpm exec vitest run --project ui src/plugins/joybot` passes with the new tests; on the real app, on a data folder made for the check, the fourth Workspace shows the line and opens Get Pro (once 3c is in); a picture beside JF-04.
- **Tier** 2. **Model:** Opus 5.5, medium. **Review:** Sonnet 5.5, medium. **Waits on:** 3a. **Real app:** yes, for the picture.

**3c, Get Pro and the Pro code.** The dialog D2; "I have a Pro code"; a Pro token checked on the computer by `signing.py` with the Pro key; renewal every 7 days; 30 days without a connection (for the lifetime price, as the Owner decides, Needs the Owner 11; until then as monthly and yearly); two computers and "Remove"; a move at most once in 7 days, and the computer that loses Pro shows why.

- **Owner module:** `licence.py` (what the token means), `signing.py` (its signature), `online.py` (the calls).
- **Files:** `licence.py`, `test_licence.py`, `online.py`, plugin `licence/GetPro.tsx` and its test.
- **Check:** `pytest test_licence.py` against the stand-in with keys made for the run: a token edited by one byte is refused; a token 31 days old falls back to Free with nothing lost; a third computer moves Pro; a second move inside 7 days is refused; the computer that lost Pro reads why. vitest of the dialog; on the real app run from source against the stand-in, a code unlocks Pro; a picture beside D2.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** phases 2, 2b and 0 (D2). **Real app:** yes.

## Phase 4. The key check

`secretscan.py` packs what is to leave and checks the packed bytes; its caller sends exactly those bytes (`publish.py`, `sync.py`, a store submission). Packing refuses links, junctions, hard links and alternate data streams. The check reads every byte of every file, skipping nothing by name or first bytes: shapes of keys, the JWT shape, a plan's sign-in tokens by their shapes, `NAME=value` lines for secret names, `.env` files, long random values in assignments; every value held in the Vault matched exactly through the Vault's match call once stage 5 lands (a fake of that interface until then). Archives (zip, docx, xlsx, pptx) are opened and their files checked; compressed streams in PDF and PNG are opened and checked; a picture passes only when the standard library reads its structure to the end mark with nothing after it; any other binary file is refused with its sentence. Each finding is a file, a line and a kind; never the value. No library is added; Pillow, though installed with the engine, is not used (its licence is outside MIT and Apache-2.0).

- **Owner module:** `secretscan.py`.
- **Files:** `joybot-engine/addon/joybot/secretscan.py`, `joybot-engine/tests/test_secretscan.py`, `VERSION`.
- **Check:** `pytest test_secretscan.py`: key shapes made up at test time are found in html, js, json and md; a PNG header followed by a key is caught; a zip holding a `.env` is caught; a junction (or, off Windows, a link) to a folder outside is refused; a file changed after packing is not in what is returned; a JWT and a plan sign-in token shape are found; an unknown binary is refused; the text of every finding and every log line is searched for the value and does not hold it; a Vault value is found even with no key shape; a 25 MB folder is checked in under 5 seconds.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** nothing; day one (the Vault's values join when stage 5 lands). **Real app:** not needed.

## Phase 5. Memory in use, and the report to copy

`health.py` reads the memory of the app's processes, the engine and each Agent's program (with the engine's bundled process library, already used by the add-on); it makes the report from named fields only: versions, memory, settings that are not secret. Log lines (the last 200) are added only on the Owner's press, shown to him in full before copying, after the key check and the engine's own removal called with `force=True`. Help in Settings shows memory and "Copy a report".

- **Owner module:** `health.py`.
- **Files:** `joybot-engine/addon/joybot/health.py`, `joybot-engine/tests/test_health.py`, `dashboard/plugin_api.py` (door `/health`), plugin `settings/Help.tsx` and its test, `i18n/en/settings.ts`.
- **Check:** `pytest test_health.py`: with any network call made to fail, the report is still made; without the press, no log line is in it; with the press, a key planted in a log is not in it even with the engine's redaction switched off in config; a tool error holding a sentence is not in it without the press; no Memory text and no conversation line is in it. vitest of Help, including the lines shown before copying. On the real app the report is copied, pasted into a file and read; a picture of Help.
- **Tier** 3 (personal data in logs). **Model:** Opus 5.5, medium. **Review:** security review, Sonnet 5.5, high. **Waits on:** phase 4. **Real app:** yes.

## Phase 6. Light mode

**6a, in the add-on.** A light mode setting, on by default at 8 GB or less; with it, the limit of board Tasks at once is 2, and a count of Agents at work is offered to the screens.

- **Owner module:** `attach.py`.
- **Files:** `joybot-engine/addon/joybot/attach.py`, `joybot-engine/tests/test_attach.py`, `VERSION`.
- **Check:** `pytest test_attach.py`: light on gives 2, light off gives the memory's own number; a number the Owner set by hand is kept.
- **Tier** 2. **Model:** Sonnet 5.5, high. **Review:** Sonnet 5.5, medium, another thread. **Waits on:** nothing; day one. **Real app:** not needed.

**6b, on screen.** The switch in Settings; the one-time card on Home; a third Agent's turn waits with a line that says so; the preview's page put to sleep when its tool is hidden.

- **Owner module:** the plugin's `settings/` and `shell/ToolPanel.tsx`.
- **Files:** `settings/` (the switch), `screens/Home.tsx` (the card), `shell/ToolPanel.tsx`, `i18n/en/settings.ts`, their tests.
- **Check:** vitest passes; on the real app, light mode on, the Chief of Staff and one Agent work and a third waits; memory written down with phase 5's reading, with and without light mode.
- **Tier** 2. **Model:** Opus 5.5, medium. **Review:** Sonnet 5.5, medium. **Waits on:** 6a, phase 5. **Real app:** yes.

## Phase 7. The installer and updates, proved on this computer

**Not to be started until: this corrected text of 7a is on `main` (findings 1, 3 and 4 of brief 051). A builder already on 7a stops, reads it, and redoes its work against the Files below before going on.**

**7a, Joyfillia's release identity, and where an update may come from.** Under `JOYBOT:` markers in the build config: Joyfillia's publisher and its display name, read from `joyfillia-release/identity.cjs` (the engine's `scripts/msix-shared.mjs` and its `OUT_OF_STORE_PUBLISHER` are not edited; the config stops reading the publisher from them); no default feed in the engine's repository (a release build without a feed address fails); the link scheme `joyfillia:`; the titles. The Publisher is a placeholder that fails a release build until the Owner's signing identity gives the real one (Needs the Owner 5, 6); every test build carries a test Name. The link scheme also where the running app and its manifest name it: `electron/main.ts:17357-17359` (`HERMES_PROTOCOL`, `DEEPLINK_SCHEMES`), `electron/deep-link-protocol.ts`, `scripts/before-build.mjs:123` (`hermes://copilot-key`). Where an update may come from: a build stamped release ignores `updates.desktop_feed_base_url` and uses its stamp's feed address (`resolveDesktopFeedBaseUrl`, `main.ts:3667`), for Windows and the Mac updater (`main.ts:3492`); before App Installer is opened, the downloaded descriptor's main package Name and Publisher, its address and the absence of anything else are checked against the identity, after the engine's own pattern (`electron/updater/channel-windows-host.ts:9-60`), and a refused descriptor is never opened. A check script that loads the config as a release build would and fails on any of the engine maker's names, and greps the built main bundle too.

- **Owner module:** `joyfillia-release/` for the values; the marked lines for where they are used.
- **Files:** `apps/desktop/electron-builder.config.cjs`, `apps/desktop/electron/main.ts`, `apps/desktop/electron/deep-link-protocol.ts` and its test, `apps/desktop/scripts/before-build.mjs`, `apps/desktop/electron/updater/app-installer.ts` and `app-installer-strategy.test.ts`, `apps/desktop/electron/updater/feed-config.ts` and its test, `joyfillia-release/identity.cjs`, `joyfillia-release/check-identity.mjs`, `joyfillia-release/README.md`.
- **Check:** `node joyfillia-release/check-identity.mjs` prints that no engine maker's name, repository, publisher or `hermes` scheme is left in the config or the built main bundle, and that a release build with the placeholder Publisher fails; vitest of the updater: a release-stamped build ignores a feed setting in `config.yaml`, a non-release one honours a loopback feed, a descriptor naming another Name, another Publisher, another address or an extra package is refused and never opened; the deep-link test registers `joyfillia` and not `hermes`; `git grep -n "JOYBOT:"` over the files above lists each change; `pnpm run typecheck` and `pnpm run test:desktop:platforms` fail in no file that passed in the baseline.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** nothing; day one (holds `main.ts` and the build config; see the shared files). **Real app:** not needed.

**7b, the add-on inside the package.** Joyfillia's staging step calls the engine's bundle step without editing it, then adds `joybot-engine`. At first start, before the engine starts, the bundled Python runs `install.py` on the data folder when the add-on is missing or older.

- **Owner module:** `joyfillia-release/stage.mjs`; `install.py` for what is copied.
- **Files:** `joyfillia-release/stage.mjs`, `joybot-engine/install.py` (an "only if needed" mode), `joybot-engine/tests/test_install.py`, `apps/desktop/electron/bootstrap-runner.ts` (marked), its test.
- **Check:** `pytest test_install.py`: a new data folder gets the add-on; a second run changes nothing; an older one is brought up to date. The bootstrap test passes.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** 7a. **Real app:** not needed.

**7c, built, test-signed and installed here.** A script makes a test certificate on this computer, signs a package stamped non-release with the test Name, trusts the certificate only for the trial, and removes both after. The package is installed, started, and a first run is done on a new data folder.

- **Owner module:** `joyfillia-release/`.
- **Files:** `joyfillia-release/build.ps1`, `joyfillia-release/test-sign.ps1`, `joyfillia-release/README.md`.
- **Check:** the script's log shows build, sign, install and removal of the certificate; the installed Joyfillia draws Home on a new data folder; a picture; the computer's certificate list after the trial is as before.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** Sonnet 5.5, high. **Waits on:** 7b, and the Owner's yes to the test certificates or the throwaway desktop (Needs the Owner 3). **Real app:** yes, the installed one.

**Not to be started until: 7a's corrected rules (a release build ignores the feed setting; the descriptor's Name and Publisher are checked) are merged, and the Owner's yes (Needs the Owner 3) covers trusting both test certificates for the trial.**

**7d, an update from this computer's own address, and a forged one refused.** Versions 1.0.0-test.1 and 1.0.0-test.2 are built, stamped non-release, with the test Name; Joyfillia's own descriptor writer makes the feed, with the publisher from `identity.cjs`; a feed server on the standard library serves it on this computer's own address; the data folder's feed setting points there. A second test certificate, with a different subject, is made and trusted for the trial too, so a refusal is for identity, not trust. Three forgeries are offered: a package of the test Name signed with the second certificate; a descriptor naming a package of another Name; a descriptor naming another Publisher. Both certificates are removed after.

- **Owner module:** `joyfillia-release/`.
- **Files:** `joyfillia-release/appinstaller.mjs`, `joyfillia-release/serve-feed.py`, `joyfillia-release/test-sign.ps1` (the second certificate), `joyfillia-release/README.md`.
- **Check:** the banner offers the newer version; after restart the app reads test.2; each of the three forgeries is refused, by the app's descriptor check or by Windows, and each refusal is captured word for word with who refused it; the computer's certificate list after the trial is as before.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** 7a, 7c. **Real app:** yes.

**7e, the update settings behind the guard.** A second layer, not the stop (the stop is 7a's: a release build ignores the setting). `folder.py` says itself it is a tripwire, not a wall, and it does not see work outside a Workspace. First a test of whether an Agent's write to the data folder's `config.yaml` already asks the Owner (the hold on a Workspace's folder); the rule is added only if it does not, for work in a Workspace and outside one.

- **Owner module:** `joybot-engine/addon/joybot/folder.py`.
- **Files:** `folder.py`, `joybot-engine/tests/test_folder.py`, `VERSION`.
- **Check:** `pytest test_folder.py`: a file tool's write and a known command's write to `updates.desktop_feed_base_url` both wait for the Owner, from a Workspace's Session and from an Agent's standing conversation.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** Sonnet 5.5, high. **Waits on:** nothing; day one. **Real app:** not needed.

## Phase 8. 100 Agents, and proofs 1 to 6

On a data folder made only for this, 100 Agents are registered through the same doors the hire flow uses, by a measuring script. The app's start, Home, opening an Agent, the staff list and memory are measured. Proofs 1 to 6 are run again. Everything made is deleted after.

- **Owner module:** the measurement (`joybot-engine/tests/measure_hundred.py`, beside the existing `measure_recall.py`); the results go in [what is built](../engineering/what-is-built.md), written by the orchestrator.
- **Files:** `joybot-engine/tests/measure_hundred.py`.
- **Check:** the script's output: Home draws in under 5 seconds and an Agent opens in under 2 with 100 registered; memory written down; proofs 1 to 6 each pass or are written up as failed with what was seen.
- **Tier** 2. **Model:** Opus 5.5, medium. **Review:** the orchestrator runs it again. **Waits on:** nothing; day one. Run again on the release build in phase 17. **Real app:** yes, on its own data folder; never the development one.

## Phase 9. Sign in, and Your account

The Sign in dialog; Your account (D1); the account calls through `online.py`; the account's token kept in stage 5's Vault; sign out, sign out everywhere, delete.

- **Owner module:** `online.py` (calls); the Vault (stage 5), by its interface, for the token; the plugin's `account/`.
- **Files:** `online.py`, `joybot-engine/tests/test_online_account.py`, plugin `account/SignIn.tsx`, `account/Account.tsx`, their tests, `i18n/en/account.ts` (and the page's registration in `plugin.tsx`, by the brief that holds it).
- **Check:** pytest against the stand-in: a code read from the outbox signs in; five wrong codes lock it; the token is in the Vault and in no file or log (searched); sign out removes it. vitest. On the real app run from source against the stand-in, the banner "Test service on this computer" shows; a picture beside D1.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** phase 2, D1. Built against the Vault's interface (a fake of it), finished when stage 5's Vault lands. **Real app:** yes.

## Phase 10. Published links

`publish.py` has `secretscan.py` pack and check the chosen files, and sends exactly the bytes it was given back; Share to the web's "Publish a copy" (D3) with Update, Take down and the key check's state; an Agent's publish is a send and waits on the Approvals screen.

- **Owner module:** `publish.py`; `outside.py` for "it is a send".
- **Files:** `joybot-engine/addon/joybot/publish.py`, `joybot-engine/tests/test_publish.py`, `outside.py`, plugin `share/ShareDialog.tsx` and its test.
- **Check:** pytest against the stand-in: the stand-in holds exactly the chosen files, byte for byte as packed; a planted key shape blocks the publish and no request holds it; a file changed after the check is not what is sent; a fourth link on Free is refused with the service's sentence; take down removes it; an Agent's publish makes a card. On the real app from source, a page published to the stand-in opens in a browser on this computer; a picture beside D3.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** phases 2 and 4, D3. **Real app:** yes.

## Phase 11. Live links

`live.py` connects outward to the stand-in's relay, takes each visitor request after the service has checked the password, passes it only to the preview's one loopback address and port, and answers. "Show it live" in the same dialog, naming the port and the program listening on it; an Agent's request for a live link shows the same on its Approval card.

- **Owner module:** `live.py`.
- **Files:** `joybot-engine/addon/joybot/live.py`, `joybot-engine/tests/test_live.py`, plugin `share/ShareDialog.tsx` (the live tab) and its test.
- **Check:** pytest: a request for the engine's port, or with a changed host name, is refused; five wrong passwords close the link (checked at the stand-in, which holds only a slow salted hash); the program on the port is named in the dialog's data; it ends at its time and on "Stop now" within 5 seconds; on Free a second live link is refused. On the real app from source, a page opens through the stand-in's relay; its load time is written down.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** phase 2, phase 10 (the dialog). **Real app:** yes.

## Phase 12. Credits, on the app's side

**Not to be started until: phase 1's contract and stand-in answer `GET /v1/credits/charges` by request id, and 7e is merged (12 adds the credits provider's entry to its rule).**

"Joyfillia credits" as an AI account. The engine makes the turn itself (design, part 3), so: `online.py` writes the credits provider's entry in the engine's settings, its address from the release's service address, at every load, and puts it back if it was changed; the guard asks before an Agent writes it (`folder.py`, beside 7e's rule); the credits token from `online.py` reaches the engine only through stage 5's secret source, by its interface, never `.env` or `config.yaml`; the model picker's credits per usual turn; `books.py` reads the credits charged back by request id and replaces the engine's estimate for that call, at $0.01 a credit, so the Budgets count it.

- **Owner module:** `books.py` (the price); `online.py` (the token, the provider's entry and the prices); `folder.py` (asking before an Agent changes the entry).
- **Files:** `books.py`, `joybot-engine/tests/test_books.py`, `online.py`, `joybot-engine/tests/test_online_credits.py`, `folder.py`, `test_folder.py`, plugin `screens/AccountCard.tsx` and the picker's credits line, their tests, `VERSION`.
- **Check:** pytest against the stand-in's models endpoint: a turn is priced at the credits charged, read back by its request id, not at the engine's estimate; the Company's Budget, set low, pauses the Agent; a provider entry pointed elsewhere is written back at the next load; an Agent's write to it waits for the Owner; the token is in no file or log, `.env` and `config.yaml` included. vitest. On the real app the row reads "Not available yet".
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** phases 1, 2, 9 and 7e. Built against the secret source's interface (a fake of it), finished when stage 5 lands. **Real app:** yes, for the honest empty row.

## Phase 13. A vendor program switched off for everyone

`online.py` reads the signed notice at start and once a day and has `signing.py` check it with the notice key; stage 2's Company switch obeys it and says why.

- **Owner module:** `online.py` (reading); `signing.py` (checking); stage 2's switch for what it turns off.
- **Files:** `online.py`, `joybot-engine/tests/test_online_notices.py`, `plan.py` (stage 2's switch reads the notice).
- **Check:** pytest: a signed notice turns the program off with the sentence; an unsigned or changed notice is ignored; an older notice after a newer one is ignored; a Pro token offered as a notice is ignored; an expired notice is ignored; no notice changes nothing.
- **Tier** 3. **Model:** Sonnet 5.5, high. **Review:** security review, Opus 5.5, medium. **Waits on:** phases 2 and 2b. **Real app:** not needed.

## Phase 14. The store and sync, on the app's side

**14a, the store.** `shelf.py` lists, opens and installs items: the service's signature (store key, by `signing.py`) and the package's fingerprint checked, then stage 6's question. The store tab (D4), an item's page, a maker's page, Report it.

- **Owner module:** `shelf.py` for fetching; `signing.py` for the signature; stage 4's `library.py` for adding a skill, starter kit, design pack, guided Session or prompt to a Workspace; stage 6's installer for a plugin.
- **Files:** `joybot-engine/addon/joybot/shelf.py`, `joybot-engine/tests/test_shelf.py`, the plugin's `library/` (stage 4's folder: the "From other people" shelf) and its test.
- **Check:** pytest: an unsigned or changed package is refused; Report it sends an id and a reason only. vitest. On the real app from source, an item put in the stand-in by the test is installed after the question; a picture beside D4.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** phases 2, 2b and 4, D4, stage 4's Library page, stage 6's plugin contract and installer (by their interface). **Real app:** yes.

**14b, sync and sharing a plugin.** `sync.py` sends the Owner's own plugins as `secretscan.py` packed and checked them, and offers them on the other computer with a card that installs nothing until yes; sharing with named people.

- **Owner module:** `sync.py`.
- **Files:** `joybot-engine/addon/joybot/sync.py`, `joybot-engine/tests/test_sync.py`, plugin card on the Approvals screen and the switch on Your account, their tests.
- **Check:** pytest with two data folders as two computers: a plugin waits for the yes; keys, sign-ins and the Brain are never in a request (searched); a changed package is refused.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** 14a, phase 9. **Real app:** yes.

## Phase 15. The website, as files

Home, Prices, Documents, Privacy and Terms (drafts) in the design system. A check script.

- **Owner module:** `joyfillia-online/site/`.
- **Files:** `joyfillia-online/site/index.html`, `prices.html`, `docs/`, `privacy.html`, `terms.html`, `site.css` (the tokens, copied at build from the kit), `check_site.py`.
- **Check:** `python joyfillia-online/site/check_site.py`: every link resolves; every price and limit equals [Free and Pro](../product/free-and-pro.md); no other product is named; served on this computer's own address, pictures beside D5.
- **Tier** 1. **Model:** Sonnet 5.5, medium. **Review:** Haiku 5.5 runs the check and reports. **Waits on:** nothing for Documents, Privacy and Terms; D5 for Home and Prices. **Real app:** not needed.

## Phase 16. The real service

The service itself, on the host the Owner picks, passing the same contract tests as the stand-in, plus what only the service does: sending codes by email, the payment company's callbacks, the models endpoint with metering, storing and serving published copies, the relay for live links, the store's queue page, sync, the notices, the broker's place. Cut in six briefs: accounts and email; Pro and payment; credits; links and the relay; the store, sync and the queue; notices.

- **Owner module:** `joyfillia-online/service/`.
- **Files:** under `joyfillia-online/service/`, decided by the host; each brief names its own.
- **Check:** the contract tests (phase 1's command, with the address of a staging copy of the service); for payment, a purchase and a refund in the payment company's test mode; a security review of every brief before anything faces the public.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review by Sonnet 5.5, high, and the final review by Opus 5.5, high, in another thread. **Waits on:** phase 1; the Owner's domain and choice of host and account (Needs the Owner 7, 8), the email sender (9), the payment company (10), the model account (13). If he picks the rented server, most of it is built from the stand-in and run here first. **Real app:** not needed until switch-on.

## Phase 17. Switch-on, and the first public release

In order, each step only with the Owner's yes, each with its own brief and the `cloudroom:risky-changes` skill: the service on staging, contract tests pass; the email sender; the payment company in test mode; Privacy and Terms accepted; the model account; signing, and the package's Name and Publisher fixed from it (started first, as Needs the Owner 5 is the slowest); the release build with the public feed, the service's address and the public keys in its stamp; the two letters sent by the Owner; the website up; payment live, one real purchase by the Owner and its refund; proofs 1 to 8 run again on the signed release build (proof 8 on the second laptop, light mode on the 8 GB one); the download link given to a stranger.

- **Owner module:** the orchestrator, who keeps the record; each step's own module as above.
- **Files:** the record: [what is built](../engineering/what-is-built.md), the ledger, the board.
- **Check:** each step's check written in its brief; the release is called done only when the design's "How it is known to be done" is met in full.
- **Tier** 3. **Model:** the orchestrator, Fable 5.2, medium, with Opus 5.5, high, for any code a step needs. **Review:** a security review by a different model of the release build and the service before step one of the public part. **Waits on:** every phase before it, and the Owner for each step. **Real app:** yes, the signed one.

## The order: what starts on day one, what waits

```
Day one, no Owner needed:
  0 drawings      1 contract + stand-in      2b signatures      3a Free in the add-on
  4 key check     6a light mode (add-on)     7a release identity, feed rule (corrected text first)
  7e update settings guard                   8 100 Agents, proofs 1-6
  15 website: documents, privacy, terms
  (2b, 3a, 4, 6a and 7e all raise VERSION: they start together, merge one after another)

After those, still no Owner:
  1  -> 2 one client -> 9* sign in, 10 publish, 11 live, 13 notices (also 2b)
  1, 2, 9*, 7e -> 12* credits
  3a -> 3b Free on screen
  4  -> 5 memory + report -> 6b light mode on screen
  7a -> 7b add-on in the package
  0  -> 3c Get Pro (also needs 2, 2b), 10 and 11 (D3), 14a (D4, also 2b), 15 home and prices (D5)

Waits on another stage:
  14a    waits for stage 4's Library and stage 6's plugin contract; 14b follows 14a and 9

Waits on the Owner:
  7c, 7d  his yes to two test certificates or the throwaway desktop (Needs 3); 7d also waits on 7a
  16      his domain, host, accounts and keys (Needs 7 to 10, 13)
  17      his yes at every step, the signing identity and the package's identity (Needs 5, 6, started first), the letters, the second laptop, the release
```

(*) built against the Vault's interface (the secret source, for 12), finished when stage 5 lands; they do not wait for it to start.

The proofs that need the real app (3b, 3c, 5, 6b, 7c, 7d, 8, 9 to 12, 14) are given one at a time: one real-app user on this computer. Phases 1, 2, 2b, 3a, 4, 6a, 7a, 7b, 7e, 13 and 15 need no real app and can run side by side in their own worktrees, apart from the shared files only one brief may hold at once (see "Where the rules live").
