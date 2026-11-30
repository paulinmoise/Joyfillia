# 291: re-review of the main socket's refusal (275 slice 2, after review 289)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a review of what the app's window may ask the engine to do
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/275-the-main-socket-measure-and-approach-kfw2` at `6b572bb403` or later. Read the commits after `231ce08834` (the head review 289 blocked), less the merges of `main`
- **Approach first:** no

## Goal

Review 289 blocked slice 2: the list of what the window may send held 101 names where Joyfillia's screens were seen to send 45, and four of them copied any file, wrote an Agent's environment, let another computer run turns here, or handed the window a ticket. The builder cut the list to what was seen (46 names), gave rules to five lines that had none, put `file.attach` behind the file doors' own refusal, and built the "refused on purpose" table from the engine's own method table. Say whether 289's findings are closed, and whether a driven window can still get more from the engine than a person can through Joyfillia's screens.

## Read first

- `docs/process/briefs/289-review-of-the-main-socket-refusal.md`: its Report
- `docs/process/briefs/275-the-main-socket.md` on the branch: "After review 289" (both parts) and "Slice 3, the approach" in the Report
- `docs/decisions/ledger.md`: the three rulings of 30 November on brief 275
- The diff: `apps/desktop/electron/socket-door.ts`, `socket-relay.ts`, `socket-relay-ipc.ts`, `fs-ipc.ts` (`refuseEngineRead`), the fixture `socket-door.window-sends.json`, the tests, and what the window no longer sends (`src/plugins/hermes-bots/`, `src/plugins/joybot/slashOffer.ts`, `src/lib/desktop-slash-commands.ts`, `src/components/assistant-ui/tool/approval.tsx`)
- The engine, read only: the handler of every method on the list

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch.

## Not in scope

Any change to code, tests or other documents. Slice 3 is not built: judge its approach only where point 6 asks.

## Constraints

Look for, by name:

1. **289's findings, one by one:** closed, partly or open, with the line that closes each.
2. **The 46 names, line by line, again.** For each: every param the engine's handler reads, and whether the rule lets through only what the window's own callers send. The builder found five lines with no rule after saying all had one (`session.create`, `session.resume`, `prompt.submit`, `profiles.create`, `config.get`): look hardest there and for a sixth. Named by the builder as takeable before the fix: a model address and key, `yolo`, `client_env`, hooks, another `source`, `unattended`, `model_override`, `clone_from`, `share_auth`, `mirror_credentials`. Is each refused now, at every depth the engine reads it, under every spelling?
3. **`file.attach`.** The path passes only through `refuseEngineRead`. The engine falls back to the part of the path before a space: is every such part judged as the engine would read it? `~`, `$HOME`, `%VAR%`, `file://`, quotes, a relative path, a UNC path, a device path, a short name, a junction, a hard link, a path the engine normalises differently from main. The builder says a swap between check and read stays open: how wide is it, and who can do it?
4. **A message's own text.** `prompt.submit` and `session.steer` carry text the engine expands: `@file:`, `@folder:`, `@git:`, `@diff`, `@url:` and whatever else `agent/context_references.py` knows. The builder showed `@file:` reaching the data folder's settings, memories and other conversations when the Session's folder is the home folder. Read the grammar whole: which forms read a file, a folder, run git or open an address, relative to what, held by what. What is the smallest rule in main that refuses a reference into a protected folder without refusing ordinary messages, and can main parse it as the engine does (quotes, spaces, line ranges, escapes)? Any other text the engine expands in these frames (slash commands inside text, attachments by name, templates)?
5. **The answer rule and the question rule** (`clarify.lock` held to a question the engine asked on this relay and has not closed; `ANSWERS_BY_KIND`, the sudo answer of a hidden pane). Can the window open, reuse or forge one?
6. **Slice 3's approach** (a list of folders the add-on writes into the data folder; main compares whole identities; fails closed): one paragraph. What is wrong or missing in it before any code: the moment between a Workspace made and the file written, who may write the file, an old file after a crash, a Bot Chat with no folder.
7. **The tests.** The engine-table test: does a name added to the engine's contracts fail it (try it)? The fixture test: does a new send on neither list fail it (try it)? Does each param rule's test fail when the rule is loosened (try eight, the five late lines among them)? Brief 282's test that the builder changed in the merge (`approval-door.test.ts`: an unlisted `event` frame became a listed `prompt.submit`): does it still prove that the observer never sees what the window sends? The engine app's own tests changed for the cut: was an assertion about safety lost? A dependency, a secret, debug code?
8. **What a person loses:** the lost turn's Discard, a queued message's edit and send-now, redirect, the connection-request answer, a failed slash command's second try, pictures from a remote engine. Is any of them the only way out of a state a person can reach in Joyfillia's own screens?

