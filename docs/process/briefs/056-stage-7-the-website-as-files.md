# 056: the website, as files (stage 7, phase 15)

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 2. Words and plain files the public will read; nothing is published
- **Way of working:** turn-based, in thin slices, test-first
- **Runs on:** Opus 5.5 (`claude-opus-5-5`), medium effort, in the cloud
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** the plan's phase is the approved approach (ledger, 23 November 2026). Write under "Approach" only where you must depart from it or it is silent, commit that, and go on; stop and wait only if you depart from the plan's owner module, files or check

## Goal

Build **Phase 15, "The website, as files", the parts that need no drawing (the documents, privacy, terms)** of `docs/plan/stage-7-plan.md`, exactly as that section says: what is built, the module that owns the rule, the files, the check. It follows `docs/plan/stage-7-design.md` (recorded 23 November 2026; the Owner's ruling of that day counts as his yes to build it). Until the Owner's yes to new top folders (ledger, 23 November 2026), what the plan puts in `joyfillia-online/` or `joyfillia-release/` is built under `joybot-engine/online/` and `joybot-engine/release/`. The home page and the prices page wait for their drawing and are not yours. Privacy and Terms are drafts for the Owner to read; say so at the top of each, and state only what the app really does today (read `docs/product/requirements.md` and stage 7's design for what the service will and will never hold). Nothing is published, no account is opened, no domain is named as if it existed.

The two questions. Today's problem: this part of stage 7 does not exist. The next change: the plan gives each rule one owner module and fixes the names several phases share; keep to them, so the phases that follow yours (named in the plan's last section) build on your interface without reading your insides. Say in your report what that interface is.

## Read first

- `docs/plan/stage-7-plan.md`: its opening sections (how every phase is worked, where the rules live, the files several phases touch, the names and layouts fixed now) and your phase
- `docs/plan/stage-7-design.md`: what the stage builds, its threat model if it has one, and the choices made for the Owner
- `docs/engineering/stage-7-ground.md`: where things are today, with line numbers
- The files your phase names

## In scope

The files your phase names in the plan, their tests, and "Approach" and "Report" in this file.

## Not in scope

- The engine's folders, always. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment and only where the plan says so.
- Existing tests: add, do not change. Ask first if one must change.
- The locked drawings. Files of other phases.

## Constraints

- You run in the cloud, on Linux, in a fresh copy of the repository. There is no real app, no data folder and no Windows here. To run the add-on's tests, set up the engine's test environment the engine's own way (`scripts/run_tests.sh` and `AGENTS.md` at the root describe it for the engine; `AGENTS.md` is the engine's guide, used here only for how to install its Python environment) and run `python -m pytest joybot-engine/tests/<your files> -q -p no:cacheprovider`. A test that needs Windows is skipped with a reason, never deleted. If the environment cannot be set up in 20 minutes, stop and report what failed.
- Commit on your branch and push the branch. Never push to `main`.
- A test must never print or keep the process environment. The data folder is never read, copied or printed.
- Other workers build other phases at the same time. The plan's rule for shared files holds: append your own step to the store's `_SCHEMA` and never name its number in a test; put your routes in one block under a comment with your phase; take `VERSION` one above `origin/main`'s (the orchestrator renumbers at the merge).
- Nothing runs on sample data. No new dependency. Nothing from another product, and no other product named.

## Threat note

The plan's tier for this phase, the design's threat model and its choices say what must hold. Each line of your phase's "Check" that refuses, holds or keeps something out is a test. A review by a different thread follows where the plan says so.

## Skills to load

`tdd`

## Done when

- The check the phase's "Check" gives for these parts passes; show its output.
- No page calls the network (no `http:`, `//`, `@import` or script from elsewhere); a test or a grep shows it.
- No other product is named beyond what the existing documents name; never the app's earlier names.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the plan cannot be built as written, or the engine does not do what the ground says
- something outside the scope must be touched
- a secret or a permission is needed

## Approach

The plan's phase 15 as written, with these departures and fillings-in, none of them to the owner module, files or check:

