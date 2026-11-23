# Stage 7, the online service and the first public release: the plan

Status: **written for the Owner on 23 November 2026, not yet approved.** It follows [the design](stage-7-design.md) and stands on [the ground](../engineering/stage-7-ground.md). Stage 7 is tier 3 as a whole.

## How every phase is worked

Each phase is cut into briefs in `docs/process/briefs/`, one per worker, each with a board row. A brief's "Done when" is a command, and for anything on screen a picture of the real app beside its drawing. The orchestrator runs every check again before a result counts. A phase ends with the fast loop of `CLAUDE.md`; the stage ends with the full run. Every tier 3 phase gets a security review by a different model from the one that built it. A choice the Owner would have been asked is made, written in the [ledger](../decisions/ledger.md), and shown at the end.

**Where the rules live**, so builders working at the same time do not collide:

| Rule | The one module that owns it |
|---|---|
| Every call to the online service; the service's address | `joybot-engine/addon/joybot/online.py` |
| Free's limits, Pro tokens, two computers | `joybot-engine/addon/joybot/licence.py` |
| The check for keys and passwords before anything leaves | `joybot-engine/addon/joybot/secretscan.py` |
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

Every change to the add-on raises `addon/joybot/VERSION`. Only one brief at a time may hold `dashboard/plugin_api.py`, `online.py` or `VERSION`; the board says which. The checks named below are run from the places `CLAUDE.md` gives, with the tools active.

## Phase 0. The five drawings

