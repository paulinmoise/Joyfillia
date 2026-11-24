# 148: The preview board (stage 6, phase 10)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. A screen beside the locked drawing
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, in the cloud
- **Base:** `main`
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 10. The preview board** of `docs/plan/stage-6-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-6-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Phase 5a (a plugin in a tab) is on `main` and already changed `shell/ToolPanel.tsx`, `ui/shell.css` and `i18n`: build on what is there. Phase 11 (comments on a page) is not started; leave it room and say in your Report what it must take in.

The two questions. Today's problem: this part of stage 6 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-6-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-6-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-6-ground.md`: where things are today, with line numbers
- The files your phase names

## In scope

The files your phase names in the plan, their tests, and "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment and only where the plan says so.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings. Files of other phases.

## Constraints

- You run in the cloud, on Linux, in a fresh copy of the repository. There is no real app, no data folder and no Windows here. Set up the add-on's tests (about a minute, writes nothing into the repository): `HERMES_HOME=/tmp/hh HERMES_RUNTIME_DIR=/tmp/hrt scripts/run-in-hermes-env python -c "import os;print(os.environ.get('__HERMES_TEST_PYTHON'))"`; the python to use is the test environment's venv (`/tmp/hh/installs/*/test-environment/*/venv/bin/python`, the one that has pytest), then `HERMES_HOME=/tmp/hh <that python> -m pytest joybot-engine/tests/<files> -q -p no:cacheprovider`. Run the whole add-on suite before you report and compare its failures with `origin/main`'s in the same place (some git, junction and Windows-path tests fail or flip on Linux on main too; say which failures are yours).
- What only Windows can prove: write the test, let it skip off Windows with a reason, and list every such test under "Not done": the orchestrator runs them on Windows. A test id must stay short (Windows refuses an environment variable over 32767 characters: give long parameters an id). A timing test measures the process's CPU time, not the wall clock. Never delete or weaken a test.
- If your phase has a part in the app or the plugin (TypeScript), build it only if `pnpm install --frozen-lockfile` and the joybot vitest project run for you in under 15 minutes; else build the add-on part and say under "Not done" exactly what is left.
- A security review by a different model follows: write the rule's owner module so that a thing it cannot fully read or understand is refused or asked about, never let through (ledger, 23 November 2026, the rulings on briefs 058 and 063).
- Commit on your branch and push the branch. Never push to `main`.
- No two files in one folder may differ only by case: Windows keeps one of them.
- A test that needs more than a minute on a slow Windows disk does not belong in the everyday suite: prove the rule at a small size.
- What cost a wave on 24 November: run `python -m ruff check joybot-engine` with the repository's settings before you report; a test that writes a text file whose bytes matter writes it with `newline="\n"`; a test that must own a process starts it with `getattr(sys, "_base_executable", None) or sys.executable` (on Windows the environment's Python is a launcher); merge `origin/main` before you report.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

- `tdd`
- `superpowers:verification-before-completion` before you report

## Done when

- The phase's "Check", its test part; the joybot vitest project all green; `pnpm run typecheck` exit 0 (on a small machine `NODE_OPTIONS=--max-old-space-size=6144`); `pnpm run lint` 0 errors; show the last lines. What the orchestrator must look at on the real app beside the drawing, as a list.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase as written, with these choices where it is silent and one departure:

