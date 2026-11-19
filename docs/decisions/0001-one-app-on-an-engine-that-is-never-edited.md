---
status: accepted
---

# One app, built on an engine that is never edited

Joyfillia is one desktop app: a window, with an open-source agent engine behind it that runs every Agent on the computer. Joyfillia starts from that engine's own desktop app and reshapes it. The engine's own code is never edited. Everything Joyfillia adds lives in two places of its own: one bundled plugin for the screens, and one add-on for the engine. We chose this because the engine already runs agents, group conversations, schedules, a terminal and a browser on Windows, and leaving it untouched means its updates can still be taken.

Which engine it is, and under which licence, is in [licences](../engineering/licences.md).

## Considered Options

- **A new desktop app talking to the engine from outside.** Touches far less of the engine's app, but rebuilds screens that already exist.
- **The engine's app as it is, with Joyfillia as plugins only.** Cheapest to keep current, but a plugin cannot rename the app, replace its left pane or take over its start page, so it would not be Joyfillia.

## Consequences

- Joyfillia's screens live in one bundled plugin. Inside it, files reach the engine's app only through its plugin kit; one file alone may import the engine app's own parts, so a change there is fixed in one place.
- What a plugin cannot do is done with a short list of marked edits to the engine app's desktop files. Each carries a comment that says why, so they can all be listed and carried across an update.
- Anything that seems to need an engine change must first be tried through settings or the add-on.
- The engine's desktop app is large and changes every few days at its source. Joyfillia will drift from it, and taking its desktop updates costs work. This is the main upkeep risk.
- A few engine functions that Joyfillia uses are not promised to stay. They are listed in [foundations](../engineering/foundations.md) and checked after every engine update.
- Joyfillia needs its own identity, code-signing certificate and update feed before strangers install it.
