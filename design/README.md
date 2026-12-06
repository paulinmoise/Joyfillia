# Joyfillia: the design

How Joyfillia looks, and the rules that keep every screen looking like it belongs.

| What | Where |
|---|---|
| The design system, explained: principles, colour, type, glass, the characters, the parts | [kit/DESIGN.md](kit/DESIGN.md) |
| The design kit: the design system and the first six screens as real code, on sample data | [kit/](kit/) |
| Every colour, size, radius, shadow and glass level | [kit/src/styles/tokens.css](kit/src/styles/tokens.css) |
| The eight characters | [kit/src/mascots/](kit/src/mascots/) |
| The same tokens and characters as the running app uses them | `apps/desktop/src/plugins/joybot/ui/` |

## The look in a few lines

- **Glass floats on warm paper.** A dotted cream paper with soft glows; panels are frosted glass.
- **Yellow means "this needs the Owner"**, and nothing else.
- **One hero on each screen:** the brightest glass marks the single thing to look at first.
- **Agents are characters.** Each of the eight has a look and a colour of its own. Stella, the Chief of Staff, is also the logo.
- **Plain words**, from the [glossary](../docs/GLOSSARY.md).

## The six approved screens

Mission Control, an Agent's workspace, a Room, Approvals, the Brain and Settings. All were drawn for a 1440 x 900 window.

- **As code:** start the kit (`pnpm install`, then `pnpm dev` in `kit/`) and open the addresses in [kit/README.md](kit/README.md). The kit runs on sample data and says so.
- **As drawings:** in the Owner's design file. Their pictures belong in [screens/](screens/). They are not there yet: the design app was closed when this folder was made.

The six screens are the staff side of the app. On their drawings the app's name still reads as it did when they were drawn; in the app it is Joyfillia.

## The new screens

Joyfillia's direction changed its layout, so its screens are drawn new, in the same design system. The window has four parts, left to right:

1. **The rail.** Home at the top, then one round tile for each Workspace. A yellow "!" on a tile means something there needs the Owner; a green dot means an Agent is at work there.
2. **The list.** For a Workspace: its name, what it spent today, its places (Roadmap, Missions, Brain), then sections that fold: Sessions, Rooms and the JoyBot staff. For Home: the Company's places and the whole staff.
3. **The work.** One bar at the top with the title, the tools, the search and the Inbox. Under it a conversation with no bubbles: every line starts with a face and a name.
4. **The tool panel**, on the right, for the open tool: preview, files, terminal, Brain or a plugin.

The Owner sits at the bottom left, across the rail and the list.