- **Where.** `joybot-engine/online/site/` stands for `joyfillia-online/site/` until the Owner's yes to the new folders. Nothing in it is part of the add-on, so `addon/joybot/VERSION` is not raised.
- **Files built now:** `docs/` (an index and one page per subject), `privacy.html`, `terms.html`, `site.css`, `check_site.py`; the test is `joybot-engine/tests/test_site.py`. `index.html` and `prices.html` wait for D5; until then the header and foot link only to pages that exist, and the check fails on a link to a missing one.
- **"The tokens, copied at build from the kit":** `python check_site.py --build` copies the colour, type and radius values of `design/kit/src/styles/tokens.css` into a marked block at the top of `site.css`; the check fails if that block differs from the kit. No font files are copied: the pages fall back to the system's fonts (debt, named in the report).
- **"Every price and limit equals Free and Pro":** the check reads `docs/product/free-and-pro.md`; any table on a page marked `data-source="free-and-pro"` must equal its rows, and every dollar amount on any page must be one that file names. Prices themselves are the Prices page's (D5); the documents carry the limits table only.
- **"No other product is named":** a list in `check_site.py` of names that must not appear (the engine and its maker, the vendors not yet chosen in the design's vendor table, the engine app's framework). The pages say "the AI company you chose" and "the vendor's own program", not names.
- **"Served on this computer's own address":** the check starts the standard library's file server on 127.0.0.1 on a free port, fetches every page and every file a page links to, and expects each to answer.
- **No network:** the check refuses any `http:`/`https:`, `//`, `@import`, `url(` to elsewhere, `<script`, `<iframe` or `<form` in a page or `site.css`.
- **Privacy and Terms** open with "Draft for the Owner to read; not published." They say what the app does today (on the computer; no account; no online service of Joyfillia's yet; no usage statistics; what leaves only goes where the Owner set it up to go) and, apart, what the service will and will never hold, from the design's interface section.
- **Order of slices:** the check script against a failing test of each rule (planted bad pages in a temporary folder); then the pages; then the real site passing.

## Report

**Commit** `25de43e446` on `room/056-stage-7-the-website-as-files-builder-r8hu`. Files: `joybot-engine/online/site/` (`check_site.py`, `site.css`, `privacy.html`, `terms.html`, `docs/` with an index and six pages) and `joybot-engine/tests/test_site.py` (33 tests). `index.html` and `prices.html` are not built (D5).

**Today's problem:** solved for Documents, Privacy and Terms. Privacy and Terms open with "Draft for the Owner to read. Not published." They say what the app does today (on the computer, no account, no online service yet, no usage statistics, what leaves and where to). What the service will and will never hold is kept apart, taken from the design's interface section. No domain, host, vendor or contact is named.
**Next change, the interface:** a page belongs to the site when it is an `.html` file in this folder that links `site.css`. `check_site.check(root, serve=True) -> list[str]` (empty means it passes) and `python check_site.py [--build]` are the whole contract. A table marked `data-source="free-and-pro"` must equal the table in `docs/product/free-and-pro.md`. Any `$` amount must be one that file names. The kit's tokens are written between the two markers in `site.css` by `--build`. The draft rule is `DRAFTS`/`DRAFT_LINE`, removed at switch-on step "Privacy and Terms accepted". Home and Prices (D5) add their files and links to the header and foot. They need no change to the check. Moving to `joyfillia-online/site/` needs no edit either: repository files are found by searching upward.

**Checks (output seen in this session):**
- `python joybot-engine/online/site/check_site.py` → `The site passes: 9 pages, 72 links, all inside the site; served on 127.0.0.1, every file answered.` exit 0
- `pytest joybot-engine/tests/test_site.py -q -p no:cacheprovider` → `33 passed in 1.76s`
- Network grep `grep -rnE 'https?:|//|@import|<script|<iframe|<form'` over the pages and css → nothing (exit 1). The check also refuses each of these, and links to `mailto:`, links outside the folder and `url()` to elsewhere (tests).
- Names grep (engine, its maker, framework, vendors, AI companies) over the pages → nothing. The site names no AI company at all.
- `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` → printed nothing
- Full add-on suite on Linux: `17 failed, 2526 passed, 43 skipped`. The 17 are in `test_folder_history` (Windows `\\?\` prefixes), `test_history_copies`, `test_history_online`, `test_plan_board_path`, `test_team_api`, `test_team_hold` (git merge, junction and permission behaviour). None loads a file this job added. Not compared against `main` on this machine.
- Types, lint and screen tests: not run. No TypeScript or app file was touched, and pnpm is not installed here.
- Pictures: privacy and free-and-pro were rendered in headless Chromium and look right. They are not committed, and there is no drawing to compare them with.

**Departures:** written under Approach. The folder is `joybot-engine/online/site/`. `VERSION` was not raised because the add-on is untouched. The check also refuses a raw hex colour outside the token block.
**Debt** (orchestrator to record in known issues; owner: phase 15 Home/Prices brief):
1. No font files are shipped, so pages use system fonts until the kit's fonts are copied at build.
2. The header's "Joyfillia" is not a link until Home exists.
3. `OTHER_PRODUCTS` is a list of names that must not appear. It cannot hold the app's earlier names, because they are written nowhere. A reader still has to check for them.
**Surprising:** none. No instruction was found in any file read.

## Verification

(The orchestrator writes this.)