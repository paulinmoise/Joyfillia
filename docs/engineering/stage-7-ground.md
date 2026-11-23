# Stages 7 and 8, the online service, the release and after: the ground

What the engine, its app and Joyfillia already have for every part of stages 7 and 8, read from the code on 23 November 2026. Nothing was run, built, installed or changed: this is a reading, not a measuring. It names the engine, as this folder may. Words are the [glossary](../GLOSSARY.md)'s. Line numbers are those of the files at the commit this page was written on.

## 1. Joyfillia has nothing online yet

- **No call to an online service of Joyfillia's own exists.** No module of the add-on (`joybot-engine/addon/joybot/`) or of the plugin (`apps/desktop/src/plugins/joybot/`) talks to an address of Joyfillia's. The only outward calls of the add-on are to a model provider, to check a key (`keycheck.py:1-7`: "The key is sent to the provider it belongs to and nowhere else"), and git to a folder's own online copy (`history_online.py`).
- **No account, no Free, no Pro.** Searched the plugin's words (`i18n/en/`) and screens for "Free" and "Pro": nothing but unrelated words. No count of Workspaces, Sessions, workers or Agents is checked anywhere. Home's drawing shows the Free limit under the Workspaces (`design/screens/JF-04-home.png`, ledger 19 November) and New Workspace shows where the person stands on Free (`JF-05`); neither line is built.
- **The doors a limit would stand behind exist.** A Workspace is made at `POST /workspaces` (`dashboard/plugin_api.py:266-276`, `store.py:841`); a team at `POST /teams` (`plugin_api.py:1460`); a Mission at `POST /missions` (`:1300`). Hiring is done by the plugin step by step (`hiring/hire.ts:16`, order `text, create, key, record, attach, workspace, finish`); the `create` step makes the engine's profile through the engine app's own door, not the add-on's.
- **Usage statistics are already off.** The engine asks every new user to share them; the add-on answers no and does not ask (`attach.py:183-189`, `shared_metrics: enabled False, send False`).

## 2. The installer and updates, in the engine's app

**The engine's app already builds a Windows package and updates it. It is set up for the engine maker's release, not Joyfillia's.**

- **One config file** builds every installer: `apps/desktop/electron-builder.config.cjs`. On Windows the only target is the system's own package format, MSIX (`:235-244`), at least Windows 11 22H2 (`minVersion '10.0.22621.0'`, `:266`). A "bundled" build puts the engine's own Python and its programs inside (`:132-134`; `package.json:39-40`, `payload` then `dist:bundled`), so a person needs no Python.
- **Joyfillia's identity is half done.** `product-identity.cjs:12-14` and `:39-41` (marked `JOYBOT:`) give the default build the name Joyfillia, the app id `com.joyfillia.desktop` (`:74`) and the package name `Joyfillia.Joyfillia` (`:81`). `package.json:3` says `Joyfillia`; its version is `0.0.0` (`:5`).
- **What still carries the engine maker's names** in a Joyfillia build:
  - the package's publisher, the engine maker's signing certificate subject (`electron-builder.config.cjs:252`, from `scripts/msix-shared.mjs:43-44`), and its display name (`:253`);
  - the default place the update feed is published to: the engine's own code repository, when no storage address is set (`:60`, `:96-102`);
  - the link scheme the app registers, `hermes:` (`:78-83`);
  - the Mac disk image's title (`:208`) and the Linux maintainer (`:283`).
- **Signing** is done by a cloud signing service when four environment variables are set (`:340-352`), through `scripts/batch-sign-binaries.mjs` and `scripts/sign-msix.mjs`. Without them nothing is signed. A package Windows installs must be signed by a certificate the computer trusts.
- **How a packaged install updates on Windows** (`electron/app-updater.ts:1-19`): it was installed from a small descriptor file (`.appinstaller`) that Windows remembers as its update source. The app asks Windows whether a newer version is there (`:70-74`, through `hermes_cli/windows_appinstaller_update.py` run by the bundled Python, 20 seconds at most, `electron/appinstaller-checker.ts:15`), shows its own prompt, closes cleanly and hands the descriptor to Windows, which swaps the whole package (`:101-126`). The feed lives under `win32/<channel>/` (`:32-37`); Joyfillia's channel is `latest` (`product-identity.cjs:76`).
- **The feed address** is fixed at build to an https address with nothing else in it (`update-feed.cjs:18-38`). One override exists: `updates.desktop_feed_base_url` in the data folder's `config.yaml` (`electron/updater/feed-config.ts:7-52`). It must be https, or plain http on this computer's own address (`electron/updater/channel-protocol.ts:198-215`). The comment says why: "the descriptor is fetched and opened unverified" (`feed-config.ts:13-14`). What protects an update is the package's own signature, which Windows checks against the installed package's publisher.
- **An update report** is kept as a file and handed to the engine on the next start (`electron/updater/update-metrics.ts:1-7`). Whether the engine sends it on depends on the shared statistics, which the add-on keeps off (section 1).
- The Mac side exists too: disk image and zip (`electron-builder.config.cjs:143-234`), Mac signing and notarising (`scripts/mac-sign.mjs`, `scripts/notarize.mjs`), its own feed (`update-feed.cjs:5-16`, `electron/updater/mac.ts`). It builds only on a Mac.

