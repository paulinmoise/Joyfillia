# The beta's notes

What a person who tries the beta is told before they start. Each line is here because the Owner ruled that the beta says it (the [ledger](../decisions/ledger.md), 30 November 2026). A line leaves this page only when the thing it names is closed on `main` and seen on the real app. The words on a screen are decided separately: nothing here is shown in the app until the Owner has seen it drawn.

## What the beta is

- For Windows 11, on your own computer. Nothing of yours is kept on a server of Joyfillia's.
- A trial. Keep a copy of any folder you let an Agent work in.

## What Joyfillia stops, and what it does not yet stop

- **An Agent's commands run at Windows' Low level.** A command an Agent runs cannot write outside its Workspace's folder and cannot touch Joyfillia's own folder.
- **Not yet stopped:** such a command can still reach Joyfillia's window, read what is in it, act in it as you would, and stop the app. (Decision 15, in the words of 27 November 2026.)
- **`gh`, the program that signs in to the online copy of a folder, keeps its sign-in where a command at Low can read it.** If you have signed in with `gh` on this computer, an Agent's command can use that sign-in. Closing it means Joyfillia keeping the sign-in itself; that comes after the beta. (Decision 20.)
- **"Asks first" asks before a command that looks risky, not before every command.** A command that makes or removes one empty folder runs without a question; a command that deletes a folder with what is in it brings one. (Found on 30 November; the chip's words are the Owner's to change. [Known issues](../process/known-issues.md).)
- **Save, and the history Joyfillia keeps, refuse a folder whose own git settings could start a program.** That also refuses some ordinary set-ups when they are set inside the folder: hooks kept in the folder, large-file filters, a signing program, a sign-in helper, an ssh command. Settings for your whole computer are not looked at. (Brief 279.)
- **Not yet stopped:** an Agent's command that is still running while you save can change those settings in that moment and get past the check. (Review 286.)
- **Save and share reaches an online copy only over `https` or `ssh`.** An online copy that is a folder, a drive, a shared drive, or an address that starts with `http:`, `git:` or `file:` is refused. (Decision 18; brief 277, not yet on `main`.)
- **A message an Agent sends to a chat you connected goes without a question.** (Decision 9: the question is built after the beta's list.)

## What is switched off for the beta

- The engine's own Settings screen, and the four things only it could do: saving the language there, the engine's update, the engine's restart, the install link for a connected app. (Decisions 19 and 22; the brief that hides the screen is still to build.)
- A terminal in the Tool panel. (Decision 13.)

## Still to write before the beta goes out

- How to install, how to remove, and where the data folder is.
- How to send a fault back.
