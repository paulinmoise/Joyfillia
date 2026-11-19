# Joyfillia design system

The rules behind the six approved screens (Mission Control, Agent workspace, Room, Approvals, Brain, Settings), written down so every later screen looks like it belongs.

- **Tokens** live in [`src/styles/tokens.css`](src/styles/tokens.css). That file is the source of truth; this page explains it. Change the two together.
- **Shared parts** live in [`src/components`](src/components), [`src/mascots`](src/mascots) and [`src/shell`](src/shell).
- **See it running:** start the app (`pnpm dev`) and open `/#/design-system`. That page reads the live tokens, so it cannot drift.

Words with capital letters (Owner, Agent, Mission, Approval…) are defined in [GLOSSARY.md](../../docs/GLOSSARY.md).

## Principles

1. **Yellow means "this needs the Owner".** A yellow badge, row or button is always something waiting on a decision. Yellow is never decoration, so the Owner can find what needs them in one glance.
2. **One hero per screen.** The brightest glass, with the shadow, marks the single thing to look at first: what needs you on Mission Control, the work in progress on an Agent's page, the request being decided on Approvals. Everything else is quiet glass.
3. **Glass floats on warm paper.** Panels are frosted so the dotted canvas and its glows show through. Depth comes from the glass levels, not from boxes inside boxes.
4. **Group by relationship.** Things that belong together share one container; unrelated things get their own. Inside a panel, a single hairline separates sections.
5. **Ink does the talking.** Text and primary actions are near-black. Colour is spent on Agents (each has one) and on status.
6. **Agents are characters.** Every Agent appears as its mascot, never as initials or a grey circle.
7. **Plain words.** Labels say what will happen ("Approve", "Read it first", "Turn into a Mission"). No jargon, and only the words in the glossary.
8. **Nothing pretends.** A control that is not wired to the engine says so when used. Sample data is labelled as sample data.

## Colour

Tailwind's stock colours are switched off. Only these exist. Use them as `bg-ink`, `text-muted`, `border-line`, and add `/NN` for transparency (`bg-ink/6`).

| Token | Value | Use |
|---|---|---|
| `canvas` | `#EAE4DA` | The paper behind everything |
| `canvas-dot` | `#B9B1A2` | The dots on the paper, one every 22px. The glows are drawn over them |
| `glow-peach` `glow-lilac` `glow-sun` | `#FFB98E` `#D9B6FF` `#FFD95A` | The blurred glows behind the glass |
| `ink` | `#17141F` | Main text, primary buttons, the active nav item |
| `ink-soft` | `#2E2B44` | Secondary text sitting directly on glass |
| `ink-mid` | `#3B3654` | Quiet icons and status text |
| `muted` | `#5E587A` | Supporting detail, roles, times |
| `placeholder` | `#6E6888` | Placeholder text in fields |
| `on-ink` / `on-ink-muted` | `#FFFFFF` / `#CFC9E6` | Text on ink |
| `signal` | `#FFC400` | Needs the Owner. Nothing else |
| `signal-deep` | `#D69E00` | The "new skill" star, where yellow sits on light glass |
| `ok` / `ok-ink` | `#2FBF71` / `#0E6B3A` | Working, passed |
| `info` / `info-deep` / `info-ink` | `#3D8BFF` / `#1A55E0` / `#0F3CB4` | Live activity, links to the live view |
| `stop-ink` | `#8A1E44` | Declined, blocked |
| `line` / `line-strong` | `#E6E1D8` / `#E0DAD0` | Hairlines on the hero glass; empty Task segments |
| `track` / `track-soft` | `#E2DEEC` / `#E6E3EE` | Empty part of a meter |
| `screen` / `screen-bar` | `#ECEAF2` / `#F1F0F5` | Quiet fills inside the live view, such as the address bar |
| `metal-light` / `metal` / `metal-shade` | `#F3F3F6` / `#DCDCE2` / `#B4B4BE` | The brushed-metal stand of the live-view display |

**Hairlines on ordinary glass** are `border-ink/12`. **Quiet tiles and chips** are `bg-ink/6`. **A row waiting on the Owner** is `bg-signal/26`.

### Agent colours

Each Agent has one colour, taken from its mascot. It is used for the Agent's dot, the Task segment it is working on, its cursor in the live view and its Workspace badge. Classes come from `AGENT_BG` in [`agentColor.ts`](src/components/agentColor.ts).

| Agent | Token | Value |
|---|---|---|
| Stella (Chief of Staff, and the logo) | `agent-stella` | `#FF6A3D` |
| Frank | `agent-frank` | `#3D8BFF` |
| Shema | `agent-shema` | `#7ED321` |
| Teta | `agent-teta` | `#EE4FDC` |
| Ganza | `agent-ganza` | `#F09400` |
| Mutoni | `agent-mutoni` | `#FF8FB0` |
| Kagabo | `agent-kagabo` | `#22CFC0` |
| Helper | `agent-helper` | `#C2BED0` |

