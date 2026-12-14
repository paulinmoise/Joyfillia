# 323: review of a Memory and a note showing what they say (brief 320)

You are a worker. Your rules are `.claude/agents/reviewer.md` and "Rules for every thread" in `CLAUDE.md`. This file is the whole job. You change no code: you read, you run tests and small probes of your own, and you write only "Report" in this file, on your own branch cut from `main`.

- **Tier:** 3: a security review of a tier 3 change, by a model that did not build it
- **Way of working:** turn-based
- **Runs on:** Sonnet 5.5 (`claude-sonnet-5-5`), high effort, cloud
- **Base:** `origin/main`; the work under review is `origin/room/320-notes-and-memories-show-what-they-sa-mkiz`
- **Approach first:** no

## Goal

Say whether the change of brief 320 may be merged: **pass**, **pass with should-fix**, or **block**. A block is a hole a real attacker could use, a lost or wrong piece of the Owner's data, or a broken rule at a trust boundary of [the code standard](../../engineering/code-standard.md).

## Read first

- The brief under review, with its Threat note, Approach and Report: `git show origin/room/320-notes-and-memories-show-what-they-sa-mkiz:docs/process/briefs/320-notes-and-memories-show-what-they-say.md`
- The diff: `git diff origin/main...origin/room/320-notes-and-memories-show-what-they-sa-mkiz -- joybot-engine`
- [The code standard](../../engineering/code-standard.md), parts 2 and 3

## What to look at

- `shown.shows_as_is(text, lines=True)`: name every sign that changes how text is shown or hides text and say whether it passes: the direction signs (`U+202A` to `U+202E`, `U+2066` to `U+2069`, `U+200E`, `U+200F`, `U+061C`), zero-width signs (`U+200B` to `U+200D`, `U+2060`, `U+FEFF`), tag characters (`U+E0000` block), variation selectors, the interlinear annotation signs, soft hyphen, line and paragraph separators (`U+2028`, `U+2029`), other control signs, unpaired surrogates. And the other side: ordinary writing that must pass (Arabic, Hebrew, Persian with the zero-width non-joiner that its spelling needs, Indic scripts with joiners, emoji made of several signs with a zero-width joiner, accents written as combining marks). A refusal of ordinary Persian or of a family emoji is a finding; say what the rule should be.
- Every door that changes a Memory or a note: is there one that does not ask the check (the Agent's tools, the Owner's routes, the read-back of a note, the engine's own notes copied in, the tidy-up, sync from the service)?
- The refusal sentence never quotes the refused text.
- The put-back by text match: can an Agent make a note text that matches a kept version and so slip lines in as the Owner's, or the other way, make the Owner's real typing wait for ever? What is compared (line ends, a final line break, spaces)?
- Old rows that hold such signs: where are they still shown raw?

- For each road in the brief's Threat note: is it really closed? Try to break it with a probe or a test of your own (do not commit it; describe it so it can be repeated).
- The code standard: which rules of part 3 does the diff break; did a debt of part 5 grow; does the rule have one owner.
- The tests: do they fail without the behaviour; do they go through the public door; was any existing test weakened.
- Secrets, logs (kinds and counts only), words a person reads (plain, no other product named).

## Not in scope

Any change to code or to other documents. The engine's folders are read only. The data folders are never read.

## Done when

"Report" holds, in 40 lines at most: the verdict in the first line; each finding with its file and line, what an attacker or a mistake does with it, how you showed it (command and output), and the smallest fix; what you ran and what you did not. Pushed on your own branch.

## Stop and report if

- a secret or a permission is needed

## Report

## Verification
