# gwizabot-engine

GwizaApp's own code for the engine: the Brain, Approval, Budgets and Missions of GwizaBot, the staff of Agents. Nothing here is inside an engine folder, and the engine itself is not edited.

`addon/gwizabot/` is the Brain: a Hermes memory add-on that every Agent loads, plus the web API the Brain screen calls. Hermes loads a memory add-on from each Agent's own data folder, so the add-on is installed by copying it there. The decision is in `docs/decisions/0002-one-brain-in-one-shared-store.md`.

## Install into the data folder

With Hermes's pinned tools active (see `GWIZAAPP.md`), from the fork's root:

```powershell
python gwizabot-engine/install.py
python -m hermes_cli.main gateway restart --detach
```

Run both again after any change to `addon/gwizabot/`. The installer compares content, so it only reports an Agent as `attached` when something changed. Raise `addon/gwizabot/VERSION` when the add-on changes; the web API reports it.

## Tests

The tests run on the Python of Hermes's test environment, which activation provides:

```powershell
& $env:__HERMES_TEST_PYTHON -m pytest gwizabot-engine/tests -q -p no:cacheprovider
```

They never touch the real data folder: each test gets an empty temporary one.

## Rules

- `store.py`, `access.py`, `recall.py` and `missions.py` import the standard library only.
- The add-on never writes the text of a Memory, a message or a tool argument to a log.
- The add-on imports from Hermes only what Hermes publishes for add-ons (`hermes_cli/data/plugin_api.json`), with four exceptions, each inside a `try`: the price estimate, the "nobody is watching" test and the "approvals are off" test (`guard.py`), and the task-board functions (`board.py`, the only file that touches the board).
