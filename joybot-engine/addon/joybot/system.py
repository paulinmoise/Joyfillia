"""The one seam for what differs between operating systems (stage 8, phase 3).

Every Windows-only part of the add-on is called through here, so a counterpart for another system is added
beside it in this file and no caller changes. The callers say what they want ("end this program and all it
started", "take this lock"); this file knows how each system does it.

The names below are fixed (stage 8's plan): the phases that follow build on them without reading the insides.

    current()                       "windows", "mac", "linux" or "other"
    is_windows(), is_mac()
    own_group_kwargs()              Popen arguments: the program leads a group of its own, so it can be ended whole
    end_tree(process, timeout_s, own_group=False)
                                    end a program started that way, and everything it started; `own_group=True`
                                    from a caller that started it with `own_group_kwargs()`
    hidden_window_kwargs()          run/Popen arguments: no console window flashes up
    try_lock(fd), unlock(fd)        a lock on an open file, across every process; False when it is held
    short_path(path)                a folder's short 8.3 form (Windows); None elsewhere or when it cannot be told
    open_read_only(path)            a file opened for reading only, never through a link, shared with every other program
                                    (on Windows read, write and delete by others stay allowed); the descriptor, or OSError
    final_path_of_file(handle)      where an open file really is, read from the handle; None when it cannot be told
    final_path_of_folder(folder)    where a folder really is, junction followed; None when it cannot be told
    final_path_by_name(path)        where a file or folder named by its path really is, links followed, read from a
                                    handle opened for its attributes only (Windows); None elsewhere or when untold
    long_name(path)                 a path that is there with its 8.3 short names written long (Windows); None
                                    elsewhere or when it cannot be told
    file_id(path)                   which file or folder a path is, links followed: (its volume, its number there)
    replace_durably(new, path)      put the file `new` in place of `path` and on the disk before it returns: a
                                    power cut leaves the old file or the new one, never none
    tcp_listeners(port)             (address, process) of every TCP listener on `port` (Windows)
    process_running(pid)            whether a process still runs (Windows)
    unprotect_for_user(blob, salt)  Windows' data protection undone for this user (the door's key, brief 254)

Every answer that says "I could not tell" is None or False, never a guess: a caller refuses or asks on it.

Named here for later briefs, not built (stage 8's phase 4, on a Mac): the starter script (`plan.py`'s `.cmd`),
commands with less permission (`low.py`), and the Vault's keychain (stage 5's `vault.py`, which is not made here).
The callers that still reach a system by themselves are listed in `tests/test_system.py` and in brief 168.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import signal
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any

# Windows' own numbers, so that they are the same on every computer a test runs on.
_CREATE_NEW_PROCESS_GROUP = 0x00000200
_CREATE_NO_WINDOW = 0x08000000


def _names() -> tuple[str, str]:
    """What Python reports: `os.name` and `sys.platform`. The one place that reads them."""
    return os.name, sys.platform


def current() -> str:
    """"windows", "mac", "linux", or "other" for anything this add-on has not been made for."""
    name, platform = _names()
    if name == "nt":
        return "windows"
    if platform == "darwin":
        return "mac"
    if platform.startswith("linux"):
        return "linux"
    return "other"


def is_windows() -> bool:
    return current() == "windows"


def replace_durably(new: str | os.PathLike, path: str | os.PathLike) -> None:
    """Put the file `new` (already flushed by its writer) in place of `path`, the move itself written to the disk
    before this returns. Windows: MoveFileExW with replace-existing and write-through. Elsewhere: `os.replace`, then
    the folder flushed, so the new name is on the disk too."""
    if is_windows():
        import ctypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.MoveFileExW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint32]
        if not kernel32.MoveFileExW(os.fspath(new), os.fspath(path), 0x1 | 0x8):  # REPLACE_EXISTING | WRITE_THROUGH
            error = ctypes.get_last_error()
            raise PermissionError(error, ctypes.FormatError(error), os.fspath(path)) if error in (5, 32) else ctypes.WinError(error)
        return
    os.replace(new, path)
    folder = os.open(os.path.dirname(os.path.abspath(os.fspath(path))) or ".", os.O_RDONLY)
    try:
        os.fsync(folder)
    finally:
        os.close(folder)


def is_mac() -> bool:
    return current() == "mac"


# ── programs started and ended ──────────────────────────────────────────────


def own_group_kwargs() -> dict[str, Any]:
    """Arguments for `subprocess.Popen` so that the program leads a process group (a session) of its own.
    `end_tree` ends only a program started with them."""
    if is_windows():
        return {"creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", _CREATE_NEW_PROCESS_GROUP)}
    return {"start_new_session": True}


def system_folder() -> str:
    """Windows's own program folder (`System32`), as Windows itself reports it (`GetSystemDirectoryW`), never read
    from `PATH`, the folder a process stands in, or an environment variable (brief 223)."""
    import ctypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetSystemDirectoryW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32]
    kernel32.GetSystemDirectoryW.restype = ctypes.c_uint32
    buffer = ctypes.create_unicode_buffer(32768)
    length = kernel32.GetSystemDirectoryW(buffer, len(buffer))
    if not length or length >= len(buffer):
        raise ctypes.WinError(ctypes.get_last_error())
    return buffer.value


def system_program(name: str) -> str:
    """The full path of one of Windows's own programs (`icacls.exe`): a bare name is looked up in the folder the
    process stands in before Windows's own folder, so a program planted there would run instead."""
    return os.path.join(system_folder(), name)


