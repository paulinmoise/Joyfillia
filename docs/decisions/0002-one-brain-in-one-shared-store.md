---
status: accepted
---

# One Brain, built by us, in one shared store

The engine keeps memory for each agent apart and has no shared memory. Joyfillia builds the Brain itself, as one memory add-on that every Agent loads. All of them write to one local store, which holds Company memory, Workspace memory and the register of who belongs to which Workspace. The engine's own memory for each agent is kept as that Agent's Private notes. We chose this because no ready-made memory system met the constraints together: one installer, no Docker or WSL, no outside server, only permissive licences, and three layers of access.

## Considered Options

- **A ready-made memory service.** The established ones need a database server or containers, or are under a licence Joyfillia cannot ship, or cost model calls for every message taken in.
- **A ready-made local memory add-on.** The closest fit keeps memory per agent and has no Company and Workspace layers.

## Consequences

- The add-on's source lives outside every engine folder. An install step copies it into the data folder and into each Agent's own folder, and sets it as that Agent's memory add-on. Copies are compared by content, so an Agent can never be left on older code unnoticed.
- All copies open one database file. The same folder carries the web address the Brain's screens call.
- A shared store goes against the engine's own convention that an add-on keeps its data in the calling agent's folder. The engine does not block it. An engine update could start to. A later reader should know the shared store is deliberate.
- Agents run both inside the engine and as separate programs, so the store must stay correct with several writers at once. It must retry when the file is busy and raise its own alarm, because the engine swallows an add-on's errors.
- Each Agent has one memory add-on slot, and the Brain takes it.
- A newly hired Agent has no Brain until it is attached. Joyfillia's own hiring attaches first and speaks to the Agent second.
- Search starts with keywords only. Search by meaning is added only when a way to do it works on a computer with no graphics card.
- The Brain's access rules are rules, not a sandbox: an Agent with file tools can read the data folder.
