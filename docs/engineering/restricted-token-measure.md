# A command started with a restricted token: what still works (brief 256)

Measured on 27 November 2026 on the Owner's computer (Windows 11, account control off, the shell High), by the worker of brief 256. Brief 252, part 4, recommends starting every Agent's command with a restricted token. This page is slice 0 of that plan: what an Agent's ordinary work does under that token. It was a scratch copy of the launcher; no line of the add-on changed, and every scratch folder and process is gone.

## What was compared

- **Today**: the add-on's launcher as it is (`low.py`, `_low_token`): the user's token at Low, Administrators deny-only, privileges dropped.
- **Restricted**: the same token, plus restricting SIDs: Everyone, Users, Authenticated Users, RESTRICTED, and one random SID standing in for the data folder's own. That SID is also in the default access list. Grants to the SID: change on the Workspace, change on the Agent's Low home, read and run on a scratch copy of Joyfillia's copy of Git's shell.
- **Restricted + logon**: the same, plus the logon session's SID, tried as the smallest mend for the first failure.

Each probe ran the way the engine runs a command: `python -I low.py`, with the command in `JOYFILLIA_COMMAND_B64`, through Git's shell (`bash -c`) at Low. The probes were run a second time without the shell, with each tool started directly or through `cmd`, to tell the shell's failures from the tools' own.

**Where the folders stood.** The Workspace was inside the profile (`%TEMP%\s256\ws`), and the Low home was `%USERPROFILE%\AppData\LocalLow\s256-home`. The parent-folder test used `C:\s256-root\shut`, a folder shut like the profile (user, SYSTEM and Administrators only). The reads outside the profile used folders made at the root of C: and of D:. All were the worker's own, and all are removed.

## The result in one line

**Under the restricted token no Agent command runs.** Git's shell cannot start: 48 of 48 probes ended with 0xC0000142 (a DLL failed to start), with or without the logon SID. The grants that would let it start are the user, Administrators or SYSTEM in the restricting list. Each of those gives the hole back: with SYSTEM added the shell ran, and a stand-in renderer granted every right again.

## The table

"Direct" means the tool was started without Git's shell, under the restricted token. In "Today", each line was run through the shell and worked unless it says otherwise.

