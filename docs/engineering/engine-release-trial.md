# A trial merge of the engine's next release (27 November 2026)

Brief 246. This page measures what taking the engine's next release costs and proposes how to make it cheaper. It changes nothing: the trial merge was thrown away, and nothing reached `main`. The engine's maker is not named here; a file and line stand in for a name.

## The release

| | |
|---|---|
| Base | tag `v0.23.1`, 9 November 2026 |
| Newest release after it (not a canary, not a release candidate) | tag `v0.23.4`, 23 November 2026 (`v0.23.2` and `v0.23.3` lie between) |
| Commits between | 10,972 (9,072 on the first-parent line); 339 of them touch `apps/desktop` |
| Files the release changes | 9,203 in the whole repository; 655 in `apps/desktop` |
| Engine folders after the merge | identical to `v0.23.4` (`git diff --stat v0.23.4 -- <the engine folders>` printed nothing) |

## What the merge met

`git merge --no-commit v0.23.4` on `main` (d353d07e2b). Of Joyfillia's 279 modified files, the release also changes 66. 11 of those conflicted, all in `apps/desktop`; the other 55 merged by themselves and still need reading, because a merge that applies cleanly can still be wrong.

| Folder | Conflicts |
|---|---|
| `apps/desktop/electron` | 3 (`deep-link-protocol.test.ts`, `hardening.ts`, `main.ts`) |
| `apps/desktop/src` | 7 (`api/system.ts`, `app/command-center/maintenance.test.tsx`, `components/assistant-ui/thread/assistant-message.tsx`, `i18n/en.ts`, `lib/chat-runtime.ts`, and `group-chat.ts` and `i18n.ts` in the engine's own bundled staff plugin, beside `joybot/` in `src/plugins/`) |
| `apps/desktop/scripts` | 1 (`write-build-stamp.mjs`) |

### Each conflict, and what was done

| File | Hunks | Joyfillia's change there | Kind | Trial result |
|---|---|---|---|---|
| `electron/deep-link-protocol.test.ts` | 2 | Joyfillia's link-scheme test (`JOYBOT:`) | Both sides added imports and a test | Resolved: imports joined, both tests kept |
| `scripts/write-build-stamp.mjs` | 1 | Loads Joyfillia's identity file (`JOYBOT:`) | Import lines | Resolved: imports joined |
| `electron/main.ts` | 4 | 27 `JOYBOT:` edits | 2 import blocks, 1 wrapper around the engine's backend-resolving function (the engine added a `progress` argument), 1 boot step with a renamed word | Resolved: imports joined (one import the engine removed and Joyfillia no longer used was dropped), the wrapper passes `progress` on, the boot step took the engine's new shape with Joyfillia's word |
| `src/api/system.ts` | 1 | Debug share refuses while "send diagnostics" is off (`JOYBOT:`, brief 241) | The engine gave the function an `owner` argument | Resolved: the engine's new signature, with Joyfillia's refusal first |
| `src/lib/chat-runtime.ts` | 1 | The one call to Joyfillia's words (`JOYBOT:`) | The engine added a helper just above | Resolved: both kept |
| `src/components/assistant-ui/thread/assistant-message.tsx` | 2 | Two imports and the stored id (`JOYBOT:`) | The engine changed which approval the turn waits on, on a line Joyfillia never changed | Resolved: the engine's approval line, Joyfillia's additions kept |
| staff plugin `group-chat.ts` | 1 | An import of the first Agent's name (`JOYBOT:`) | Both sides added an import | Resolved: both kept |
| staff plugin `i18n.ts` | 1 | One word renamed | The engine deleted the key; nothing else uses it | Resolved: the engine's deletion |
| `src/i18n/en.ts` | 3 | Product name in strings | Two words in keys the engine renamed; the approval strings moved by the engine to a new file `src/i18n/en_approval.ts` | Resolved: the engine's keys with Joyfillia's word; the product name replaced in the new file (8 places), as Joyfillia did in the old block |
| `electron/hardening.ts` | 2 | The plugin door-key rule (`JOYBOT:`, briefs 112, 116): security code | The engine rebuilt the sensitive-file check around a new shared normaliser and a new credential-store rule | **Not resolved.** Joyfillia's rule must be put back into the engine's new structure by hand; tier 3 |
| `src/app/command-center/maintenance.test.tsx` | 3 | A test that the Debug share button is not drawn (`JOYBOT:`, brief 241) | The engine added three tests that press that button (its new consent step) | **Not resolved.** A decision: the engine's tests cannot pass while Joyfillia hides the button, and a test is never deleted without a yes |

Same kind: of the 21 hunks, 7 are import lines, 4 are a product name in a string, 1 is strings the engine moved to a new file, 2 are both sides adding next to each other, 3 are an engine signature change around a Joyfillia edit, and 4 are the real logic of the two unresolved files.

### The trial branch was not kept

The merge could not be committed. Since `pnpm install` sets up the repository's pre-commit hook, every commit lints its staged files, and a merge stages every file the release brings (about 5,600 Python files and 700 app files). The two unresolved files fail the app's lint because they still carry conflict markers, and a hook is never bypassed. The Python lint also failed, for a reason in the sandbox: its pinned lint tool was missing. The 10 resolved files passed the app's lint. So the merge was aborted, and to redo the trial you run `git merge v0.23.4` and resolve as in the table above. It takes under an hour. The real merge will have the same hook to pass: about 100 seconds, and only once both of those files are resolved.

### Breaks the merge brings that are not conflicts

Found by the type check on the merged tree (run with the two unresolved files set aside for the measurement only):

- `electron/main.ts:5091` in the merged tree (`:5079` on `main`). Joyfillia's add-on step at first start calls `bundledPayload`, which the release removed for an asynchronous `runnableBundledPayload`. The add-on step must become asynchronous; proving it needs a packaged build.
- `src/api/system.test.ts:24`, a file Joyfillia added: calls the debug-share function without the new `owner` argument.
- New product names in text Joyfillia had renamed: the release adds 21 engine names in the English strings (`en_notifications.ts` 4 more, `en_local_models.ts` 1, `en.ts` 1, and the new files `en_approval.ts`, `en_backup_transfer.ts`, `en_sandbox.ts`), and up to 145 string lines with the name across the app's code. Nothing flags them; they reach the screen.
- The engine functions Joyfillia relies on ([foundations](foundations.md#engine-functions-that-are-not-promised-to-stay)) are all still there by name in `v0.23.4`. Their behaviour was not tested: the add-on's tests need the engine's Python, which was not set up here.

## What a full merge would take

**15 to 30 hours**, two to four working days, resting on:

| Step | Hours | What it rests on |
|---|---|---|
| The 9 mechanical conflicts | 0.5 to 1 | Done in this trial in about 45 minutes |
| The door-key rule in the new sensitive-file check, with its tests and a review by another model | 2 to 4 | Security code, tier 3 |
| The Debug share tests | 0.5 to 1 | After the decision (question 1 below) |
| The add-on step on the asynchronous payload | 1 to 3 | Needs a packaged Windows build to prove |
| `system.test.ts` | 0.25 | One argument |
| Reading the 55 files both sides changed that merged by themselves | 3 to 5 | About 5 minutes a file |
| The engine's new names on screen | 2 to 4 | 21 strings at least, up to 145 lines to sort |
| The engine functions, the add-on's tests on the new engine | 1 to 2 | |
| The full checks (`test:ui` 40 minutes, the platform tests, the build), a Mission walked, and fixing what they find | 5 to 10 | The least known part: 655 changed app files under Joyfillia's tests |

## Today's modified files

Counted with `git diff --name-only --no-renames --diff-filter=M v0.23.1 HEAD` on `main` (d353d07e2b): **279** modified files (the Owner's figure was 266; the difference is the work since). Joyfillia also added 1,166 files; 41 of them sit in the engine's app outside `src/plugins/joybot/`. Added files cannot conflict and are not counted here.

| Folder | Files | Word renames only | Tests (not word-only) | Code | Pictures, style |
|---|---|---|---|---|---|
| `apps/desktop/electron` | 76 | 49 | 8 | 19 | |
| `apps/desktop/src/app` | 41 | 25 | 7 | 9 | |
| `apps/desktop/src/plugins` (the engine's staff plugin) | 31 | 10 | 9 | 12 | |
| `apps/desktop/src/i18n` | 30 | 26 | 1 | 3 | |
| `apps/desktop/src/lib` | 22 | 14 | 2 | 6 | |
| `apps/desktop/src/store` | 20 | 14 | 2 | 4 | |
| `apps/desktop/src/components` | 19 | 6 | 4 | 9 | |
| `apps/desktop/src/api` | 7 | 5 | | 2 | |
| `apps/desktop/scripts` | 6 | | 3 | 3 | |
| `apps/desktop/src/themes` | 5 | 1 | 3 | 1 | |
| `apps/desktop/src` other (`contrib`, `sdk`, `main.tsx`, `global.d.ts`, `styles.css`) | 9 | 1 | 2 | 5 | 1 |
| `apps/desktop` top level and `assets/`, `public/` | 10 | 1 | | 4 | 5 |
| Root (`README.md`, `.gitignore`, `pnpm-lock.yaml`) | 3 | | | 3 | |
| **All** | **279** | **152** | **41** | **80** | **6** |

"Word renames only" means every changed line differs only by the product's name, once comment lines are set aside. Of the 152: 27 are strings files, 39 are tests, 86 are code. 53 files carry no `JOYBOT:` comment: 44 tests, 5 pictures, the lock file, `README.md`, `intro-copy.jsonl`, and `apps/desktop/package.json`.

## How to make the number smaller

Each line is a proposal. Nothing is moved by this brief.

| # | Change | Where it goes | Files it removes | Risk |
|---|---|---|---|---|
| 1 | Product-name words in the strings files: one replacement applied where the string catalogue is loaded, with the same rules as `src/plugins/joybot/chat/words.ts` (which already does this for chat lines) | One seam file in Joyfillia's plugin, plus one call in the catalogue loader | 26 (27 strings files out, 1 loader in) | Low. It also catches the 21 new names this release brings, which today slip through. A word that must stay (a path, a setting name) needs the rules `words.ts` already has |
| 2 | Tests that only check renamed words | They go back to the engine's, unchanged, once 1 and 3 are done; one Joyfillia test checks the replacement | 39 | Low. Coverage moves into one test of the replacement |
| 3 | Product-name words in code (dialog titles, notices, log text): replaced at build time by a step in the bundling scripts, from a list, in string literals only | `scripts/bundle-electron-main.mjs` (already modified) and the renderer's build settings | up to 86 | Medium to high. What runs is not what the source shows; a careless list hits names of settings, folders or variables. Start with the electron folder's 37 |
| 4 | Tests that only add a case to an engine test file | Their own sibling files (`*.joybot.test.ts`), as `approval.joybot.test.tsx` already does | 22 of the 41 | Low. If the engine renames the module, the import breaks loudly |
| 5 | The icons | The build settings point at Joyfillia's own icon folder (the settings file is already modified) | 5 | Low. Windows keeps old icons in a cache |
| 6 | `README.md` | Back to the engine's; Joyfillia's text already lives in `JOYFILLIA.md` | 1 | The repository's front page then shows the engine's text. The Owner decides |
| 7 | Offer to the engine's maker five small, product-neutral seams: a word hook in the string catalogue; a way to add a sensitive-file rule to the hardening module; a switch that turns off the diagnostic upload; a wrapper for the engine's start environment; a step that runs before the engine starts | Upstream | 6 to 10 more, and 3 of this release's 11 conflicts (`hardening.ts`, `maintenance.test.tsx`, `system.ts`) | Nothing changes until they accept; it takes weeks; offering code publishes it |
| 8 | The engine's staff plugin (29 modified files) | Kept as it is | 0 | Copying it into Joyfillia's own folder would remove 29 but lose the engine's fixes: this release rewrote `group-chat.ts` (85 lines out) |

With 1, 2, 4 and 5: **279 down to about 187**. With 3 as well: **about 100**. Removing files does not remove conflicts one for one: of this release's 11 conflicts, 2 (`en.ts`, the staff plugin's `i18n.ts`) go with 1, and 3 more go only with 7.

## The package's name, author and address

Every field in the package files and the app's build settings that still carries the engine's name, maker or address. "Joyfillia's builds" means the default build and Joyfillia's bundled build (`JOYFILLIA_BUNDLED=1`); the engine's other variants are not built from this repository.

| File:line | Field | Today's value | Proposed |
|---|---|---|---|
| `package.json:2` | `name` | the engine's package name | `joyfillia` |
| `package.json:4` | `description` | the engine's description of itself | "Joyfillia, a desktop app for working with AI agents." (the synopsis in `joybot-engine/release/identity.cjs`) |
| `package.json:25` | `repository.url` | the engine's repository address | Joyfillia's own repository. The Owner decides whether it is public |
| `package.json:29` | `bugs.url` | the engine's issue tracker | The Owner decides |
| `package.json:31` | `homepage` | the engine's repository front page | The Owner decides |
| `package.json:12` | the `install:desktop` script | filters on the app's package name (next row) | Changes with it |
| `apps/desktop/package.json:2` | `name` | the engine's short name | `joyfillia-desktop`. Check first that nothing finds the data folder by it: `productName` is set, so the app's own name does not change |
| `apps/desktop/package.json:6` | `description` | "the engine's desktop shell" | The synopsis, as above |
| `apps/desktop/package.json:7` | `author` | the engine's maker | The Owner decides |
| `apps/desktop/package.json:10` | `repository.url` | the engine's repository address | As `package.json:25` |
| `apps/desktop/product-identity.cjs:68` | `cliName` | the engine's short name, used by every build, Joyfillia's included | `joyfillia` |
| `apps/desktop/electron-builder.config.cjs:232` | Mac disk image background | the engine maker's artwork, used by Joyfillia's Mac builds too | The Owner decides (the artwork is his to give, brief 168) |
| `apps/desktop/electron-builder.config.cjs:178` and `:305` | app category | developer tools | Not a name; noted because Joyfillia is for people who do not write code: "productivity". The Owner decides |
| `joybot-engine/release/identity.cjs:16`, `:32`, `:38` | publisher, feed address | a placeholder and empty | The Owner decides (signing identity, download host) |

Fields that carry the engine's name or maker but are never read by Joyfillia's builds, and so need nothing: `product-identity.cjs:16-22` (the engine's variants), `:80` and `:87` (the engine's branch of the app id), `:93-95` (the engine maker's store identity); `electron-builder.config.cjs:60` (the default feed repository), `:94` (the link scheme), `:224` (installer title), `:276` (publisher name), `:307-310` (Linux maintainer and synopsis); `scripts/msix-shared.mjs:43-44` (the engine maker's publisher). Each has a `JOYBOT:` branch to Joyfillia's value. None of these fields is changed by the release.
