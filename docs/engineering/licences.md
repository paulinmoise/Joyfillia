# Joyfillia: what is inside, and under which licence

Joyfillia is the Owner's product. It is built on open-source parts, each used under its own licence. Only the MIT and Apache-2.0 licences are accepted ([decision 0006](../decisions/0006-nothing-from-another-product.md)).

## The engine

| Part | What it is | Licence | What the licence asks |
|---|---|---|---|
| Hermes Agent, release `v0.23.1` | The agent engine and the desktop app Joyfillia starts from | MIT, copyright Nous Research | Its copyright notice and licence text stay with the code. They are in [`LICENSE`](../../LICENSE) at the root, and that file must not be removed or changed |

The MIT licence lets Joyfillia be changed, sold and kept closed. It does not ask for Joyfillia's own source to be published.

The engine's own guides for developers stay in the repository as they came (`AGENTS.md` at the root and in each area, `CONTRIBUTING.md`, the `website/` folder). They describe the engine, not Joyfillia, and builders need them.

## Joyfillia's own work

Everything in `apps/desktop/src/plugins/joybot/`, `joybot-engine/`, `docs/` and `design/` is Joyfillia's own: its code, its words, its eight characters, its drawings.

## Services Joyfillia connects to

These are used through each person's own account. Nothing of theirs is shipped inside Joyfillia.

| Service | Used for |
|---|---|
| A person's own AI vendor programs (Claude Code, Codex and others) | Work on that person's plan |
| Model providers, by key | Work on a key |
| AgentMail | An Agent's own email address |

## Fonts

Outfit, Figtree and JetBrains Mono are bundled with the app under the SIL Open Font License, which allows a font to be shipped inside a product. The rule about MIT and Apache-2.0 is about code. Each font licence file is read again before the first public release.

## Before a library is added

1. Read its licence file, not only what a package index says.
2. MIT or Apache-2.0: allowed. Anything that asks for Joyfillia's source to be published: refused.
3. Add a row here.

## Not yet checked

- The licence file inside the engine app's interface kit (`@nous-research/ui`). The package index lists it as MIT; the file itself has not been read.