## Threat note (tier 3 only)

Wrong one way, a screen a person uses stops working with a sentence they cannot act on. Wrong the other way, one line of the list still takes a command, a path, a key or a level of the caller's choosing, and a driven window has the Owner's level again.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 50 lines at most: a verdict (pass, pass with should-fix, or block); 289's findings each closed, partly or open; each new finding with file and line, how it is shown (a command you ran with its last lines, or "read, not run"), how sure, and the smallest fix; your answer to points 4 and 6; what you could not check (Windows and the real app are the orchestrator's). Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

**Review 291, 30 November 2026, Sonnet 5.5, `origin/room/275-…-kfw2` at `6b572bb403`, commits after `231ce08834`. Verdict: pass with should-fix.** 289's two blockers are closed and I could not get a key, an address, a command, another `source` or an unattended turn through any of the 46 lines. What is left is narrower: one line still takes the hidden pane's params, `file.attach` can be raced, the tests miss single-key loosenings, and slice 3's list can be written by the window.

**289's findings.** 1 closed (46 names, `groups.*`, `display.*`, `set_api_key`, `cron.manage`, `skills.manage`, `mcp.*`, `bot_relay.*` off; `socket-door.ts:20-89`). 2 closed for `set_api_key`, `groups.peer.*`, `display.observe` (off); `file.attach` partly (finding 2 below). 3 partly: `cwd` of `session.create`/`workspace` still any folder, deferred to slice 3 (probe: PASS). 4 open by the orchestrator's ruling (remote engines). 5 closed (`socket-relay.ts:63,186`, per window, 32; test at `socket-relay.test.ts:833`). 6 closed (`MOST_LOGGED`, `:65`). 7 partly (finding 3). 8 closed (`command.dispatch` off). 9 partly (finding 4).