D1 Your account, D2 Get Pro, D3 Share to the web (with the key check's state), D4 the store, D5 the website's home and prices, drawn in the design file as the design describes them, in the design system, by duplicating the nearest approved drawing. Pictures saved in `design/screens/` once approved, numbered after the numbers stages 4 to 6 have taken (stage 4 takes JF-13 to JF-16); D4 is drawn on a copy of stage 4's Library (JF-15); per the ledger of 23 November, the Owner's direction counts as his yes to build.

- **Owner module:** `design/` (the design file and its pictures).
- **Files:** the design file's five new artboards; their five pictures in `design/screens/`; the table in `design/README.md`.
- **Check:** each picture beside the design's description; no colour or size that is not a token; yellow nowhere but where the Owner is needed.
- **Tier** 1. **Model:** the orchestrator (Fable 5.2, medium), who draws. **Review:** the Owner's look. **Waits on:** nothing. **Real app:** not needed.

## Phase 1. The contract, and the stand-in

The written contract (every call of the design's table, its fields, its errors, what it stores) and a stand-in on the standard library that does exactly that on this computer's own address, with an empty database in a temporary folder for each run. Contract tests that run against any address. The threat model's service rows are tests here: the sixth wrong code fails; an unknown email gets the same answer; an unsigned payment callback is refused; the same event twice counts once; a turn larger than the balance is refused before the model is called; a second starter credit on the same computer id is refused.

- **Owner module:** `joyfillia-online/contract/`, `joyfillia-online/standin/`.
- **Files:** `joyfillia-online/contract/v1.md`, `joyfillia-online/contract/tests/conftest.py`, `joyfillia-online/contract/tests/test_contract.py`, `joyfillia-online/standin/server.py`, `joyfillia-online/standin/books.py`.
- **Check:** `& $env:__HERMES_TEST_PYTHON -m pytest joyfillia-online/contract/tests -q -p no:cacheprovider` passes, with the stand-in started by the tests on a free port of this computer's own address and stopped after.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review of the contract and the stand-in by Sonnet 5.5, high. **Waits on:** nothing; day one. **Real app:** not needed.

## Phase 2. The add-on's one client

`online.py`: every call of the contract, with a time limit; the service's address a constant, with an override only in a run from source and only to this computer's own address; nothing sent that the contract does not list.

- **Owner module:** `online.py`.
- **Files:** `joybot-engine/addon/joybot/online.py`, `joybot-engine/tests/test_online.py`, `joybot-engine/addon/joybot/dashboard/plugin_api.py` (doors under `/online/`), `addon/joybot/VERSION`.
- **Check:** `pytest joybot-engine/tests/test_online.py`: every request body is caught and compared with the contract's list of fields; a key and a Memory put in the store first appear in no request; an override is refused when an install stamp is present, and refused when it is not this computer's address; a service that does not answer ends in the add-on's own sentence; the add-on's whole suite still passes.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** phase 1. **Real app:** not needed.

## Phase 3. Free and Pro on the computer

**3a, Free's limits in the add-on.** `licence.py` counts Workspaces, open Sessions of a Workspace, workers of a team and Agents, and answers "may" or the exact sentence. The doors `/workspaces` and `/teams` ask it; a new door `/licence` gives the counts and answers for the screens. When Pro has ended, what exists stays; only more is refused.

- **Owner module:** `licence.py`.
- **Files:** `joybot-engine/addon/joybot/licence.py`, `joybot-engine/tests/test_licence.py`, `dashboard/plugin_api.py`, `VERSION`.
- **Check:** `pytest test_licence.py`: the fourth Workspace is refused on Free with the sentence; with Pro there is no limit; with eleven Workspaces and Pro ended, all eleven still open and a twelfth is refused.
- **Tier** 2. **Model:** Sonnet 5.5, high. **Review:** first review by Sonnet 5.5, medium, in another thread. **Waits on:** nothing; day one. **Real app:** not needed.

**3b, Free on screen.** The Free line under Home's Workspaces and in New Workspace, as drawn on JF-04 and JF-05; the one-sentence message when a Session, Agent or worker limit is met; the check before hiring's `create` step and before a new Session.

- **Owner module:** the plugin's `licence/` (it shows; the add-on decides).
- **Files:** `apps/desktop/src/plugins/joybot/licence/model.ts` and its test, `screens/HomeWorkspaces.tsx`, `screens/NewWorkspaceDialog.tsx`, `hiring/hire.ts`, `i18n/en/licence.ts`.
- **Check:** `pnpm exec vitest run --project ui src/plugins/joybot` passes with the new tests; on the real app, on a data folder made for the check, the fourth Workspace shows the line and opens Get Pro (once 3c is in); a picture beside JF-04.
- **Tier** 2. **Model:** Opus 5.5, medium. **Review:** Sonnet 5.5, medium. **Waits on:** 3a. **Real app:** yes, for the picture.

**3c, Get Pro and the Pro code.** The dialog D2; "I have a Pro code"; a Pro token checked on the computer with the service's public key; renewal every 7 days; 30 days without a connection; two computers and "Remove".

- **Owner module:** `licence.py` (the token), `online.py` (the calls).
- **Files:** `licence.py`, `test_licence.py`, `online.py`, plugin `licence/GetPro.tsx` and its test.
- **Check:** `pytest test_licence.py` against the stand-in with a key made for the run: a token edited by one byte is refused; a token 31 days old falls back to Free with nothing lost; a third computer moves Pro. vitest of the dialog; on the real app run from source against the stand-in, a code unlocks Pro; a picture beside D2.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** phases 2 and 0 (D2), and the Owner's yes to the cryptography library (Needs the Owner 3). **Real app:** yes.

## Phase 4. The key check

`secretscan.py`: every file of a folder or package is read; shapes of keys, `NAME=value` lines for secret names, `.env` files, long random values in assignments; every value held in the Vault matched exactly once stage 5's Vault exists (a fake of its interface until then). Each finding is a file, a line and a kind; never the value. Pictures and other binary files are skipped by their first bytes, not their names.

- **Owner module:** `secretscan.py`.
- **Files:** `joybot-engine/addon/joybot/secretscan.py`, `joybot-engine/tests/test_secretscan.py`, `VERSION`.
- **Check:** `pytest test_secretscan.py`: key shapes made up at test time are found in html, js, json and md; the text of every finding and every log line is searched for the value and does not hold it; a Vault value is found even with no key shape; a 25 MB folder is checked in under 5 seconds.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** nothing; day one (the Vault's values join when stage 5 lands). **Real app:** not needed.

## Phase 5. Memory in use, and the report to copy

`health.py` reads the memory of the app's processes, the engine and each Agent's program (with the engine's bundled process library, already used by the add-on); it makes the report: versions, memory, settings that are not secret, the last 200 lines of the logs passed through the key check and the engine's own removal. Help in Settings shows memory and "Copy a report".

- **Owner module:** `health.py`.
- **Files:** `joybot-engine/addon/joybot/health.py`, `joybot-engine/tests/test_health.py`, `dashboard/plugin_api.py` (door `/health`), plugin `settings/Help.tsx` and its test, `i18n/en/settings.ts`.
- **Check:** `pytest test_health.py`: with any network call made to fail, the report is still made; a key planted in a log is not in the report; no Memory text and no conversation line is in it. vitest of Help. On the real app the report is copied, pasted into a file and read; a picture of Help.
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

**7a, Joyfillia's release identity.** Under `JOYBOT:` markers in the build config: Joyfillia's publisher and its display name, read from `joyfillia-release/identity.cjs`; no default feed in the engine's repository (a release build without a feed address fails); the link scheme `joyfillia:`; the titles. A check script that loads the config as a release build would and fails on any of the engine maker's names.

- **Owner module:** `joyfillia-release/`.
- **Files:** `apps/desktop/electron-builder.config.cjs`, `joyfillia-release/identity.cjs`, `joyfillia-release/check-identity.mjs`, `joyfillia-release/README.md`.
- **Check:** `node joyfillia-release/check-identity.mjs` prints that no engine maker's name, repository or publisher is left; `git grep -n "JOYBOT:" apps/desktop/electron-builder.config.cjs` lists each change; `pnpm run typecheck` and `pnpm run test:desktop:platforms` fail in no file that passed in the baseline.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** nothing; day one. **Real app:** not needed.

**7b, the add-on inside the package.** Joyfillia's staging step calls the engine's bundle step without editing it, then adds `joybot-engine`. At first start, before the engine starts, the bundled Python runs `install.py` on the data folder when the add-on is missing or older.

- **Owner module:** `joyfillia-release/stage.mjs`; `install.py` for what is copied.
- **Files:** `joyfillia-release/stage.mjs`, `joybot-engine/install.py` (an "only if needed" mode), `joybot-engine/tests/test_install.py`, `apps/desktop/electron/bootstrap-runner.ts` (marked), its test.
- **Check:** `pytest test_install.py`: a new data folder gets the add-on; a second run changes nothing; an older one is brought up to date. The bootstrap test passes.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** 7a. **Real app:** not needed.

**7c, built, test-signed and installed here.** A script makes a test certificate on this computer, signs the package, trusts it only for the trial, and removes both after. The package is installed, started, and a first run is done on a new data folder.

- **Owner module:** `joyfillia-release/`.
- **Files:** `joyfillia-release/build.ps1`, `joyfillia-release/test-sign.ps1`, `joyfillia-release/README.md`.
- **Check:** the script's log shows build, sign, install and removal of the certificate; the installed Joyfillia draws Home on a new data folder; a picture; the computer's certificate list after the trial is as before.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** Sonnet 5.5, high. **Waits on:** 7b, and the Owner's yes to the test certificate or the throwaway desktop (Needs the Owner 4). **Real app:** yes, the installed one.

**7d, an update from this computer's own address, and a forged one refused.** Versions 1.0.0-test.1 and 1.0.0-test.2 are built; Joyfillia's own descriptor writer makes the feed; a feed server on the standard library serves it on this computer's own address; the data folder's feed setting points there. A third package signed with a second test certificate is offered and refused.

- **Owner module:** `joyfillia-release/`.
- **Files:** `joyfillia-release/appinstaller.mjs`, `joyfillia-release/serve-feed.py`, `joyfillia-release/README.md`.
- **Check:** the banner offers the newer version; after restart the app reads test.2; Windows' refusal of the forged package is captured word for word.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** 7c. **Real app:** yes.

**7e, the update settings behind the guard.** First a test of whether an Agent's write to the data folder's `config.yaml` already asks the Owner (the hold on a Workspace's folder); the rule is added only if it does not.

- **Owner module:** `joybot-engine/addon/joybot/folder.py`.
- **Files:** `folder.py`, `joybot-engine/tests/test_folder.py`, `VERSION`.
- **Check:** `pytest test_folder.py`: a file tool's write and a known command's write to `updates.desktop_feed_base_url` both wait for the Owner.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** Sonnet 5.5, high. **Waits on:** nothing; day one. **Real app:** not needed.

## Phase 8. 100 Agents, and proofs 1 to 6

On a data folder made only for this, 100 Agents are registered through the same doors the hire flow uses, by a measuring script. The app's start, Home, opening an Agent, the staff list and memory are measured. Proofs 1 to 6 are run again. Everything made is deleted after.

- **Owner module:** the measurement (`joybot-engine/tests/measure_hundred.py`, beside the existing `measure_recall.py`); the results go in [what is built](../engineering/what-is-built.md), written by the orchestrator.
- **Files:** `joybot-engine/tests/measure_hundred.py`.
- **Check:** the script's output: Home draws in under 5 seconds and an Agent opens in under 2 with 100 registered; memory written down; proofs 1 to 6 each pass or are written up as failed with what was seen.
- **Tier** 2. **Model:** Opus 5.5, medium. **Review:** the orchestrator runs it again. **Waits on:** nothing; day one. Run again on the release build in phase 17. **Real app:** yes, on its own data folder; never the development one.

## Phase 9. Sign in, and Your account

The Sign in dialog; Your account (D1); the account calls through `online.py`; the account's token kept in stage 5's Vault; sign out, sign out everywhere, delete.

- **Owner module:** `online.py` (calls); the Vault (stage 5) for the token; the plugin's `account/`.
- **Files:** `online.py`, `joybot-engine/tests/test_online_account.py`, plugin `account/SignIn.tsx`, `account/Account.tsx`, their tests, `i18n/en/account.ts` (and the page's registration in `plugin.tsx`, by the brief that holds it).
- **Check:** pytest against the stand-in: a code read from the outbox signs in; five wrong codes lock it; the token is in the Vault and in no file or log (searched); sign out removes it. vitest. On the real app run from source against the stand-in, the banner "Test service on this computer" shows; a picture beside D1.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** phase 2, stage 5's Vault, D1. **Real app:** yes.

## Phase 10. Published links

`publish.py` packs the chosen files, runs the key check, and calls the service; Share to the web's "Publish a copy" (D3) with Update, Take down and the key check's state; an Agent's publish is a send and waits on the Approvals screen.

- **Owner module:** `publish.py`; `outside.py` for "it is a send".
- **Files:** `joybot-engine/addon/joybot/publish.py`, `joybot-engine/tests/test_publish.py`, `outside.py`, plugin `share/ShareDialog.tsx` and its test.
- **Check:** pytest against the stand-in: the stand-in holds exactly the chosen files; a planted key shape blocks the publish and no request holds it; a fourth link on Free is refused with the service's sentence; take down removes it; an Agent's publish makes a card. On the real app from source, a page published to the stand-in opens in a browser on this computer; a picture beside D3.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** phases 2 and 4, D3. **Real app:** yes.

## Phase 11. Live links

`live.py` connects outward to the stand-in's relay, takes each visitor request after the password, passes it only to the preview's one address and port, and answers. "Show it live" in the same dialog.

- **Owner module:** `live.py`.
- **Files:** `joybot-engine/addon/joybot/live.py`, `joybot-engine/tests/test_live.py`, plugin `share/ShareDialog.tsx` (the live tab) and its test.
- **Check:** pytest: a request for the engine's port, or with a changed host name, is refused; five wrong passwords close the link; it ends at its time and on "Stop now" within 5 seconds; on Free a second live link is refused. On the real app from source, a page opens through the stand-in's relay; its load time is written down.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** phase 2, phase 10 (the dialog). **Real app:** yes.

## Phase 12. Credits, on the app's side

"Joyfillia credits" as an AI account; the credits token from `online.py`, kept in the Vault; the model picker's credits per usual turn; a call on credits priced from what the service charged, at $0.01 a credit, so the Budgets count it.

- **Owner module:** `books.py` (the price); `online.py` (the token and the prices).
- **Files:** `books.py`, `joybot-engine/tests/test_books.py`, `online.py`, plugin `screens/AccountCard.tsx` and the picker's credits line, their tests.
- **Check:** pytest against the stand-in's models endpoint: a turn is priced at the credits charged; the Company's Budget, set low, pauses the Agent; the token is in no file or log. vitest. On the real app the row reads "Not available yet".
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** phases 2 and 9, stage 5's Vault. **Real app:** yes, for the honest empty row.

## Phase 13. A vendor program switched off for everyone

`online.py` reads the signed notice at start and once a day; stage 2's Company switch obeys it and says why.

- **Owner module:** `online.py` (reading and checking); stage 2's switch for what it turns off.
- **Files:** `online.py`, `joybot-engine/tests/test_online_notices.py`, `plan.py` (stage 2's switch reads the notice).
- **Check:** pytest: a signed notice turns the program off with the sentence; an unsigned or changed notice is ignored; no notice changes nothing.
- **Tier** 3. **Model:** Sonnet 5.5, high. **Review:** security review, Opus 5.5, medium. **Waits on:** phase 2, phase 3c (the signature check). **Real app:** not needed.

## Phase 14. The store and sync, on the app's side

**14a, the store.** `shelf.py` lists, opens and installs items: the service's signature and the package's fingerprint checked, then stage 6's question. The store tab (D4), an item's page, a maker's page, Report it.

- **Owner module:** `shelf.py` for fetching and checking; stage 4's `library.py` for adding a skill, starter kit, design pack, guided Session or prompt to a Workspace; stage 6's installer for a plugin.
- **Files:** `joybot-engine/addon/joybot/shelf.py`, `joybot-engine/tests/test_shelf.py`, the plugin's `library/` (stage 4's folder: the "From other people" shelf) and its test.
- **Check:** pytest: an unsigned or changed package is refused; Report it sends an id and a reason only. vitest. On the real app from source, an item put in the stand-in by the test is installed after the question; a picture beside D4.
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review, Sonnet 5.5, high. **Waits on:** phases 2 and 4, D4, stage 4's Library page, stage 6's plugin contract and installer. **Real app:** yes.

**14b, sync and sharing a plugin.** `sync.py` sends the Owner's own plugins after the key check, and offers them on the other computer with a card that installs nothing until yes; sharing with named people.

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
- **Tier** 3. **Model:** Opus 5.5, high. **Review:** security review by Sonnet 5.5, high, and the final review by Opus 5.5, high, in another thread. **Waits on:** phase 1; the Owner's choice of host and account (Needs the Owner 6, 7), the email sender (8), the payment company (9), the model account (11). If he picks the rented server, most of it is built from the stand-in and run here first. **Real app:** not needed until switch-on.

## Phase 17. Switch-on, and the first public release

In order, each step only with the Owner's yes, each with its own brief and the `cloudroom:risky-changes` skill: the service on staging, contract tests pass; the email sender; the payment company in test mode; Privacy and Terms accepted; the model account; signing; the release build with the public feed and the service's address; the two letters sent by the Owner; the website up; payment live, one real purchase by the Owner and its refund; proofs 1 to 8 run again on the signed release build (proof 8 on the second laptop, light mode on the 8 GB one); the download link given to a stranger.

- **Owner module:** the orchestrator, who keeps the record; each step's own module as above.
- **Files:** the record: [what is built](../engineering/what-is-built.md), the ledger, the board.
- **Check:** each step's check written in its brief; the release is called done only when the design's "How it is known to be done" is met in full.
- **Tier** 3. **Model:** the orchestrator, Fable 5.2, medium, with Opus 5.5, high, for any code a step needs. **Review:** a security review by a different model of the release build and the service before step one of the public part. **Waits on:** every phase before it, and the Owner for each step. **Real app:** yes, the signed one.

## The order: what starts on day one, what waits

```
Day one, no Owner needed:
  0 drawings      1 contract + stand-in      3a Free in the add-on
  4 key check     6a light mode (add-on)     7a release identity
  7e update settings guard                   8 100 Agents, proofs 1-6
  15 website: documents, privacy, terms

After those, still no Owner:
  1  -> 2 one client -> 9* sign in, 10 publish, 11 live, 12* credits, 13 notices
  3a -> 3b Free on screen
  4  -> 5 memory + report -> 6b light mode on screen
  7a -> 7b add-on in the package
  0  -> 3c Get Pro (also needs 2), 10 and 11 (D3), 14a (D4), 15 home and prices (D5)

Waits on another stage:
  9, 12  wait for stage 5's Vault
  14a    waits for stage 4's Library and stage 6's plugin contract; 14b follows 14a and 9

Waits on the Owner:
  3c, 13  his yes to the cryptography library
  7c, 7d  his yes to a test certificate or the throwaway desktop
  16      his host, accounts and keys
  17      his yes at every step, the letters, the second laptop, the release
```

(*) built against the Vault's interface, finished when stage 5 lands.

The proofs that need the real app (3b, 3c, 5, 6b, 7c, 7d, 8, 9 to 12, 14) are given one at a time: one real-app user on this computer. Phases 1, 2, 3a, 4, 6a, 7a, 7b, 7e, 13 and 15 need no real app and can run side by side in their own worktrees, apart from the files only one brief may hold at once.
