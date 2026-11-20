# Joyfillia

Joyfillia is a desktop app in which a person who does not write code gets real work done with AI agents, in one place.

- **Work hands-on.** Open a folder as a Workspace, start a Session, and ask for what you want in plain words. An Agent does the work on your computer while you watch it in a terminal and see the result in a preview.
- **Run a staff.** JoyBot is your standing staff of named Agents. They share one Brain, carry out Missions, and ask for your Approval before anything leaves your Company or costs more than your Budgets allow.

It runs on Windows 11. Work, files, the Brain and keys stay on your computer.

## Where it stands

20 November 2026. The workbench (stage 1) and your own plan (stage 2) are built, with a few things still open: the Owner's first run on a new data folder with his key, and a full day on his own plan with no key. The other six stages are ahead. No code is written for a stage before its design is approved.

| To know | Read |
|---|---|
| What Joyfillia is and who it is for | [docs/product/vision.md](docs/product/vision.md) |
| Every feature, with its status | [docs/product/features.md](docs/product/features.md) |
| Free and Pro: limits and prices | [docs/product/free-and-pro.md](docs/product/free-and-pro.md) |
| What must always be true, and the risks | [docs/product/requirements.md](docs/product/requirements.md) |
| The eight stages | [docs/plan/roadmap.md](docs/plan/roadmap.md) |
| The words Joyfillia uses | [docs/GLOSSARY.md](docs/GLOSSARY.md) |
| Why it is built this way | [docs/decisions/](docs/decisions/) |
| Every decision, in order | [docs/decisions/ledger.md](docs/decisions/ledger.md) |
| How it looks | [design/](design/) |

## For builders

| To know | Read |
|---|---|
| The working rules, and how to start the app from source | [JOYFILLIA.md](JOYFILLIA.md) |
| How the app is put together | [docs/engineering/foundations.md](docs/engineering/foundations.md) |
| What is built, what is proved, what is still open | [docs/engineering/what-is-built.md](docs/engineering/what-is-built.md) |
| What is inside, and under which licence | [docs/engineering/licences.md](docs/engineering/licences.md) |

## What is in this repository

```
README.md          this page
JOYFILLIA.md        working rules for builders
docs/              everything written about Joyfillia
design/            the design system, the design kit, the screens
apps/desktop/      the desktop app
  src/plugins/joybot/    Joyfillia's own screens
joybot-engine/   Joyfillia's own part of the engine: the Brain, Approval, Budgets, Missions
everything else    the open-source engine Joyfillia is built on, kept exactly as it came
```

Joyfillia is built on an open-source agent engine, used under its own licence. Its notice is in [LICENSE](LICENSE) and must stay there. The engine's own guides (`AGENTS.md`, `CONTRIBUTING.md`, `website/`) describe the engine, not Joyfillia.