## 3. A report when something breaks, and memory in use

- **The engine can gather a report, and its share command uploads it.** `hermes_cli/dump.py` collects versions and settings; `hermes_cli/debug.py:24-31` uploads a report to two public paste sites and deletes it later (`:34-119`). Joyfillia must not use that command: it sends the report outside the Company.
- **Removing secrets from text** exists in the engine: `agent/redact.py` (2,000 lines): known key prefixes (`:171`), `NAME=value` for names like KEY, TOKEN, SECRET, PASSWORD (`:255-256`), command-line flags, connection strings, and exact values registered from a vault (`:54-93`). On by default (`:111`). It is an engine function, not published for add-ons.
- **The main process's crashes** are written to `desktop.log` (`electron/crash-forensics.ts:1-10`).
- **Memory in use is not shown anywhere.** The app reads its own processes' figures only to decide about the graphics card on Linux (`electron/main.ts:13505`). The add-on reads the computer's total memory with the engine's `psutil` (`attach.py:222-228`). The last measurement on record is "about 1.6 GB with the app open and one Agent, in a development build" ([what is built](what-is-built.md#the-numbers)).

## 4. Light mode

- **One part exists:** the add-on sets how many board Tasks may run at once from the computer's memory: 2 below 12 GB, 4 below 24 GB, 8 above (`attach.py:214-219`, written at `:239-241` unless the Owner set it).
- **Missing:** a switch, a limit on Agents at work outside Missions (Sessions, Rooms, Loops), tabs that sleep (left out of stage 1, ledger 19 November), and any measurement on an 8 GB computer. Requirements name the target: 8 GB, the Chief of Staff plus one Agent at work, keyword search only (`docs/product/requirements.md:22`). The Brain's search is keyword search today.
- The engine's app has a variant called "light" (`product-identity.cjs:15-19`). It is a client for an engine on another computer, not a mode for small laptops, and is not built from this fork.

## 5. Links and the store

- **Publishing a page: nothing.** No tool, door or screen publishes files to a web address.
- **Live links: nothing.** Searched the engine's tools, CLI, gateway and plugins for a tunnel: no hit that opens one. Nothing passes a visitor through to a program on this computer.
- **The engine's catalogue of plugins** (`plugin-catalog/`, one file per entry, `README.md`) is the engine maker's list of engine plugins, admitted by a person who merges each entry. It is not Joyfillia's store and is not used; it shows the same rule the store needs (checked by a person before it appears).
- **Joyfillia's plugins do not exist yet.** Their contract is stage 6's (brief 037). The store and sync can only be built on it.

## 6. Hosted models

