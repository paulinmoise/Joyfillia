# 041: the engine's name never shows in a Session

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 1. One rule, in the plugin
- **Way of working:** turn-based, test-first
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, local, its own worktree
- **Base:** `origin/main` at the commit that holds this brief
- **Approach first:** yes, short: where the one place is. Write it under "Approach", commit it, and stop for the orchestrator's yes

## Goal

In a Session a small line read "Self-improvement review · Skill 'hermes-agent' written (references/windows-quirks.md)". It names the engine, which the app must never name (`CLAUDE.md`, rule 3; `docs/process/known-issues.md`, "The engine's own name shows in a Session"). The plugin shows such an event in Joyfillia's words, without the engine's name.

The two questions. Today's problem: one event line names the engine. The next change: the same name can arrive in other events, skill names, tool names, paths and error texts that the Session shows as they come. So the rule belongs in one place that every line of a Session passes on its way to the screen, with a test that lists the forms the name takes, and not in a patch on this one event. Find that place; if the plugin already puts engine text into Joyfillia's words somewhere (search for where tool names and event titles are worded), extend it. If no single place exists, say what the smallest one would be.

## Read first

- `apps/desktop/src/plugins/joybot/chat/` (all of it), `conversations.ts`, `engine.ts`, `hermes.tsx`, `i18n/en/`
- Where the engine's app draws a Session's small event lines, read only, to find what the plugin receives
- `docs/engineering/foundations.md`: how the plugin sits on the engine's app

## In scope

`apps/desktop/src/plugins/joybot/` and its tests. An edit to the engine's app outside the plugin only with a `JOYBOT:` comment, only if the approach said so, and only if the plugin cannot do it. "Approach" and "Report" in this file.

## Not in scope

The engine's folders. The add-on. The data folder. Existing tests: add, do not change. Renaming files or identifiers in code: only what a person reads on screen matters.

## Constraints

- The words shown follow the glossary (`docs/GLOSSARY.md`) and the built screens. The self-improvement line becomes a plain sentence of Joyfillia's, such as "<Agent> noted something it learned"; propose the words in the approach.
- A user's own text and an Agent's own reply are never rewritten: only lines the app itself words (events, tool names, skill names, system notes).
- Do not start the app. The orchestrator looks at the real app.
- **Set up first** (after the approach is approved), in PowerShell, from your worktree's root:
  1. `. $env:TEMP\joyfillia-worker-env.ps1`. Never print this file's contents.
  2. `$env:PATH = "C:\Program Files\Git\bin;" + $env:PATH`
  3. `. .\activate.ps1`
  4. `pnpm install --frozen-lockfile`, then say so in your report: it rewrites the shared commit hook (known issue).

## Skills to load

`tdd`

## Done when

1. A test gives the one place the event of the Goal, and others that carry the engine's name in a skill name, a path and a title, in upper and lower case; none comes out with the name. A user's message and an Agent's reply that hold the word come out unchanged.
2. From `apps/desktop`: `pnpm run typecheck`, `pnpm run lint` with no new error, `pnpm exec vitest run --project ui src/plugins/joybot` pass.
3. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing.

## Stop and report if

- the same error or failed check comes a second time
- the line is drawn by the engine's app where the plugin cannot reach it without more than a marked line or two
- something outside the scope must be touched

## Approach

(The worker writes this.)

## Report

(The worker writes this. 30 lines at most.)

## Verification

(The orchestrator writes this.)