Ganza's body is the signal yellow, so its marker colour is one step deeper. That keeps a "Ganza is working" dot from reading as "needs the Owner".

## Type

Three families, all bundled with the app (no internet needed): **Outfit** for headings (`font-display`, always weight 600), **Figtree** for everything else (the default), **JetBrains Mono** for code and exact values such as colour codes (`font-mono`).

Tailwind's stock sizes are switched off. Each class sets size and line height; weight is added where it is used.

| Class | Size / line | Typical use |
|---|---|---|
| `text-display` | 46 / 54 | The greeting on Mission Control (`tracking-display`) |
| `text-hero` | 42 / 46 | An Agent's name on its own page |
| `text-page` | 38 / 44 | Page titles (`tracking-display`) |
| `text-heading` | 26 / 32 | A title inside a hero panel |
| `text-title-lg` | 22 / 28 | A large card title |
| `text-title` | 20 / 26 | Card titles |
| `text-lead` | 17 / 24 | The line under the greeting |
| `text-strong` | 16 / 22 | The main figure in a card, large buttons |
| `text-body-lg` | 15 / 20 | Navigation, list titles, the message field |
| `text-body` | 14 / 20 | Running text |
| `text-small` | 13 / 18 | Supporting detail, small buttons |
| `text-caption` | 12 / 16 | Times, counts, tags |
| `text-label` | 11 / 16 | Group headings: bold, uppercase, `tracking-label` (use `SectionLabel`) |
| `text-micro` | 10 / 14 | The smallest labels |

Weights: 400 running text, 600 names and navigation, 700 emphasis and buttons, 800 numbers inside badges.

## Shape, depth and spacing

**Radius** is named by what it rounds: `bar` 3 · `tag` 6 · `key` 8 · `tile` 9 · `chip` 10 · `field` 14 · `row` 16 · `group` 18 · `card` 20 · `sheet` 24 · `dock` 26. Circles, pills and buttons are `rounded-full`.