- **An Agent on a key** calls a provider with that key (stage 2). The engine also accepts a custom provider with an address and a key ([ledger](../decisions/ledger.md), 20 November: kept in the engine's own settings). A service of Joyfillia's that speaks the same way could be one more provider, with a token of its own in place of a key.
- **The price of a call** is the engine's estimate from list prices (`guard.py:206`, foundations "Engine functions that are not promised to stay"). A call on credits would need its price from the service, not from the list.
- **Budgets** count every priced call and stop at the limit (`budget.py`, `guard.py:363-385`, `:588-604`).

## 7. The phone

- **The engine has about 25 messaging adapters** (`plugins/platforms/`), each a way to talk to an Agent from a messaging app. A command that needs the person's yes can be answered from the phone with buttons or `/approve` (`gateway/platforms/base_exec_approval.py:1-13`). That is the engine's own question before a dangerous command, not Joyfillia's Approval card.
- **The engine's app has a screen to set them up** (`apps/desktop/src/app/messaging/index.tsx`, 1,242 lines), with a list of who may write (`allowlist-field.tsx`). Some platforms can be reached through a relay of the engine maker's (`relay-link.tsx`, `index.tsx:751-855`); that routes messages through a service outside the Company.
- **Joyfillia's Approval cards are not sent to any messaging app.** Approvals live in the add-on's store and are answered on the Approvals screen.
- A phone app: nothing.

## 8. Voice

- **Speech to text on the computer** exists in the engine: a local model (`tools/transcription_local.py:238`, `:298`) and a managed local program that fetches and checks its model on first use (`tools/transcription_whisper_cpp.py:1`). Cloud services by key exist too (`tools/transcription_cloud.py`).
- **Reading aloud** exists: local speech (`tools/tts_tool_local.py`, `tools/neutts_synth.py`) and providers by key (`tools/tts_tool_openai.py`). A voice conversation mode exists (`tools/voice_mode.py`, `tools/voice_live.py`).
- **The engine's app records the microphone** in the message box (`apps/desktop/src/app/chat/composer/hooks/use-mic-recorder.ts`).
- None of it has been checked in Joyfillia (features: "In the engine, not checked"). Reading a reply aloud was left out of stage 1 (ledger 19 November). The licences of the local voice models were not read.

## 9. Another computer: a Mac, the cloud

- **A Mac build** is set up in the engine's app (section 2). Joyfillia's add-on has Windows-only parts: the plan's starter is a `.cmd` (ledger 21 November, brief 023), commands at Low integrity (brief 031), and the Vault planned in Windows' protected storage (stage 5).
- **An engine on another computer:** the engine's app can drive an engine on a Linux or Mac machine over SSH (`electron/remote-lifecycle.ts:1-25`: finds the install, starts the engine's web server there, adopts its token). Decision 0005 places an Agent's own computer in the cloud after the release, on a rented machine, with no sign-in copied to it. Nothing of Joyfillia's is built for it.

## 10. The two letters

The record says what they are. **Two letters, one to Anthropic and one to OpenAI**, about a public product that starts a person's own vendor program (Claude Code, Codex) on that person's plan: whether that meets each vendor's conditions, and whether a staff of Agents on one plan is ordinary use (`docs/product/requirements.md:15`, `:33`; [decision 0004](../decisions/0004-a-persons-plan-works-through-the-vendors-own-program.md); ledger, 19 November: "can we build everything and send the letters later?"). They go out before the first public release. Building does not wait for them, and neither does the release wait for an answer: until one comes, each vendor program has a switch for the whole Company (built in stage 2). A switch "for everyone", across every install, needs the online service. The letters themselves are not written.

## 11. The proofs, and 100 Agents

- Proofs 1 to 5 passed once on the Owner's computer; proof 6 was measured in part; proofs 7 and 8 have not been run ([roadmap](../plan/roadmap.md#the-eight-proofs-before-the-first-release)). Proof 7 is stage 3's proof workflow.
- **100 Agents: never run.** No limit on Agents is coded (section 1). Each Agent is an engine profile with its own folder; the add-on copies itself into each (`install.py`, [foundations](foundations.md)).
- **An install from nothing:** the first-run path was tried on a new data folder on this computer (what is built, 20 November). A packaged install has never been made: a stranger's computer has no `install.py` run, so the bundled build would start without the add-on. Nothing copies the add-on into a new data folder from inside a packaged app.

## What this means for the design

1. **Everything online is new**, and so is one place in the app that talks to it. Nothing has to be taken out first.
2. **The doors a Free limit needs exist in the add-on**, except hiring and new Sessions, which the plugin starts through the engine. A limit there is a check before the step, not a wall.
3. **The installer and its updates are the engine's, and mostly ready.** A Joyfillia release needs its own publisher, its own feed address, its own link scheme, and the add-on inside the package. The feed can already be read from this computer's own address, so updates can be proved here.
4. **A forged update is stopped by Windows only if the package is signed.** A signing certificate is the Owner's.
5. **The engine's report command uploads.** Joyfillia's report is made and copied on the computer, with the engine's way of removing secrets as one layer.
6. **Light mode is one setting from a start**: the limit of Tasks exists; the rest is new.
7. **Links, the store, sync, credits, accounts and payment have nothing under them.** They are built against a contract and a stand-in on this computer, and wait for the Owner only where a real account, key or certificate is needed.
8. **The phone and voice have engine parts; a Mac and the cloud need other computers.** Stage 8 can prove the phone and voice here; not a Mac, not the cloud.
