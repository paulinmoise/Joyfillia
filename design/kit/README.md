# Joyfillia design kit

The Joyfillia design system and its first six screens, as real React code.

**These screens run on sample data. Nothing here is connected to a real Agent, model or account yet.** Controls that would act on the outside world say "Not connected yet" when used.

## Run it

Needs Node 24 and pnpm.

```
pnpm install
pnpm dev
```

Then open http://127.0.0.1:5183

| Screen | Address |
|---|---|
| Mission Control | `/#/` |
| Agent workspace | `/#/agents/frank` |
| Room | `/#/rooms` |
| Approvals | `/#/approvals` |
| Brain | `/#/brain` |
| Settings | `/#/settings` (the three dots beside the Owner's name) |
| Design system reference | `/#/design-system` |

`pnpm typecheck` checks the code. `pnpm build` makes a production build.

## What is where

```
src/
  styles/tokens.css   every colour, type size, radius, shadow and glass level
  components/         shared parts (Glass, Button, badges, controls, icons, the monitor)
  mascots/            the eight characters
  shell/              the window: canvas, sidebar, page frame, status pill
  screens/            one file per screen
  data/               what the screens show; today all of it is sample data
  i18n/               every word the app shows, one file per screen
DESIGN.md             the design system, explained
```

## Why these tools

React 19, Vite 8, Tailwind CSS 4, TypeScript 6 and react-router 8 are the same versions the desktop app uses, so these screens can move into Joyfillia without being rewritten. Fonts (Outfit, Figtree, JetBrains Mono; SIL Open Font License) are bundled, so the app does not need the internet to look right.

## Connecting it later

`src/data/index.ts` is the one place the screens get their data from. Wiring the screens to the engine means replacing what that file exports and replacing each `notConnected(...)` call with the real action.
