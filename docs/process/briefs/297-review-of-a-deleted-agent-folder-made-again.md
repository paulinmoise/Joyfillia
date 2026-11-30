# 297: review of a deleted Agent folder made again, and two more frames judged (275 step 3 slice 4 and step 4 part A)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You did not build this work and you change no code.

- **Tier:** 3: a review of when Joyfillia's main process asks for a folder to be made, and of what it lets run in a conversation's folder
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/room/275-the-main-socket-measure-and-approach-kfw2` at `dfa8e91260` or later. Read the commits `c40fcb65fd` (a create with no folder is refused; on `main`, not reviewed yet), `d35eb3258e` (part A) and `dfa8e91260` (three sentences)
- **Approach first:** no

## Goal

Three changes, all in the path that decides where a conversation may work. (1) Main refuses a new conversation that names no folder. (2) When a person's turn meets an Agent's own folder that was deleted, main asks the add-on to make it again (`make_folder=<id>` on `/summary`) and judges it afresh; before, the chat stayed refused until a restart. (3) `file.attach` and `clarify.lock` are judged like a turn; `clarify.lock` names no conversation, so main keeps the conversation of each open question. Say whether any of the three lets something run, be made or be read where it should not, or stops something a person needs.

Does it solve today's problem; does it make the next change easier or harder: say in one line each whether "may this conversation run here" still has one owner.

## Read first

- `docs/process/briefs/275-the-main-socket.md` on the branch: the Report's "Step 3, slice 4" and "Step 4, part A"
- `docs/process/briefs/295-review-of-an-agents-own-folder.md`: its Report, so that nothing closed there is found again
- The diff `7068e9b83e..dfa8e91260` and `b9d840aec9..c40fcb65fd`: `apps/desktop/electron/socket-door.ts`, `socket-relay.ts`, `work-folders.ts`, `main.ts` (`readWorkspaces`); `joybot-engine/addon/joybot/agent_folders.py` (`place`), `dashboard/plugin_api.py`; their tests

## In scope

Reading and running the tests. Write only "Report" in this file, on your own branch.

## Not in scope

Any change to code, tests or other documents. Known and recorded, not findings: a folder is not bound to its own Agent; the Low label does not keep Agents apart; `cli.exec` is not judged (it names an Agent, not a conversation); `complete.path` and an `approval.respond` `once` are not judged yet (decided, built next); old conversations in the home folder still run (part B).

## Constraints

Look for, by name:

1. **`remade`.** Who can cause a folder to be made: only a frame from the window in a conversation whose recorded folder is an Agent's place? Can a driven window make a folder for an Agent it chooses, for an id that is no Agent, at a path it chooses, or many times a second (a rate limit; the disk)? Can `place` be made to point outside `Agents` (the id, the home folder being a link, a place listed by a hostile or stale `/summary` answer; main trusts which fields of that answer)? Is the folder judged after it is made, by real path, with the same rules as a new chat's? A link or junction planted at the place between the make and the judge.
2. **Never a Workspace.** Show that a deleted and re-made Workspace folder, a subfolder, a copy, or a folder that only looks like an Agent's place (case, short names, a trailing dot or space on Windows) stays refused and that nothing is asked of the add-on for it.
3. **`agentAt` and the empty id.** An Agent listed with a folder and no place; two Agents whose places are the same on a case-blind disk; `default`.
4. **`clarify.lock`.** The conversation kept per open question: where it comes from (the engine's frame, never the window's), when it is dropped, its cap, and what happens for a question whose frame names no conversation or one main does not keep. Can the window answer one conversation's question so that it is judged against another's folder? Does it still never wait behind held frames, and can that lane be used to get ahead of a judgement?
5. **`file.attach`.** Judged against the recorded folder before the engine stages the file; the path check that was there still holds.
6. **A create with no folder.** Every shape: no `cwd`, empty, whitespace, not text, no params, `params: null`, `cwd_explicit` without `cwd`; a group room; a branch of a conversation. Is anything a person does today now refused that should not be?
7. **The words.** The three sentences changed: do any tests or screens still expect the old ones; does a refusal now say something untrue for its case?
8. **The tests.** Run them. Loosen ten rules; does a test fail each time? A dependency, a secret, debug code, a weakened or skipped test?

## Threat note (tier 3 only)

Wrong one way, a person's chat with an Agent is refused with no way on. Wrong the other way, a window that is driven by a hostile page gets main to make or accept a folder that is not an Agent's own, or lets a file or an answer act in a folder that was swapped.

## Skills to load

`agent-skills:security-and-hardening`.

## Done when

"Report" below holds, in 50 lines at most: a verdict (pass, pass with should-fix, or block); each finding with file and line, how it is shown (a command you ran with its last lines, or "read, not run"), how sure, and the smallest fix; your answer to points 1, 2 and 4 even when nothing is found; what you could not check (Windows and the real app are the orchestrator's). Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed
- the branch is not what this brief describes

## Report

**Review of `dfa8e91260` (Sonnet 5.5, high, cloud Linux, 30 November 2026). Verdict: pass with should-fix.** Nothing lets a folder be made, accepted or read that should not. Two should-fix, both small. Reviewed `7068e9b83e..dfa8e91260` and `b9d840aec9..c40fcb65fd`.

**Ran:** `vitest` on door, relay and work-folders tests: 120 of 120. `eslint` on the six files: clean. `tsc -p tsconfig.electron.json`: 0 errors. `pytest test_agent_folders.py`: 24 passed. No dependency, secret, debug code, skipped test or loosened rule in the diff. The only removed assertions are the old sentences, replaced by the Owner's. Old sentences are found in no code or test, only in the record.

**Mutations: 15 tried, 12 caught, 3 survived** (F3). Caught: remade for any refusal; the Agent check and typed check removed; any id asked (two ways); subfolder accepted; remade without the judge; record not replaced; `file.attach` and `clarify.lock` unjudged; asking conversation ignored; clarify lane shared; empty `cwd` only.

**F1. Should fix, certain (run).** `socket-relay.ts:343`, `work-folders.ts:294`. Nothing limits or shares `remade`. Each turn in a conversation whose Agent folder fails makes one `/summary?make_folder` read. Probe: 20 turns in a folder that cannot be made gave 20 reads. When the make or the Low label keeps failing, the add-on retries it every turn. A driven window can send this at the speed of `MOST_HELD` frames per 3 s: the "rate limit" class of the bar. Fix: in `remade`, keep one in-flight promise per id and a cooldown of about 5 s after a failed make; return the same refusal inside it.

**F2. Should fix, certain (run).** `socket-relay.ts:342-347`. `remade` fires for any `agent-folder` refusal, not only for a deleted folder. Probe: Frank's folder moved aside and a different real folder made at the same path (new inode) is accepted on the next turn, `make_folder` is asked, and the record takes the new identity. So the "same folder as judged" rule is gone for an Agent's chat, and the Report's "only for a deleted folder" is not true. Harm is small: a link or junction is still refused (real path must be the listed path). Fix: in `remade`, go on only when `folder` is absent (stat gives ENOENT); a folder that is there but is not the one judged stays refused. Add that test.

**F3. Note, certain (run).** Three survivors: (a) `if (!agent)` as `agent === null`: an Agent listed with a folder and no place gets `make_folder=` (empty id) and a pointless fresh read; the add-on makes nothing for `''`. (b) `recorded.get(session) === entry` in `stillThere`: with it gone, a move made while `remade` is in flight can be overwritten by the stale record. (c) a posix case-fold in `agentAt`. Add one test each. (c) cannot be tested for Windows here: `agentAt` uses the host's `path`, not `path.win32`.

**F4. Note, read not run.** `socket-door.ts:605`, `socket-relay.ts:577`. A `clarify.lock` whose request carries no `session_id`, or whose conversation main does not keep, passes unjudged, as every frame of an unrecorded conversation does (part B). The engine always sets `session_id` (`session_server_requests.py:174`), so today this is only the part B gap. Part B should make an unknown conversation fail closed for answers too.

**F5. Note, words (the Owner's).** `HOLDS_AGENTS` says "holds the Agents' own folders" also for a folder inside `Agents`. `AGENT_FOLDER_MISSING` says "could not make… room" also when a junction sits at the place or main's refusal fails. Neither blocks. Nothing in the tests or screens expects an old sentence.

**Point 1, `remade`.** Only a frame from the window, in a conversation whose recorded folder (the engine's `info.cwd`, never the window's) matches a listed `place`. The id comes from the add-on's own row and must match `AGENT_ID`. The path is never the window's: a create or a move to a deleted place is refused, nothing asked (judge does not call `remade`). A driven window can already ask the add-on for any Agent's folder itself (`brain/api.ts:374`), so main gives it no new right. The add-on's `place` is the real home plus `Joyfillia/Agents/<name>` with a checked name: it cannot point outside `Agents`; a link at `Agents` is refused by `_way_in_is_plain` and by main (listed path must be its real path). Main trusts `id` (regex) and `place` (string, local add-on). A hostile place only gets a `make_folder` for a real Agent id, then a judge that must list it. After the make the folder is judged as a new chat's (listed, real path its own, refusal, same identity start to end); a link planted before the judge is refused (tested); after it, the TOCTOU any judge has. Rate: F1.

**Point 2, never a Workspace.** A deleted and re-made Workspace, a copy, a subfolder of an Agent's place: `agentAt` finds no Agent, `remade` returns no, `asked` is empty (tested, and mutations 3, 5 caught). Case, 8.3 names and trailing dot or space on Windows: not run (F3c); by reading, `path.resolve` keeps a trailing dot, so such a name is not the place and is refused; main hands the engine the real path anyway.

**Point 3.** An Agent with a folder and no place gives `''`: nothing asked (F3a). Ids are lower case only, so two Agents cannot share a place on a case-blind disk. `default` is an id and has a place.

**Point 4, `clarify.lock`.** The conversation comes from the engine's request frame or replay (`engineRequestsIn`), kept per request on that relay; the window's params cannot carry `session_id` (the list refuses it, run). It is dropped on `request.cancel` or close; capped at 256, past it not answerable. The window cannot judge an answer against another conversation's folder. It gets its own lane, so it never waits behind a held frame; it cannot get ahead of a judgement, because it is judged itself and answers a question the turn already runs. No frame or no kept conversation: F4.

**Point 5, `file.attach`.** Judged with the path check in one `Promise.all`; both must pass (mutations 11, 12 caught).

**Point 6, a create with no folder.** Run through the door: no `cwd`, `''`, `cwd_explicit` alone with `cwd:''` give the folder sentence; whitespace gives the Workspace sentence via the judge; not text, `null`, no params, `params:null` give the plain refusal. All refused, none reach the engine. A person loses only the quick entry and `Ctrl+N` with no Workspace, decided by the Owner (16). Group rooms and branches by reading.

**The two questions.** Does it solve today's problem: yes, the deleted folder goes on and no create has no folder. Next change: one owner mostly (`work-folders.ts`), but `stillThere` now also owns "when a failed record is replaced", so F1 and F2 fix belong in `remade`.

**Not checked:** Windows (junctions, Low label, 8.3, trailing dot), the real app, a real `clarify` request; `test_api.py` and `test_tool_lines.py` (this machine has Python 3.11, they need 3.12: `os.path.isjunction`).

## Verification

- **30 November 2026, the orchestrator:** the Report read (taken as text; the branch not merged). Verdict pass with should-fix. Its two should-fix points and three missing tests sent to brief 275's builder the same night. Its two notes on the sentences kept as they are. Not run again by me: its mutations.