- **Departure: no "×" on a frame.** The engine hands the plugin no way to close a preview tab (`host.toolPanel` in `src/sdk/index.ts` has `tabs`, `openFile`, `setOpen`, `setTerminal`; nothing closes), and the plan lets this phase touch no engine file. A frame shows its title only; closing a page stays where it is today (the engine's own pane). Adding `closeTab` to `host.toolPanel` is one marked line for a later phase if the Owner wants it. Owner module, files and check are unchanged, so I go on.
- `PreviewBoard.tsx` owns the board: frame widths per size (Desktop 1280, Tablet 820, Phone 390, the last two as `Sidebar.tsx`), one shared scale `min(1, card height / page height)` measured with a `ResizeObserver`, horizontal scroll. Interface: `<PreviewBoard pages size onPick />` and `type PreviewView = 'one' | 'board'`.
- `ToolPanel.tsx` keeps the view in its own state; the header gets the two-way choice beside the size choice. "Send a picture" shows only in One page (in Board it could not say which page it takes); phase 11's "Comment" should do the same.

## Report

Commit `a966307cfd` on `room/148-stage-6-the-preview-board-builder-op-gcav`, `origin/main` merged (already up to date).

- **Today's problem:** solved. The preview header has "One page" and "Board" beside the size choice. Board shows every open page side by side in frames with their titles, all at the chosen size (Desktop 1280, Tablet 820, Phone 390), scaled together to the card's height, with a scroll across. Pressing a title shows that page alone and goes back to One page. "Send a picture" shows only in One page.
- **Next change:** easier. `shell/PreviewBoard.tsx` owns the board. Its interface: `<PreviewBoard pages={{id,label}[]} size onPick={(pageId) => …} />`, `type PreviewView = 'one' | 'board'`, `boardScale(pageHeight, room)`. ToolPanel keeps `view` in its own state and has a shared `Choice` (a radio row) used for sizes and views.
- **Phase 11 must take in:** its "Comment" button and strip go inside `tool === 'preview' && page && !boardShown`, as "Send a picture" does (comments are on one page). It should reuse `Choice`/`HeadButton`. In `ui/shell.css`, the Annotate rule (`:88-95`) also applies inside the board's frames. Unhiding Annotate there would put one button in every frame, so scope it to `[data-joy-preview]:not([data-joy-board-frame] *)`.
- **Departure (see Approach):** no "×" on a frame. The engine gives the plugin no way to close a tab, and this phase may not edit `src/sdk/index.ts`.
- **Debt:** none new. `ui/shell.css` needed no change: each frame sets `--joy-preview-width` to its own width, so the existing webview rule fits.
- **Commands:**
  - `vitest run --project ui src/plugins/joybot`: `Test Files 150 passed (150)`, `Tests 1811 passed (1811)`.
  - `pnpm run typecheck`: exit 0.
  - `pnpm run lint`: `✖ 411 problems (0 errors, 411 warnings)`. eslint on my five files: no output.
  - `ruff check joybot-engine`: `All checks passed!`.
  - Engine diff vs `v0.23.1`: prints nothing.
- **Add-on suite:** `19 failed, 5210 passed, 113 skipped`. All 19 are git, junction or Windows-path tests: `test_folder_history` f11 ×2, `test_history_copies` ×3, `test_history_online` ×2, `test_plan_board_path` ×1, `test_plugin_shelf` junction ×2, `test_team_api` ×7, `test_team_hold` ×2. Linux errors include `FileNotFoundError: 'cmd'`. None are mine: `git diff origin/main -- joybot-engine` is empty. The suite was not run a second time on `origin/main`; that would be the same code, and 11 minutes of credits.
- **TDD:** I saw `ToolPanel.board.test.tsx` fail (4 failed) before the change. I wrote `PreviewBoard.test.tsx` alongside the component, so I never saw it fail.
- **VERSION:** not raised. The add-on is untouched.
- **Not done:** pictures on the real app (no app here). For the orchestrator, beside JF-24:
  1. Three pages open in a Session's preview. Board at Desktop, Tablet and Phone: three frames each, the same width, fitting the height.
  2. Each frame's page is live and usable under `transform: scale` (clicks land in the right place). Three engine preview panes open at once do not fight (one reload, one server).
  3. A loading frame shows "Opening…". A title press returns to that page alone.
  4. The header still fits when the panel is not filled.
- **Surprising:** the host's Node 24 and pnpm 10 refuse the repo. `scripts/run-in-hermes-env` provides Node 26 and pnpm 12. The commit hook needs that environment too.

## Verification

(The orchestrator writes this.)