**Spacing** follows a 4px unit (Tailwind's `1` = 4px). The steps the screens use most: 2, 6, 8, 10, 12, 14, 20. Panels are padded 20 at the sides and 18 at the top; panels sit 14 apart; the window edge is 12.

**Shadow** is rare. `shadow-hero` belongs to the hero glass, `shadow-screen` to the live-view display (and `shadow-window` to the window open on it), `shadow-float` to things that float above the page (the notice).

### Glass

| Level | Class or `<Glass level>` | Looks like | Use |
|---|---|---|---|
| Panel | `glass` / `panel` | 22% white, 34px blur, 60% white edge | The everyday card, the sidebar, top pills |
| Hero | `glass-hero` / `hero` | 44% white, 38px blur, bright edge, shadow | The one thing to look at first |
| Group | `glass-group` / `group` | 34% white, thin edge, no blur | A group inside another glass (nav, a Workspace's Agents) |
| Field | `glass-field` / `field` | 70% white, 28px blur | Where the Owner types |
| Chip | `glass-chip` / `chip` | 28% white, solid white edge | A shortcut button on the hero glass |

A selected card (the Approval being looked at) is the exception: `bg-white/60` with a 2px ink border.

People who turn on "reduce transparency" in Windows get solid panels in place of glass.

## Mascots

[`<Mascot name size />`](src/mascots/Mascot.tsx) draws any of the eight characters from the character sheet: `stella`, `frank`, `shema`, `teta`, `ganza`, `mutoni`, `kagabo`, `helper`.

- `stella` (the orange peak in dark glasses) is the Chief of Staff and also the logo.
- From 60px wide up, the detailed drawing is used (ground shadow, rim light, shaded props). Below that, the simple drawing with solid-ink props. The switch is automatic.
- Sizes in use: 24 in chips, 34 for the logo, 38 in the roster, 40 to 44 in lists, 66 to 86 as the subject of a page.
- Do not recolour, crop, rotate or put a mascot in a circle. Do not stand in for an Agent with initials.
- Of the six moods on the character sheet (idle, thinking, working, waiting for you, blocked, done), three move in the desktop app: idle breathes, working bops, waiting for you hops. The rules are in the app's `ui/mascots/mascot.css`; this preview's mascots are still. Stella's eyes are hidden, so its mood is told by its body and glasses.

## Parts

| Part | File | What it is for |
|---|---|---|
| `Glass` | `components/Glass.tsx` | Any panel, at one of the five levels |
| `Button` | `components/Button.tsx` | `primary` (ink) is the one thing to do next; `outline` is the alternative. Sizes `sm` 32, `md` 40, `lg` 46 |
| `CountBadge` | `components/Badge.tsx` | A number in a circle. `signal` only for things waiting on the Owner |
| `AlertBadge` | `components/Badge.tsx` | The "!" on a row that is waiting on the Owner |
| `StatusDot` | `components/Badge.tsx` | An 8px dot in an Agent's or a status colour |
| `Tag` | `components/Badge.tsx` | A short label on a row: `ink`, `signal`, `quiet`, `ok`, `info` |
| `SectionLabel` | `components/Badge.tsx` | The small-caps line above a group |
| `Toggle` | `components/Controls.tsx` | An on/off switch. `md` (36 x 20) in a list of rules, `lg` (44 x 24) when the switch is the point of its card |
| `Segmented` | `components/Controls.tsx` | Two or three views of the same thing ("Today / Plan") |
| `PillTabs` | `components/Controls.tsx` | The sections of one page |
| `Meter` | `components/Progress.tsx` | Money spent against a Budget |
| `SegmentBar` | `components/Progress.tsx` | One segment per Task: ink when done, the Agent's colour when in progress |
| `Monitor`, `AgentCursor` | `components/Monitor.tsx` | The display that frames a live view: a thin dark bezel round a 16:9 screen, on a metal stand. The cursor's arrow takes the Agent's colour |
| `SampleScreen` | `components/SampleScreen.tsx` | The drawn stand-in for a real picture of an Agent's screen, used while the app runs on sample data |
| Icons | `components/icons.tsx` | Joyfillia's own set, 24 x 24, coloured by the text around them |
| `Mascot` | `mascots/Mascot.tsx` | An Agent's face |
| `Page`, `PageTitle`, `StatusPill` | `shell/Page.tsx` | The frame every screen sits in |
| `Sidebar`, `Backdrop`, `AppShell` | `shell/` | The window itself |

### Patterns

The window and the sidebar below are those of the six earlier screens, as the kit's code has them. Joyfillia's new screens use the window in four parts (the rail, the list, the work under one bar, the tool panel), described in [the design README](../README.md). Everything else on this page holds for both.

- **The window.** Dotted canvas with glows, a 284px sidebar on the left, the screen on the right, 12px all round.
- **The sidebar.** Logo and Company name; the five destinations in one group (the current one is an ink pill with a yellow icon tile); then one group per Workspace listing its Agents; spending and the Owner at the foot.
- **An Agent row.** Mascot, name and role on one line, what it is doing underneath. On the right: its coloured dot while working, a yellow "!" on a yellow-tinted row when it is waiting on the Owner, otherwise when it was last active.
- **A page.** Title in Outfit with one sentence under it saying what the page is for; on the right the status pill, always in the same place, with the yellow Approvals button.
- **A card.** Title in `text-title`; sections separated by one hairline; figures on the right in muted text.
- **Asking the Owner.** The request in bold, one line of facts under it, then the primary button on the left and the "look closer" button beside it.
- **Talking to Agents.** A white field at the bottom of the screen or panel, who you are talking to on the left, the send button (an ink circle with an up arrow) on the right.

## Behaviour and accessibility

- Text is near-black on light glass and never smaller than 10px. The live view is a picture of a screen, so the words inside it are not meant to be read; what the Agent is doing is always written in full beside it.
- Everything clickable is a real button or link and shows a 2px ink outline when reached by keyboard.
- Icon-only buttons carry a spoken label. Meters and Task bars announce their values. Mascots are skipped by screen readers when the name is written next to them.
- Colour is never the only signal: a row waiting on the Owner has the "!" and bold text as well as the yellow tint.
- The screens are drawn for a 1440 x 900 window. Lists and conversations scroll inside their panel. A screen stops shrinking at 736px tall (800 for Mission Control, 840 for the Agent workspace); in a shorter window the whole page scrolls instead of the panels being squeezed. The window does not go narrower than 1240px. A compact layout for small laptop screens has not been designed yet.

## Words

All interface wording lives in [`src/i18n/en`](src/i18n/en), one file per screen, so another language can be added by adding a folder. Sample names, messages and figures are data, in [`src/data/sample`](src/data/sample).

## Adding to the system

1. Look for an existing token or part first. Most new screens need none.
2. If a value is truly new, add a token to `tokens.css`, list it in `src/lib/cn.ts` if it is a size, radius, shadow or blur, and add a row here.
3. If a block appears on a second screen, move it into `src/components` and add a row to the Parts table.
4. Never write a hex colour, a Tailwind stock colour or a one-off shadow in a screen.

## Where the code departs from the drawings

These were decided while turning the drawings into code:

- **Card titles are 20px everywhere.** The drawings used 20, 21 and 22 on different screens.
- **Roster text is Figtree**, like everything else. A few rows in the drawings had fallen back to the system font.
- **When an Agent was last active** ("now", "2h") sits on the name line, so the line saying what it is doing keeps the full width and long sentences are not cut off.
- **Ganza's dot is deep amber**, not the orange left over from before the two characters swapped looks.
- **A dot takes its Agent's colour** everywhere, including the Room's member list.