**New findings, most serious first.**
1. **Should fix, certain (probe run; engine read).** `profiles.configure` (`socket-door.ts:160-176`) still passes `model`, `provider`, `confirm_expensive_model`, `disabled_skills`, `enabled_toolsets`, `enabled_mcp_servers`: `{name:'a',enabled_mcp_servers:['x']}` prints PASS. Joyfillia's screens send only `{name,soul}` and `{name,ui_meta}` (`plugins/joybot/hermes.tsx:160,188,673`); the rest is the hidden bots pane's editor (`hermes-bots/profile-config.tsx`). The engine writes them to the Agent's config (`methods_profiles.py:386-405`). Fails 289's aim (what the screens send). Fix: keep `name, profile, soul, ui_meta, ui_meta_expected_revisions`; drop the row from `the lines that run code…` test.
2. **Should fix, likely (read, not run; Windows).** `file.attach` is checked, then read (`fs-ipc.ts:548`, then the engine's `_resolve_attachment_path`). A Low command in a Workspace folder (the window can approve one `once`) can flip a directory between a plain folder and a junction to the data folder while the window repeats the call: retries are free. `refuseEngineRead` cannot close this. Fix: main opens the file once, checks that open handle, copies it, and hands the engine the copy; until then refuse `file.attach`.
3. **Should fix, certain (run).** Loosening one key survives every test: `prompt.submit` `unattended: isBool` (77 passed), `finite: isBool` (77 passed); `profiles.create` `model: isText` (77 passed); `cli.exec` without `argv[3]==='refresh-prompts'` (77 passed); `session.resume` `close_on_disconnect` (77 passed). Cause: `wider` frames hold two bad keys together (`finite`+`unattended`, `model`+`provider`) and `cli.exec` has no 5-item frame with another word. Fix: one `wider` frame per key. Caught: 16 others (session.create/resume `source`, create `api_key`, `display_kind`, attachments item, `clone_from`, `config.get` key, `approval.respond always`, `data_url`, `ENGINE_READ_PATHS`, `clarify.lock`, answer kinds, mutate `model`/`workspace`, `plugins.manage`, `/goal`).
4. **Should fix, certain (run).** A new send of a real engine name from `src/app` (I added `session.branch_stored`) on neither list: `socket-door.test.ts` 41 passed. The refused table is made from the scan, never compared with a committed copy, so only `plugins/joybot` fails (same send there: 1 failed). A screen that starts to send an unlisted name is found by a user ("Session controls unavailable"). Fix: commit the refused names and fail on a difference. The engine-table test works: a name added to `contracts/sessions.py` fails `new, undecided: zz.new_method`.
5. **Note, certain (read).** `session.events.since` replay can re-list a request already answered on this relay; the engine settles once, so no gain. `ANSWERS_BY_KIND['display.install.sudo']` has no pane left (drop it). `profiles.configure` `ui_meta` takes any depth and size. `approval.respond once` and the approval/sudo answers stay on the list until brief 282's later slice: until then a driven window approves its own Agent's card.

**Point 2, the 46 lines.** 23 have no param rule; for all 23 I read the engine's declared params (`tui_gateway/contracts`) and handler: reads only, no path, command or key. Most are on the owner road, which refuses extra params itself (`session_controls.py:860`, `session_config.py:66`, `session_ancillary.py:137`). A sixth rule-less line with reach: `complete.path`/`config.get project` `cwd` (any folder's names; slice 3). All named takeables are refused: address, key, `yolo`, `client_env`, hooks, `source` (any case, `\u` spelling, doubled key either order, rewritten once), `unattended`, `model_override`, `clone_*`, `share_auth`, `mirror_credentials`. `toolsets` can only narrow (`session_policy.py:657-690`).