def icacls(*args: str) -> bool:
    """Windows's `icacls`, by its full path (`system_program`), with no window. True when it succeeded."""
    result = subprocess.run([system_program("icacls.exe"), *args], check=False, capture_output=True, text=True,
                            timeout=600, stdin=subprocess.DEVNULL, **hidden_window_kwargs())
    return result.returncode == 0


def hidden_window_kwargs() -> dict[str, Any]:
    """Arguments for `subprocess.run` or `Popen` so that no console window flashes up. Nothing elsewhere."""
    if is_windows():
        return {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", _CREATE_NO_WINDOW)}
    return {}


def end_tree(process: subprocess.Popen, timeout_s: float = 10.0, *, own_group: bool = False) -> None:
    """End `process` and everything it started, then `process` itself. On Windows a program is often a
    launcher whose children outlive it, so the tree is ended by name of the launcher (`taskkill /T`). Elsewhere
    the group the program leads is ended. A caller that started the program with `own_group_kwargs()` says so
    (`own_group=True`) and its group is ended even after the program itself has gone and been waited for, when
    only what it started still runs. Without that, the group is ended only while the program can be looked up
    and does lead its own. Never this program's own group. Nothing is raised: what cannot be ended is left to
    the caller to wait on."""
    try:
        if is_windows():
            killer = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "taskkill.exe")
            subprocess.run(
                [killer, "/T", "/F", "/PID", str(process.pid)],
                stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout_s, check=False,
            )
        elif hasattr(os, "killpg") and process.pid != os.getpgrp() and (own_group or os.getpgid(process.pid) == process.pid):
            os.killpg(process.pid, signal.SIGKILL)
    except (OSError, subprocess.TimeoutExpired):
        pass
    with contextlib.suppress(OSError):
        process.kill()


# ── a lock on an open file ──────────────────────────────────────────────────


def try_lock(fd: int) -> bool:
    """Take an exclusive lock on the open file `fd`, across every process, without waiting. False when it
    is held, when this computer cannot lock a file, or for any other reason it was not taken."""
    try:
        if is_windows():
            import msvcrt

            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except (OSError, ImportError):
        return False
    return True


def unlock(fd: int) -> None:
    """Let go of the lock `try_lock` took on `fd`."""
    if is_windows():
        import msvcrt

        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_UN)


# ── links, and removing a folder without following one ──────────────────────


