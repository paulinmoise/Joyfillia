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

**Found.** The plugin draws no event lines itself: the engine's app does (`components/assistant-ui/thread/system-message.tsx`, fed by `gateway-event/status.ts`, which writes `review:<engine's text>`). The plugin has no place that words events today (`chat/thread.ts` words only "what it is doing now", from tool names). But there is one funnel every line of every Session passes (main chat and tiles): `toRuntimeMessage` in `apps/desktop/src/lib/chat-runtime.ts:436`, called from `app/chat/runtime-repository.ts:70`. It already branches by role (user / system / assistant).

**The one place.** A new pure file `plugins/joybot/chat/words.ts`, exporting `inJoyfilliasWords(message)`, which the funnel calls once. It touches only what the app itself words:
- `system` messages: the whole text (events, notes, slash output).
- `assistant` `tool-call` parts: `toolName` and the `args`/`result` fields that are names shown as titles (skill name, tool name), not paths the app opens.
- `user` messages and an Agent's `text` parts: never touched.

**The rule.** (1) The self-improvement event becomes a plain sentence: label "Self-improvement review" becomes "Noted something it learned"; its detail keeps what was saved. (2) The engine's name in all its forms (`hermes-agent`, `hermes_agent`, `HermesAgent`, `Hermes Agent`, `Hermes`, any case; also `NousResearch` / `Nous Research`) becomes "Joyfillia", in one replacement. A file path is left as it is on disk, because the app opens it; a path that holds the name is the one case I ask about (question a).

**The edit outside the plugin.** One import and one call in `lib/chat-runtime.ts`, marked `JOYBOT:` (the same pattern as `approval.tsx`). `status.ts` and `system-message.tsx` stay as they are: the funnel makes them unnecessary to touch.

**Order.** (1) test: the Goal's event and others in `chat/words.test.ts`, red; (2) `words.ts`, green; (3) one test through `toRuntimeMessage` that a system message and a tool call come out clean and a user message and an Agent's reply holding the word do not change; (4) the marked call.

**Two questions for you.** (a) Replacement word "Joyfillia" for the engine's name, and a path that holds the name left as it is (the screen would still show it in a path): yes, or hide the path's name too? (b) The label: "Noted something it learned" (no Agent's name, since the funnel does not know whose Session it is; adding the name is a later step through `useSpeaker`): ok?

**The two questions of the brief.** Today: the one line stops naming the engine. Next change: any new event or tool title is worded in one file, with one test list to extend.

## Report

**Done as approved.** Local, Sonnet 5.5. Ran `pnpm install --frozen-lockfile`: it rewrites the shared commit hook (known issue).

**Built**
- `plugins/joybot/chat/words.ts`: `inJoyfilliasWords(message)`, the one place. System messages: the whole text. Assistant tool calls: only `args.name` of `skill_manage`, `skill_view`, `skills_list`. User messages and Agent text come back as the same object.
- Words in `i18n/en/shell.ts` under `shell.event` (`learned`: "Noted something it learned"; `engineName`: "Joyfillia").
- Forms covered, any case: `hermes-agent`, `hermes_agent`, `HermesAgent`, `Hermes Agent`, bare `Hermes`, `NousResearch`, `Nous Research`. "Self-improvement review" becomes the new sentence, with or without the `review:` marker or the 💾.
- Whole-word rule: a name touched before by a letter, digit, `_ - / \ . ~`, or after by a letter, digit, `_ - / \`, or a `.` that goes on into a word, is left. So paths, links, `hermes-ci`, `my-hermes`, `Hermesian`, `hermes.json`, `Hermes2` stay.
- One `JOYBOT:` call in `lib/chat-runtime.ts` `toRuntimeMessage` (import plus 2 lines; parameter renamed `stored`). Nothing else outside the plugin; `status.ts` and `system-message.tsx` untouched.

**Tests added** (no existing test changed): `chat/words.test.ts` (20 cases: the Goal's event, 12 forms, skill call, longer words and paths, user and reply unchanged) and `lib/chat-runtime.joybot-words.test.ts` (3 cases through `toRuntimeMessage`). The second lives outside the plugin because lint forbids app imports inside it; same pattern as `approval.joybot.test.tsx`.

**Done when**
1. Pass: 23 new tests.
2. `pnpm run typecheck` exit 0. Full `pnpm run lint`: 2 errors, both in my first placement of the runtime test; moved, then `eslint` on the 5 changed files exit 0 (I did not re-run the whole lint after the move). `vitest --project ui src/plugins/joybot` plus the moved test: 84 files, 1207 tests pass.
3. The engine diff against `v0.23.1` printed nothing.

**Debt: shown paths and text that can still carry the name** (left on purpose)
- A path in a system line (`references/hermes-agent/...`, `~/.hermes/...`), a link to the engine's repository, a path in any tool call's args (including `skill_manage` `path`).
- Tool results and the open detail of a tool call (the engine's own output, e.g. "Skill 'hermes-agent' created"): data, not worded by the app. Not rewritten.
- `asyncResult` (a background run's report), the safety notice, and the engine's app's own screens (their i18n is the `JOYBOT:` wording job, not this).
- A skill name in a tool's title other than the three skill tools above.

**Honest notes:** I wrote `words.test.ts` before `words.ts` but could not see it red: dependencies were still installing and the first run's worker timed out under load. It was green on the first run that executed. Not looked at in the real app (not started).

## Verification

(The orchestrator writes this.)