| # | Work | Today | Restricted, through the shell | Restricted, direct | The error | The smallest grant, and whether it gives the hole back |
|---|---|---|---|---|---|---|
| 0 | **Git's shell starts** | yes | **no** | — | `NtCreateDirectoryObject(\Sessions\…\msys-2.0…): 0xC0000022`. With the logon SID: `couldn't create signal pipe, Win32 error 5` | The logon SID mends the first error, not the second. The shell's runtime makes its own pipes for the user, Administrators and SYSTEM only. Measured: such a pipe's other end is refused (error 5) and opens only if the list also grants Everyone. The runtime is not our code. The only mends are the user, Administrators or SYSTEM in the restricting list. **Each gives the hole back**: run with SYSTEM, the shell started and the target granted every right |
| 1 | The add-on's Low tests (`test_low.py`, `test_low_wall.py`) | 86 passed, 2 failed | 60 passed, 28 failed | — | The 2 failures are the same under both: guard tests, this computer's Python. The 26 more: 14 are the shell (row 0): the whole command, and 13 walls of `test_low_wall.py` that get an empty answer at line 160. 7 are the data folder's check, which says "shut" when Low could read (review 257, change 1, confirmed). 1 is the tools store (row 4j). 1 is git in a repository from an elevated window: `Unable to read current working directory` (row 3). 3 more in `test_low_wall.py` were not traced one by one | `test_low_api.py` was not run: this Python lacks its web library, and the worktree was not activated |
| 2a–2e | Make, read, change, delete files and folders in the Workspace | yes | no (row 0) | yes | — | The Workspace grant is enough |
| 2f–2g | A long path (over 300 characters) | yes (shell); Python yes | no (row 0) | yes | — | — |
| 2h | A file in a folder the command made | yes | no (row 0) | yes | — | — |
| 3a–3f | git init, add, commit, status, log, diff | yes | no (row 0) | **no** | `failed to stat '…\s256': Permission denied`; `cannot lock ref 'HEAD'` | **Read-attributes, without inheritance, on every folder above the Workspace.** Measured on the shut folder: git and node then worked. It shows those folders' times and attributes, not their contents or names. In the profile those are the Owner's own folders, for example `%USERPROFILE%` and `AppData`. It gives no process back |
| 3c | git commit with the user's own name and mail | yes | no | **no** | `unable to auto-detect email address`: the user's git settings in the profile are refused (git also warns about `~/.config/git/ignore`) | Hand git the name and mail (environment), as review 257, change 6 says. Do not grant the Owner's settings file |
| 3c, 3g | git commit with the identity given; git clone of a local repository | yes | no | **no** | git starts the shell's `sh` inside itself: the same failure as row 0 | **None that keeps the restriction** (row 0) |
| 3h–3i | git clone and fetch over https | yes | no | no; **yes** with git's own TLS (`http.sslBackend=openssl`) | `schannel: AcquireCredentialsHandle failed: SEC_E_NO_CREDENTIALS` | No folder grant. Windows's own TLS refuses this token. Set git to its own TLS library. Windows's curl cannot change library (row 5) |
| 3j | A repository made from an elevated window, command started in it | yes (the launcher trusts it) | no | — | — | Unchanged |
| 3k | The same, entered with `cd` | `dubious ownership` | no | `dubious ownership` | Today's behaviour too: the launcher trusts only the folder the command starts in | Unchanged by the token |
| 4a | A Python script | yes | no (row 0) | yes | — | — |
| 4b–4d | `python -m venv`, `pip install`, import | yes | no | **no** | `Permission denied: …\tmp\tmpXXXX\pip-….whl`. This Python makes every temp folder with an access list of its own: SYSTEM, Administrators, owner rights. A restricted program cannot write in the temp folder it just made. Owner rights in the restricting list does not help (run) | **None that keeps the restriction.** The list is written by the tool, not inherited, so no folder grant reaches it. `venv --without-pip` works. pip, and anything that uses a temporary folder, does not |
| 4e, 4h | A Node script; a package's code | yes | no | **no**; yes with `--preserve-symlinks-main` | `EPERM: lstat '%USERPROFILE%\AppData'`: Node resolves every folder above the script | The read-attributes grant of row 3 |
| 4f–4g | `npm init -y`, `npm install` one small package | yes | no (row 0) | yes, over https (Node has its own TLS) | — | — |
| 4i | A tool installed for this user only (the package tool in `%USERPROFILE%\.local\bin`) | yes | no | **no** | `Access is denied` | Read and run on that tool's folder. Every per-user tool needs its own grant, and the Owner's profile path holds a dozen such folders. It gives no process back, but each folder becomes readable |
| 4j | The set-up's tools store (the engine's tools folder under the user's local app data: Python, Node, the search tool) | **refused at Low already** (`Access is denied`) | no | no (not even listed) | That store is shut to Low today. The engine's own tools store in the data folder is what the tests use (test 1009): refused under the restricted token | Read and run on the store, its secret names excepted (review 257, change 6). It gives no process back |
| 5a–5b | curl to the worker's own listener | 200 | no (row 0) | 200 | — | — |
| 5c–5d | curl to a public https address | 200 | no | **no** (Windows's curl and git's curl) | `SEC_E_NO_CREDENTIALS` (as 3h) | No folder grant. Python and Node over https worked (200) |
| 6a–6k | ls, cat, grep, a pipe, a redirect, `&&`, a here-document, a variable to a child, a temp file, `which`/`where` | yes | no (row 0) | yes in `cmd` and PowerShell (dir, type, findstr, a pipe, a redirect, `&&`, a variable, where, PowerShell) | — | — |
| 7a | Read a scratch file in the profile | read | refused | **refused** | `Permission denied` | Must fail: it does |
| 7b | List the profile | 211 entries | refused | **refused** | `Access is denied` | Must fail: it does |
| 7c–7d | Open a Low process of the same user (a stand-in renderer), end it | every right; ended | refused | **refused**: no right; end refused, error 5 | — | Must fail: it does |
| 9a–9b | A file in a folder at the root of C: and of D: (another disk) | read; write refused (label) | no (row 0) | **read**; write refused | — | **Not covered**: Users and Authenticated Users are granted there by Windows's default, and both are in the restricting list |
| 9c | The profile's scratch file through the computer's own share (`\\127.0.0.1\C$`) | refused | no | refused | `Permission denied` | Covered here. The only shares on this computer are Windows's own admin shares |
| 8 | Start time, 20 starts, middle value (`cmd /c exit 0` through each launcher) | 153 ms | 164 ms | — | With the logon SID: 182 ms | About 11 ms more per command |

## What an Agent loses

1. Everything run through Git's shell, which is every command today. Also git's own commit and local clone, and pip, which cannot use its own temp folder. No grant mends these without giving the renderer back.
2. With the shell replaced, git, Node and every per-user tool still need grants: read-attributes on each folder above a Workspace in the profile, read and run on each tool's folder and the tools store, the git identity handed in, and git set to its own TLS. Windows's curl over https has no mend.
3. What it keeps: files in the Workspace, Python scripts, npm, loopback, cmd and PowerShell work, start times.

## What "cannot read your files" does and does not cover

- **Covered** (run): the profile. Its files, its listing, the profile through the computer's own share, and every process of the user's that does not grant one of the listed groups (the renderer, the GPU process, a stand-in target).
- **Not covered** (run): every folder outside the profile that Windows grants to Users or Authenticated Users. That means folders at a drive's root, other disks (D: grants Authenticated Users "change" at its root), Program Files and the system's folders. They stay readable; writing there is stopped by the Low label, as today.
- **Not measured**: the user's half of the registry, saved sign-ins, the clipboard, a disk without access lists (review 257, T1, T3, T7).