def is_link(path: Any) -> bool:
    """A link, a junction or any other Windows reparse point at `path` itself (never what it leads to)."""
    try:
        about = os.lstat(path)
    except OSError:
        return False
    if stat.S_ISLNK(about.st_mode) or os.path.isjunction(path):
        return True
    return bool(getattr(about, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


def _by_handles() -> bool:
    """Whether this system removes a tree by directory handles that never follow a link (POSIX's `dir_fd`)."""
    return bool(getattr(shutil.rmtree, "avoids_symlink_attacks", False))


def remove_tree(path: Any) -> None:
    """Remove a folder and what is in it, never following a link: a link or a junction, at the root or anywhere inside,
    is unlinked, never walked into. A missing path is nothing to remove. Raises OSError when something cannot be removed
    or a folder changed while it was being removed.

    Where the system offers it (`shutil.rmtree.avoids_symlink_attacks`, POSIX) a root that is no link is removed by
    `shutil.rmtree`, which opens each folder by a handle that does not follow (`O_NOFOLLOW`, `dir_fd`) and removes each
    entry relative to it: a link planted at any moment is unlinked, never entered. It walks with a stack, not recursion.

    Elsewhere (Windows) the walk goes by paths, with a stack, and checks again as it goes: each folder is looked at
    before it is listed and after, and must be the same folder (`st_dev`, `st_ino`), not a link or junction, both times;
    each entry is looked at the moment before it is removed or entered, and a link or junction is unlinked, never
    entered; a read-only file is made writable and removed. The window left: a folder swapped for a junction after its
    second look and before an entry inside it is removed sends that one removal through the junction, to an entry of
    the same name in the folder it leads to."""
    path = Path(path)
    if is_link(path):
        _unlink_link(path)
    elif path.is_dir():
        if _by_handles():
            shutil.rmtree(path)
        else:
            _remove_by_paths(path)
    elif os.path.lexists(path):
        path.unlink()


def _unlink_link(path: Path) -> None:
    try:
        os.unlink(path)
    except (IsADirectoryError, PermissionError):
        os.rmdir(path)  # a junction


def _same_folder(path: Path, seen: os.stat_result) -> None:
    now = os.lstat(path)
    if is_link(path) or not stat.S_ISDIR(now.st_mode) or (now.st_dev, now.st_ino) != (seen.st_dev, seen.st_ino):
        raise OSError(f"{path} changed while it was being removed")


def _remove_by_paths(root: Path) -> None:
    stack = [(root, os.lstat(root))]
    while stack:
        folder, seen = stack[-1]
        _same_folder(folder, seen)
        with os.scandir(folder) as listing:
            names = [entry.name for entry in listing]
        _same_folder(folder, seen)
        entered = False
        for name in names:
            entry = folder / name
            about = os.lstat(entry)
            if is_link(entry):
                _unlink_link(entry)
            elif stat.S_ISDIR(about.st_mode):
                stack.append((entry, about))
                entered = True
                break
            else:
                try:
                    os.unlink(entry)
                except PermissionError:
                    if not is_windows():
                        raise
                    os.chmod(entry, stat.S_IWRITE | stat.S_IREAD)  # a read-only file
                    os.unlink(entry)
        if not entered:
            stack.pop()
            os.rmdir(folder)


# ── a file opened for reading, leaving it free to its owner ─────────────────


def open_read_only(path: str) -> int:
    """A descriptor for `path` opened for reading only, which never follows a link at its last name and never waits
    for a writer (a pipe is not waited on). On Windows the file is opened shared for reading, writing and deleting by
    every other program, so that the program that owns it can still save it, or replace it, while it is read; a link
    is opened as the link, never its target. Elsewhere the last time it was read is not changed (where the system
    lets the caller do that). Raises `OSError` as `os.open` does."""
    if is_windows():
        import ctypes
        import msvcrt
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        create = kernel.CreateFileW
        create.argtypes = [
            wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD,
            wintypes.HANDLE,
        ]
        create.restype = wintypes.HANDLE
        generic_read, share_all, open_existing = 0x80000000, 0x1 | 0x2 | 0x4, 3
        normal, open_reparse_point = 0x80, 0x00200000
        handle = create(str(path), generic_read, share_all, None, open_existing, normal | open_reparse_point, None)
        if handle is None or handle == wintypes.HANDLE(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            return msvcrt.open_osfhandle(handle, os.O_RDONLY)
        except OSError:
            kernel.CloseHandle.argtypes = [wintypes.HANDLE]
            kernel.CloseHandle(handle)
            raise
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_CLOEXEC", 0)
    try:
        return os.open(path, flags | getattr(os, "O_NOATIME", 0))
    except PermissionError:
        return os.open(path, flags)  # not the file's owner: the system refuses the flag


def held_by_another(path: str) -> bool:
    """Whether a program holds this file open, so that Windows would not let it be replaced. Never elsewhere, where an
    open file is replaced all the same."""
    if not is_windows():
        return False
    import _winapi

    try:
        _winapi.CloseHandle(_winapi.CreateFile(path, 0x80000000, 0, 0, 3, 0, 0))  # read, shared with nobody
    except OSError:
        return True
    return False


# ── where a path really is ──────────────────────────────────────────────────


def open_new(path: Any, mode: int = 0o644) -> int:
    """A new file at `path`, opened for writing, as a handle. Raises `FileExistsError` when anything is already there,
    a link (dangling or not) included: nothing there is ever followed, opened or replaced (brief 196). On POSIX the
    last part is not followed either (`O_NOFOLLOW`); on Windows `O_EXCL` refuses any name already taken, a link too.
    Files are written as bytes on each system (`O_BINARY` where it exists)."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        return os.open(path, flags, mode)
    except IsADirectoryError as error:
        raise FileExistsError(str(path)) from error


def short_path(path: str) -> str | None:
    """The short 8.3 form of a folder (`C:\\Users\\ALICES~1`) on Windows. None where there is no such thing,
    and when it cannot be told: a caller shows nothing then, never a guess."""
    if not is_windows():
        return None
    try:
        import ctypes

        buffer = ctypes.create_unicode_buffer(1024)
        length = ctypes.windll.kernel32.GetShortPathNameW(path, buffer, len(buffer))
    except (OSError, AttributeError, ValueError, ImportError):
        return None
    return buffer.value if 0 < length < len(buffer) else None


def plain_final(found: str) -> str:
    """A path as Windows' GetFinalPathNameByHandleW gives it, without its `\\\\?\\` prefix."""
    if found.startswith("\\\\?\\UNC\\"):
        return "\\\\" + found[8:]
    return found.removeprefix("\\\\?\\")


def _final_of_handle(handle: int) -> str | None:
    """Where an open Windows handle really is (GetFinalPathNameByHandleW), or None when it cannot be told."""
    try:
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        final = kernel.GetFinalPathNameByHandleW
        final.argtypes = [wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD]
        final.restype = wintypes.DWORD
        room = 32768
        written = ctypes.create_unicode_buffer(room)
        length = final(handle, written, room, 0)
    except (OSError, AttributeError, ValueError):
        return None
    return plain_final(written.value) if 0 < length < room else None


def final_path_of_file(handle: Any) -> str | None:
    """Where the open file `handle` (a file object) really is: on Windows, read from the handle itself.
    None elsewhere and whenever it cannot be told, which a caller treats as a refusal, never as "fine"."""
    if not is_windows():
        return None
    try:
        import msvcrt

        return _final_of_handle(msvcrt.get_osfhandle(handle.fileno()))
    except (OSError, ValueError, AttributeError, ImportError):
        return None


def final_path_of_folder(folder: Any) -> str | None:
    """Where the folder `folder` really is: on Windows, opened (a junction followed, the junction itself never
    opened) and read from its handle. None elsewhere, and when it cannot be opened or told."""
    if not is_windows():
        return None
    try:
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        create = kernel.CreateFileW
        create.argtypes = [
            wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD,
            wintypes.HANDLE,
        ]
        create.restype = wintypes.HANDLE
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        read_attributes, share_read_write, open_existing, backup_semantics = 0x80, 0x1 | 0x2, 3, 0x02000000
        handle = create(str(folder), read_attributes, share_read_write, None, open_existing, backup_semantics, None)
    except (OSError, AttributeError, ValueError, ImportError):
        return None
    if handle is None or handle == wintypes.HANDLE(-1).value:
        return None
    try:
        return _final_of_handle(handle)
    finally:
        kernel.CloseHandle(handle)


def final_path_by_name(path: Any) -> str | None:
    """Where the file or folder named `path` really is: on Windows opened for its attributes only (links and junctions
    followed, a folder too, its contents never read and nothing written, shared with every other program) and read
    from its handle: short names long, the letters as the disk keeps them, a `subst` drive as the drive it stands for,
    no prefix. None elsewhere, and whenever it cannot be opened or told. A caller never names a share here: opening
    one reaches another computer (the path module asks only of its own disk, brief 237a)."""
    if not is_windows():
        return None
    try:
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        create = kernel.CreateFileW
        create.argtypes = [
            wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD,
            wintypes.HANDLE,
        ]
        create.restype = wintypes.HANDLE
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        read_attributes, share_all, open_existing, backup_semantics = 0x80, 0x1 | 0x2 | 0x4, 3, 0x02000000
        handle = create(str(path), read_attributes, share_all, None, open_existing, backup_semantics, None)
    except (OSError, AttributeError, ValueError, ImportError):
        return None
    if handle is None or handle == wintypes.HANDLE(-1).value:
        return None
    try:
        return _final_of_handle(handle)
    finally:
        kernel.CloseHandle(handle)


def long_name(path: str) -> str | None:
    """`path`, which is there, with Windows's 8.3 short names written long (`KIGALI~1` is `Kigali Cakes`), by
    GetLongPathNameW: links are not followed. None elsewhere, and when it is not there or cannot be told."""
    if not is_windows():
        return None
    try:
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        get = kernel.GetLongPathNameW
        get.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD]
        get.restype = wintypes.DWORD
        room = 32768
        written = ctypes.create_unicode_buffer(room)
        length = get(str(path), written, room)
    except (OSError, AttributeError, ValueError, ImportError):
        return None
    return written.value if 0 < length < room else None


def file_id(path: Any) -> tuple[int, int] | None:
    """Which file or folder `path` is, links followed: (the volume it is on, its number there), as `os.stat` reads them
    (on Windows the volume's serial number and the file's index). Two paths with the same answer are one place. None
    when it is not there, cannot be asked, or the disk numbers nothing (0)."""
    try:
        found = os.stat(path)
    except (OSError, ValueError):
        return None
    return (found.st_dev, found.st_ino) if found.st_ino else None


def label_low_on(folder: Any, identity: tuple[int, int]) -> bool:
    """Windows' Low label, `(OI)(CI)` as `icacls /setintegritylevel (OI)(CI)low` puts it, on the folder at `folder`
    itself (review 295, finding 2). The folder is opened without following a link or junction at its place and held
    open, unshared for deleting, so it cannot be renamed or replaced while it is labelled; it is labelled only when what
    was opened is a folder, no link or junction, and of `identity` (as `file_id` gives it). What is already in it keeps
    its own label. False when refused, and on any other system."""
    if not is_windows():
        return False
    import ctypes
    from ctypes import wintypes as w

    class _Info(ctypes.Structure):  # BY_HANDLE_FILE_INFORMATION
        _fields_ = [("attributes", w.DWORD), ("created", w.FILETIME), ("accessed", w.FILETIME),
                    ("written", w.FILETIME), ("volume", w.DWORD), ("size_high", w.DWORD), ("size_low", w.DWORD),
                    ("links", w.DWORD), ("index_high", w.DWORD), ("index_low", w.DWORD)]

    class _Id(ctypes.Structure):  # FILE_ID_INFO: where Python's own `os.stat` takes `st_dev` and `st_ino` from
        _fields_ = [("volume", ctypes.c_ulonglong), ("file", ctypes.c_ubyte * 16)]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
    kernel32.CreateFileW.restype = w.HANDLE
    kernel32.GetFileInformationByHandle.argtypes = [w.HANDLE, ctypes.POINTER(_Info)]
    kernel32.GetFileInformationByHandleEx.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
    kernel32.CloseHandle.argtypes = [w.HANDLE]
    advapi32.ConvertStringSidToSidW.argtypes = [w.LPCWSTR, ctypes.POINTER(ctypes.c_void_p)]
    advapi32.InitializeAcl.argtypes = [ctypes.c_void_p, w.DWORD, w.DWORD]
    advapi32.AddMandatoryAce.argtypes = [ctypes.c_void_p, w.DWORD, w.DWORD, w.DWORD, ctypes.c_void_p]
    advapi32.SetSecurityInfo.argtypes = [w.HANDLE, ctypes.c_int, w.DWORD, ctypes.c_void_p, ctypes.c_void_p,
                                         ctypes.c_void_p, ctypes.c_void_p]
    # READ_CONTROL | WRITE_OWNER (a label needs it); shared for reading and writing, never for deleting: the folder
    # cannot be renamed or removed while held. OPEN_EXISTING; FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT.
    handle = kernel32.CreateFileW(str(folder), 0x00020000 | 0x00080000, 0x1 | 0x2, None, 3, 0x02000000 | 0x00200000, None)
    if handle in (None, w.HANDLE(-1).value):
        return False
    sid = ctypes.c_void_p()
    try:
        info = _Info()
        if not kernel32.GetFileInformationByHandle(handle, ctypes.byref(info)):
            return False
        if not info.attributes & 0x10 or info.attributes & 0x400:  # a folder, and no reparse point
            return False
        # The identity as `os.stat` gives it: FILE_ID_INFO (FileIdInfo, 18), else the volume and index above.
        found = _Id()
        if kernel32.GetFileInformationByHandleEx(handle, 18, ctypes.byref(found), ctypes.sizeof(found)):
            own = (found.volume, int.from_bytes(bytes(found.file), "little"))
        else:
            own = (info.volume, (info.index_high << 32) | info.index_low)
        if own != tuple(identity):
            return False
        if not advapi32.ConvertStringSidToSidW("S-1-16-4096", ctypes.byref(sid)):  # Low
            return False
        acl = ctypes.create_string_buffer(256)
        if not (advapi32.InitializeAcl(acl, 256, 2) and advapi32.AddMandatoryAce(acl, 2, 0x1 | 0x2, 0x1, sid)):  # OI|CI; no write up
            return False
        return advapi32.SetSecurityInfo(handle, 1, 0x10, None, None, None, acl) == 0  # a file; its label
    finally:
        if sid:
            kernel32.LocalFree(sid)
        kernel32.CloseHandle(handle)


# ── the door's key (brief 254): who listens on a port, whether a process runs, a protected file read ──


def tcp_listeners(port: int) -> list[tuple[str, int]]:
    """(address, process) of every TCP listener on `port`, IPv4 and IPv6, from Windows' tables (the door's
    key, brief 254). OSError when the table cannot be read."""
    import ctypes
    import socket
    from ctypes import wintypes as w

    class Row4(ctypes.Structure):
        _fields_ = [("state", w.DWORD), ("local_addr", w.DWORD), ("local_port", w.DWORD),
                    ("remote_addr", w.DWORD), ("remote_port", w.DWORD), ("pid", w.DWORD)]

    class Row6(ctypes.Structure):
        _fields_ = [("local_addr", ctypes.c_ubyte * 16), ("local_scope", w.DWORD), ("local_port", w.DWORD),
                    ("remote_addr", ctypes.c_ubyte * 16), ("remote_scope", w.DWORD), ("remote_port", w.DWORD),
                    ("state", w.DWORD), ("pid", w.DWORD)]

    iphlpapi = ctypes.WinDLL("iphlpapi")
    found: list[tuple[str, int]] = []
    for family, row_type in ((socket.AF_INET, Row4), (socket.AF_INET6, Row6)):
        size = w.DWORD(0)
        iphlpapi.GetExtendedTcpTable(None, ctypes.byref(size), False, family, 3, 0)  # TCP_TABLE_OWNER_PID_LISTENER
        table = ctypes.create_string_buffer(size.value + 4096)
        size = w.DWORD(len(table))
        if iphlpapi.GetExtendedTcpTable(table, ctypes.byref(size), False, family, 3, 0):
            raise OSError("the table of listeners could not be read")
        rows = ctypes.cast(ctypes.addressof(table) + ctypes.sizeof(w.DWORD), ctypes.POINTER(row_type))
        for i in range(w.DWORD.from_buffer(table).value):
            row = rows[i]
            if socket.ntohs(row.local_port & 0xFFFF) != port:
                continue
            if family == socket.AF_INET:
                address = socket.inet_ntop(family, int(row.local_addr).to_bytes(4, "little"))
            else:
                address = socket.inet_ntop(family, bytes(row.local_addr))
            found.append((address, int(row.pid)))
    return found


def process_running(pid: int) -> bool:
    """Whether process `pid` still runs (Windows); one this user may not open counts as running."""
    import ctypes
    from ctypes import wintypes as w

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = w.HANDLE
    kernel32.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    kernel32.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
    kernel32.CloseHandle.argtypes = [w.HANDLE]
    process = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not process:
        return ctypes.get_last_error() == 5
    try:
        code = w.DWORD()
        return bool(kernel32.GetExitCodeProcess(process, ctypes.byref(code))) and code.value == 259  # STILL_ACTIVE
    finally:
        kernel32.CloseHandle(process)


def unprotect_for_user(blob: bytes, salt: bytes) -> bytes:
    """Windows' data protection (`CryptUnprotectData`) undone for this user with `salt`; ValueError when it
    is not one. The copy Windows hands back is wiped before it is freed."""
    import ctypes
    from ctypes import wintypes as w

    class Blob(ctypes.Structure):
        _fields_ = [("cbData", w.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    crypt32.CryptUnprotectData.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.POINTER(Blob),
                                           ctypes.c_void_p, ctypes.c_void_p, w.DWORD, ctypes.POINTER(Blob)]
    crypt32.CryptUnprotectData.restype = w.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    given = ctypes.create_string_buffer(blob, len(blob))
    salted = ctypes.create_string_buffer(salt, len(salt))
    inward = Blob(len(blob), ctypes.cast(given, ctypes.POINTER(ctypes.c_char)))
    salt_blob = Blob(len(salt), ctypes.cast(salted, ctypes.POINTER(ctypes.c_char)))
    out = Blob()
    if not crypt32.CryptUnprotectData(ctypes.byref(inward), None, ctypes.byref(salt_blob), None, None, 0x1,
                                      ctypes.byref(out)):
        raise ValueError("not protected for this user with this salt")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        ctypes.memset(out.pbData, 0, out.cbData)
        kernel32.LocalFree(out.pbData)
