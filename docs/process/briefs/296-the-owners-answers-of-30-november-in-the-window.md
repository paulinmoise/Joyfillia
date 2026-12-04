# 296: the Owner's answers of 30 November, in the window

You are a worker. Your rules are `.claude/agents/builder.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job.

- **Tier:** 1. Four small changes the Owner answered on 30 November (ledger, "sixteen answers"). None changes what is allowed: the main process and the add-on decide that, and they are not touched here
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5, high, cloud, own branch
- **Base:** `main`
- **Approach first:** yes, short: for each of the four, the file that owns it and the test you will write first. Then stop until it is approved

## Goal

Four things a person meets today end in the wrong words or a dead end. Each is fixed where its rule already lives; nothing new is drawn.

1. **"Asks first" says what happens.** The chip's explaining words become: "It asks you before a command that looks risky or that leaves your folder". The chip's name stays "Asks first". The rule itself does not change (a stricter rule comes after the beta).
2. **A fetch in a Session's copy waits two minutes for a sign-in**, not 30 seconds. The push's five minutes stay.
3. **A slash command Joyfillia does not offer, typed by hand, is answered by the box itself:** "/status is not available in Joyfillia." (with the command the person typed), and nothing is sent to the engine. Today the person reads the list's refusal.
4. **Ctrl+N on Home opens the Chief of Staff's chat.** Today it opens the engine's own new-conversation screen with no Workspace, and a message there is refused (known issues, "Ctrl+N on Home opens a screen that can only be refused"). Inside a Workspace the key keeps doing what it does today (a new Session there). Show by a grep every other way to reach that engine screen (a key, the palette, a menu, a route) and send each to the same place.

Does it solve today's problem: yes, four dead ends or wrong words. Does it make the next change easier: each rule stays in the one module that owns it; say in the Report where you put each and why.

## Read first

- `CLAUDE.md`, the folder map: `apps/desktop/` outside `src/plugins/joybot/` changes only with a `JOYBOT:` comment that says why
- `docs/decisions/ledger.md`, the ruling "sixteen answers" of 30 November 2026
- `docs/process/known-issues.md`, the entry on Ctrl+N
- For 1: `git grep -n "Asks first" -- apps/desktop/src`
- For 2: `git grep -n "worktree" -- apps/desktop/electron` and the fetch's wait; find the 30 seconds with `git log -S` before changing it
- For 3: the list of slash commands Joyfillia offers, and where the composer sends one (`git grep -n "slash" -- apps/desktop/src/app/chat/composer apps/desktop/src/plugins/joybot`)
- For 4: `apps/desktop/src/store/keybinds.ts`, `apps/desktop/src/app/hooks/use-keybinds.ts`, `session.new` in `apps/desktop/src/app/chat/sidebar/index.tsx`, and how Home's box opens the Chief of Staff's chat

## In scope

The renderer files that own the four, their tests, and for 2 the one constant in `apps/desktop/electron` with its test.

## Not in scope

`socket-door.ts`, `socket-relay.ts`, `work-folders.ts`, `fs-ipc.ts` and everything of brief 275 (another worker is in them). The add-on. The engine's folders. The list of what the window may send. Existing tests, CI, this brief's "Done when". Any new screen, button or word not named above.

## Constraints

- Tests first, each failing before its code.
- The words exactly as written above.
- For 3 the box decides only what it shows; main still refuses the command if it is sent. Do not weaken or widen main's list.
- No new dependency.

## Skills to load

`tdd`.

## Done when

From `apps/desktop`: `pnpm run typecheck` exits 0; `pnpm run lint` shows no new problem in the files you changed; `pnpm exec vitest run --project ui src/plugins/joybot src/app/chat src/store` shows your new tests passing and no test failing that passes on `main`; the electron test for 2 passes. `git diff --stat v0.23.1 -- agent gateway tui_gateway hermes_cli tools plugins cron ":(top,glob)*.py"` prints nothing. The orchestrator then checks all four by hand on the real app.

## Stop and report if

- the same error or failed check comes a second time
- the approach has to change
- something outside the scope must be touched
- a secret or a permission is needed
- for 4, the Chief of Staff's chat cannot be opened from a key without a new conversation being created with no folder

## Approach

## Report

## Verification

- **5 December 2026, the orchestrator, `18bc9565b4` merged with `main` (tree `0ca3e036d94`), on Windows:** electron (`git-owner`, the door, the relay) 128 passed, 1 skipped; ui over eight folders 8,118 passed, 18 failed in 5 files, and the same 18 fail on `main` (run by me on `11475d92d0e`); typecheck 0; eslint 0 errors, 2 old warnings, on 28 files; the engine untouched. The diff read: no dependency, key, skipped test or debug code.
- **By hand on the second app:** "Asks first" reads the new words; `/status` gives the note, the words stay, nothing is sent (picture `296-slash2.png`); Ctrl+N and Ctrl+T on Home open the Chief of Staff's chat (`296-n.png`). **Fails:** Ctrl+N from a Session inside the Workspace "Bakery site" leaves it for the Chief of Staff's chat. Item 2 (the two minutes) checked by its test only.
- **Send-back 1, 5 December.** Not merged.