**Point 3, `file.attach`.** Main judges the whole path and every part before a space, as `_detect_file_drop` reads them (`fs-ipc.ts:235-250`); it refuses `~`, `$`, `%` (Windows), `file:`, quotes, `\ `, control signs, relative and `\\?\`/`\\.\` paths. I found no spelling it reads differently. Not checked: UNC to this computer, short names, ADS and trailing dots on Windows (main also touches a UNC host before judging). The swap: finding 2.

**Point 4, a message's text.** `@file:`/`@folder:` resolve against the Session's folder (`allowed_root` = it), `~` expanded; `@git:N`, `@diff`, `@staged` run hardened `git` in that folder; `@url:` calls the engine's web extractor (not checked for local addresses); plugin `@word:` providers. Always allowed whatever the folder: `cache/documents|images|web|spillover`, `attachments`, `composer-pastes` (`_agent_staged_path`), so slice 3 does not close other conversations' attachments and oversized tool output. I ran the engine's own parser (`/tmp/refprobe.py`, imports stubbed): the engine first runs `sanitize_user_prompt_text`, so `@file:.herm^[[200~es/config.yaml` reads `.hermes/config.yaml`; Python `\S` stops at U+001C (`@file:a\x1cb/c` → `a`) and JS does not, the reverse for U+FEFF; `@file:"a"b` → `a`; `é@file:x` is not a reference in Python (Unicode `\w`). So a regex port in main is unsafe. Smallest rule: apply the sanitiser, then take every `@file:`/`@folder:` occurrence (ignore the look-behind) and each reading of its value (quoted, to first Python space, to first JS space, with/without trailing `,.;!?)]}` and `:N-M`), resolve each against the Session's folder (main learns it from `info.cwd` in create/resume results; unknown → refuse relative ones), and refuse the frame if any resolves into a protected place or cannot be resolved (`refuseEngineRead`'s whole-identity check). Ordinary `@file:src/app.ts` passes. Other expansion in these frames: none found (`prompt.submit` text is not dispatched as a slash command; read).

**Point 5.** The window cannot open an engine request: the open set comes only from engine frames (`srq-` id and plain method, `event` excluded, replay, `request.cancel`). An answer is spent as it passes; a wrong kind, a made-up or other-relay id is refused (mutations caught). `clarify.lock` can repeat per question, as the engine allows. Forge: none found.

**Point 6, slice 3.** The list is not a trust root. (a) `POST /api/plugins/joybot/workspaces` and `PATCH` pass the api door whole (`api-door.ts:307`) and take any absolute folder; `_existing_folder` (`plugin_api.py:132`) refuses the data folder and below, not a folder that holds it, so the window makes `C:\Users\x` a Workspace and it is listed (and `_let_low_work_in` labels it for Low). Main must run `refusePlace` on every listed folder, and Workspaces should come from main's own folder dialog. (b) The engine's own file tools may write `<data>/joybot/folders.json`: only `state.db, sessions, vault…` are protected (`file_safety.py`), `config.yaml` is writable by design. Keep the list in main (the add-on only proposes). (c) Make→write gap: write the file before the API answers; re-read on a miss; a person must not see a refusal. (d) An old file: `engine_start` is not enough; store identity (device/inode) with the path and refuse a listed folder that was swapped for a junction. (e) Bot Chats: the folder must be outside the data folder (262 refuses inside), and existing Sessions keep their stored home-folder `cwd` on `session.resume` (no `cwd` param to judge), so migrate or archive them. (f) Main must require an absolute raw `cwd`; the engine runs `expanduser` and `abspath`.

**Point 7.** `approval-door.test.ts`/`socket-relay.test.ts` after the merge: the `prompt.submit` frame still proves the observer never sees the window's frames (I fed the observer from `toEngine`: 1 failed). The look-alike is now only text inside a listed frame; the door makes the old frame unreachable. Deleted app tests (group sync, shared-metrics consent, `reload.env` order) went with the features; no safety assertion lost. No dependency, secret or debug code in the diff.

**Point 8.** Only one is possibly the only way out: a lost turn's Discard (`prompt.resolve_unknown`): the FIFO behind an `unknown` turn stays paused until it is resolved (`session_authority.py:870`); a new Session is the other way out, and the engine may resolve on last-viewer close (read, unsure). Restore it with the exact set `{session_id, admission_id, execution_generation}`. The others have another way: queued edit/send-now (Delete stays), redirect (queues), connection card (bots pane only), failed slash (same refusal either way).

**Ran:** `vitest --project electron` socket-door, socket-relay, socket-relay-ipc, fs-ipc-engine-read: 4 files, 91 passed; 22 mutations of `socket-door.ts`/`socket-relay.ts`, all reverted (scratch worktree clean): 17 caught, 5 survived (finding 3); 3 scratch files under `src/` and the engine contracts, removed. **Could not check:** Windows, the real app, any engine code run (read, plus the reference parser), typecheck and lint, `@url:` reach, the `agent-skills:security-and-hardening` skill (not in the list here).

## Verification

30 November 2026, the orchestrator: the Report read whole. Of it I checked one claim by reading (`_existing_folder` in the add-on's `dashboard/plugin_api.py` refuses the data folder and below, not a folder that holds it: true) and none by running.

- **To 275's builder as one small go before slice 2 merges:** `profiles.configure` cut to what Joyfillia's screens send; one wider frame per key in the tests; the refused names committed and compared; the lost turn's Discard back with its exact params (I met that state on the real app today); the hidden pane's sudo answer off.
- **Recorded as debt, not in the way of the merge:** the swap between main's check of `file.attach` and the engine's read. Slice 2 is narrower than `main`, which judges no path.
- **My ruling on slice 3 taken back** (ledger): the list of folders is not the add-on's to write. The review shows the engine's file tools can write that file and the window can make the home folder a Workspace. Main decides; approach first.
- **New in known issues:** a message's `@file:` reaches the data folder on `main` today; a folder that holds Joyfillia's own files can be made a Workspace.