| Screen | Picture | State |
|---|---|---|
| A Session with its preview | [screens/JF-01-session-preview.png](screens/JF-01-session-preview.png) | Approved on 19 November 2026 |
| A team at work, with the terminal | [screens/JF-02-team-terminal.png](screens/JF-02-team-terminal.png) | Approved on 19 November 2026 |
| The Roadmap | [screens/JF-03-roadmap.png](screens/JF-03-roadmap.png) | Approved on 19 November 2026 |
| Home | [screens/JF-04-home.png](screens/JF-04-home.png) | Approved on 19 November 2026 |
| New Workspace, a dialog over Home | [screens/JF-05-new-workspace.png](screens/JF-05-new-workspace.png) | Approved on 19 November 2026 |
| A Session with the files panel | [screens/JF-06-session-files.png](screens/JF-06-session-files.png) | Approved on 19 November 2026 |
| A new Session, before the first message | [screens/JF-07-new-session.png](screens/JF-07-new-session.png) | Approved on 19 November 2026 |
| Quick actions, a box over any screen (Ctrl K) | [screens/JF-08-quick-actions.png](screens/JF-08-quick-actions.png) | Approved on 19 November 2026 |
| The layout for a small laptop, 1280 x 720 | [screens/JF-09-small-laptop.png](screens/JF-09-small-laptop.png) | Approved on 19 November 2026 |
| Save and share, in the Files tool | [screens/JF-11-save-and-share.png](screens/JF-11-save-and-share.png) | Approved on 21 November 2026 |
| Split this into workers, a dialog over a Session | [screens/JF-12-set-up-a-team.png](screens/JF-12-set-up-a-team.png) | Approved on 21 November 2026 |
| The Brain as notes | [screens/JF-13-brain-notes.png](screens/JF-13-brain-notes.png) | Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage |
| The Brain as a map | [screens/JF-14-brain-map.png](screens/JF-14-brain-map.png) | Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage |
| The Library | [screens/JF-15-library.png](screens/JF-15-library.png) | Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage |
| A guided Session, before it starts | [screens/JF-16-guided-session.png](screens/JF-16-guided-session.png) | Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage |
| The Inbox | [screens/JF-17-inbox.png](screens/JF-17-inbox.png) | Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage |
| Connected apps | [screens/JF-18-connected-apps.png](screens/JF-18-connected-apps.png) | Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage |
| One app's permissions | [screens/JF-19-app-permissions.png](screens/JF-19-app-permissions.png) | Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage |
| The Vault | [screens/JF-20-vault.png](screens/JF-20-vault.png) | Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage |
| Loops | [screens/JF-21-loops.png](screens/JF-21-loops.png) | Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage |
| What this plugin may reach (the install sheet) | [screens/JF-22-plugin-may-reach.png](screens/JF-22-plugin-may-reach.png) | Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage |
| New plugin | [screens/JF-23-new-plugin.png](screens/JF-23-new-plugin.png) | Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage |
| The preview board | [screens/JF-24-preview-board.png](screens/JF-24-preview-board.png) | Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage |
| Comments on a page | [screens/JF-25-comments-on-a-page.png](screens/JF-25-comments-on-a-page.png) | Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage |
| Your account | [screens/JF-26-your-account.png](screens/JF-26-your-account.png) | Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage |
| Get Pro | [screens/JF-27-get-pro.png](screens/JF-27-get-pro.png) | Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage |
| Share to the web | [screens/JF-28-share-to-the-web.png](screens/JF-28-share-to-the-web.png); when the key check finds something: [screens/JF-28-share-to-the-web-b.png](screens/JF-28-share-to-the-web-b.png) | Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage |
| The store, in the Library | [screens/JF-29-store.png](screens/JF-29-store.png) | Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage |
| The website: home and prices | [screens/JF-30-website.png](screens/JF-30-website.png); prices: [screens/JF-30-website-b.png](screens/JF-30-website-b.png) | Recorded on 23 November 2026 under the Owner's ruling of that day; shown to him at the end of the stage |
| Answer an Approval, a window of Joyfillia's own over any screen | [screens/JF-31-answer-an-approval.png](screens/JF-31-answer-an-approval.png) | Approved on 30 November 2026 |
| A conversation you can only read, started in the home folder | [screens/JF-32-a-conversation-you-can-only-read.png](screens/JF-32-a-conversation-you-can-only-read.png) | Approved on 30 November 2026 |
| Confirm a freer level, in Joyfillia's own window (JF-31's window with other words) | [screens/JF-33-confirm-a-freer-level.png](screens/JF-33-confirm-a-freer-level.png) | Approved on 7 December 2026. The picture is a render of the window alone from the drawing's own values; the Paper artboard is the source |

In a window too narrow for the full layout the list folds away and the rail stays; nothing is made smaller.

A tool panel is shown only when it has something to show. A new Session has none, and the conversation takes the whole width.

A picture is committed when its screen is approved.

The names on the drawings were changed on 19 November 2026, when the app became Joyfillia and its staff JoyBot, with the Owner's yes. Nothing else on them was changed. The six earlier screens and the character sheet in the design file were changed in the same way.

## Not designed yet

- The rest of the hands-on side: files, plugins, setting up a Workspace. Stage 1's design names the ones it needs.
- A Mission's page, the Missions card and the "New Mission" dialog follow no drawing. They were given Mission Control's look in code, and the Owner has not said yes to them.
- The first run and Settings in the four-part window: they open as they are until their own stage.

## Rules for a new screen

1. Look for an existing token or part first. Most new screens need none.
2. Never write a colour, a size or a shadow that is not a token.
3. Every character faces the front. The drawings are flat: nothing turns, spins or tilts in depth.
4. Change the tokens in the kit and in the app together.
