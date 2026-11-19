# GwizaApp: the design

How GwizaApp looks, and the rules that keep every screen looking like it belongs.

| What | Where |
|---|---|
| The design system, explained: principles, colour, type, glass, the characters, the parts | [kit/DESIGN.md](kit/DESIGN.md) |
| The design kit: the design system and the first six screens as real code, on sample data | [kit/](kit/) |
| Every colour, size, radius, shadow and glass level | [kit/src/styles/tokens.css](kit/src/styles/tokens.css) |
| The eight characters | [kit/src/mascots/](kit/src/mascots/) |
| The same tokens and characters as the running app uses them | `apps/desktop/src/plugins/gwizabot/ui/` |

## The look in a few lines

- **Glass floats on warm paper.** A dotted cream paper with soft glows; panels are frosted glass.
- **Yellow means "this needs the Owner"**, and nothing else.
- **One hero on each screen:** the brightest glass marks the single thing to look at first.
- **Agents are characters.** Each of the eight has a look and a colour of its own. Gwiza, the Chief of Staff, is also the logo.
- **Plain words**, from the [glossary](../docs/GLOSSARY.md).

## The six approved screens

Mission Control, an Agent's workspace, a Room, Approvals, the Brain and Settings. All were drawn for a 1440 x 900 window.

- **As code:** start the kit (`pnpm install`, then `pnpm dev` in `kit/`) and open the addresses in [kit/README.md](kit/README.md). The kit runs on sample data and says so.
- **As drawings:** in the Owner's design file. Their pictures belong in [screens/](screens/). They are not there yet: the design app was closed when this folder was made.

The six screens are the staff side of the app. On them the app's name still reads as it did when they were drawn; it becomes GwizaApp in stage 1's design.

## Not designed yet

- The hands-on side: a Workspace, a Session with its terminal, files and preview. This is stage 1's design.
- A Mission's page, the Missions card and the "New Mission" dialog follow no drawing. They were given Mission Control's look in code, and the Owner has not said yes to them.
- A compact layout for a small laptop screen.
- The app's name on screen, and where GwizaBot is shown.

## Rules for a new screen

1. Look for an existing token or part first. Most new screens need none.
2. Never write a colour, a size or a shadow that is not a token.
3. Every character faces the front. The drawings are flat: nothing turns, spins or tilts in depth.
4. Change the tokens in the kit and in the app together.
