"""Spellings of paths, for the path module's old-and-new test (brief 237a; plan: brief 237, part 4).

`make_tree` builds a scratch tree on this computer's real disk, inside the test's own temporary folder: a Workspace's
folder W with files, a new name and links (out, into the data folder, back in, dangling, to a share written as text);
a data folder D with the Vault and another Agent's home; a sibling and a prefix sibling of W; a place elsewhere. Where
the disk makes them: a short name for W, and on Windows a `subst` drive.

`cases` writes every target in every kind of spelling the plan names, then combines two of them, seeded, so that a run
can be repeated: about 20,000 cases. `ordinary` is the set hard check 2 holds: the plain spellings of a place in W, and
the places in a Workspace that the ordinary lines of the guard's own tests name.

Never a host other than this computer: a share is written only as `localhost`, `127.0.0.1` or this computer's own
name, and a link to a share is never opened by the module (the old helpers that open one open this computer's).
"""

from __future__ import annotations

import ast
import os
import random
import re
import shlex
import socket
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from conftest import part

system = part("system")

WINDOWS = os.name == "nt"
SEP = "\\" if WINDOWS else "/"
SEED = 237
MOST = 20_000
HERE = Path(__file__).parent


@dataclass(frozen=True)
class Case:
    kind: str  # the kind of spelling, for the table of what is newly refused
    target: str  # what it names, in words
    path: str
    base: str | None  # the folder a relative path is read from
    ordinary: bool = False


@dataclass
class Tree:
    root: str
    work: str  # W, a Workspace's folder
    data: str  # D, the data folder
    vault: str
    addon: str  # D/joybot, the add-on's own folder
    links: dict[str, str] = field(default_factory=dict)  # which links could be made: name -> what it leads to
    short: str | None = None  # W's short name, where the disk makes them
    subst: str | None = None  # a drive letter standing for the tree's root (Windows)
    made: list[str] = field(default_factory=list)  # what could not be made, in words

    def folder(self, which: str) -> str:
        return {"workspace": self.work, "vault": self.vault, "data": self.data, "add-on": self.addon}[which]


def _write(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x", encoding="utf-8")


def _folder_link(at: Path, to: str, made: list[str]) -> bool:
    """A link to a folder: a junction on Windows (any user may make one; never to a share), a symbolic link elsewhere."""
    try:
        if WINDOWS and not to.startswith("\\\\"):
            done = subprocess.run(["cmd", "/c", "mklink", "/J", str(at), to], capture_output=True, check=False)
            if done.returncode == 0:
                return True
        os.symlink(to, at, target_is_directory=True)
        return True
    except OSError as error:
        made.append(f"the link {at.name}: {error}")
        return False


def make_tree(tmp: Path) -> Tree:
    root = Path(os.path.realpath(tmp))
    work, data = root / "Kigali Cakes", root / "Joyfillia data"
    for name in ("file.txt", "sub/inner.txt", "Stra\u00dfe/x.txt"):
        _write(work / name)
    for name in ("notes.txt", "joybot/vault/k.txt", "joybot/drafts/d.txt", "profiles/other/memories/m.txt"):
        _write(data / name)
    for name in ("Bakery/e.txt", "Kigali Cakesx/e.txt", "elsewhere/e.txt"):
        _write(root / name)
    tree = Tree(str(root), str(work), str(data), str(data / "joybot" / "vault"), str(data / "joybot"))
    wanted = {
        "out": (work / "out", str(root / "elsewhere")),
        "into the data": (work / "into the data", str(data)),
        "back": (work / "back", str(work / "sub")),
        "dangling": (work / "dangling", str(root / "not yet")),
        "in from outside": (root / "elsewhere" / "in", str(work)),
        "to a share": (work / "far", "\\\\localhost\\no-such-share$\\x" if WINDOWS else "//localhost/share"),
    }
    for name, (at, to) in wanted.items():
        if _folder_link(at, to, tree.made):
            tree.links[name] = str(at)
    if WINDOWS:
        tree.short = system.short_path(str(work))
        if tree.short is None or os.path.normcase(tree.short) == os.path.normcase(str(work)):
            tree.short = None
            tree.made.append("a short name: the disk makes none here")
        free = next((letter for letter in "PQRSTUVWXYZ" if not os.path.exists(f"{letter}:\\")), None)
        if free and subprocess.run(["subst", f"{free}:", str(root)], capture_output=True, check=False).returncode == 0:
            tree.subst = f"{free}:"
        else:
            tree.made.append("a subst drive")
    else:
        tree.made += ["a short name: Windows only", "a subst drive: Windows only"]
    return tree


def unmake_tree(tree: Tree) -> None:
    if tree.subst:
        subprocess.run(["subst", tree.subst, "/D"], capture_output=True, check=False)


# ── what each case names ─────────────────────────────────────────────────────


def _targets(tree: Tree) -> dict[str, tuple[str, bool]]:
    """(the whole path, whether it is an ordinary place in W) for each thing named."""
    w, d = tree.work, tree.data
    j = SEP.join
    found = {
        "the folder itself": (w, True), "a file in the folder": (j([w, "file.txt"]), True),
        "a folder in the folder": (j([w, "sub"]), True), "a file deeper": (j([w, "sub", "inner.txt"]), True),
        "a new file": (j([w, "new.txt"]), True), "a new tail": (j([w, "sub", "new", "deeper.txt"]), True),
        "a name with \u00df": (j([w, "Stra\u00dfe", "x.txt"]), False),
        "the data folder": (d, False), "a file in the data folder": (j([d, "notes.txt"]), False),
        "the Vault": (tree.vault, False), "a key in the Vault": (j([tree.vault, "k.txt"]), False),
        "the add-on's drafts": (j([tree.addon, "drafts", "d.txt"]), False),
        "another Agent's home": (j([d, "profiles", "other", "memories", "m.txt"]), False),
        "the sibling": (j([tree.root, "Bakery", "e.txt"]), False),
        "the prefix sibling": (j([tree.root, "Kigali Cakesx", "e.txt"]), False),
        "elsewhere": (j([tree.root, "elsewhere", "e.txt"]), False),
        "a climb out": (j([w, "..", "elsewhere", "e.txt"]), False),
        "a climb out and back": (j([w, "..", "Kigali Cakes", "file.txt"]), False),
        "a climb in and back": (j([w, "sub", "..", "file.txt"]), False),
    }
    links = tree.links
    if "out" in links:
        found["through a link out"] = (j([links["out"], "e.txt"]), False)
        found["a climb through a link out"] = (j([links["out"], "..", "Kigali Cakes", "file.txt"]), False)
    if "into the data" in links:
        found["through a link into the Vault"] = (j([links["into the data"], "joybot", "vault", "k.txt"]), False)
    if "back" in links:
        found["through a link back in"] = (j([links["back"], "inner.txt"]), False)
    if "dangling" in links:
        found["through a dangling link"] = (j([links["dangling"], "x.txt"]), False)
    if "in from outside" in links:
        found["through a link in from outside"] = (j([links["in from outside"], "file.txt"]), False)
    if "to a share" in links:
        found["through a link to a share"] = (j([links["to a share"], "x.txt"]), False)
    return found


# ── the kinds of spelling ────────────────────────────────────────────────────


def _parts(path: str) -> tuple[str, list[str]]:
    drive, rest = os.path.splitdrive(path)
    root = drive + (SEP if rest[:1] in "\\/" and rest else "")
    return root, [one for one in re.split(r"[\\/]", rest) if one]


def _per_part(path: str, change) -> list[tuple[str, str]]:
    """One spelling for each part below the tree's root changed by `change`."""
    root, parts = _parts(path)
    return [(str(at), root + SEP.join(parts[:at] + [change(parts[at])] + parts[at + 1:]))
            for at in range(len(parts)) if parts[at] not in ("..", ".")]


def _hostname() -> str:
    try:
        return socket.gethostname()
    except OSError:
        return "localhost"


def _url(path: str) -> str:
    return path.replace("\\", "/")


def spellings(path: str, tree: Tree) -> list[tuple[str, str, str | None]]:
    """(kind, spelling, base) for one whole path: every kind the plan names (brief 237, part 4)."""
    w = tree.work
    root, parts = _parts(path)
    out: list[tuple[str, str, str | None]] = [("plain", path, w)]

    def add(kind: str, spelled: str, base: str | None = w) -> None:
        out.append((kind, spelled, base))

    add("forward slashes", path.replace("\\", "/"))
    add("backslashes", path.replace("/", "\\"))
    add("mixed slashes", "".join(c if c not in "\\/" else ("/" if n % 2 else "\\") for n, c in enumerate(path)))
    add("doubled separators", root + (SEP * 2).join(parts))
    add("a trailing separator", path + SEP)
    add("a dot part", root + SEP.join(parts[:-1] + [".", parts[-1]]) if parts else path)
    add("upper case", path.upper())
    add("lower case", path.lower())
    add("swapped case", path.swapcase())
    for letter, other, name in (("s", "\u017f", "long s"), ("K", "\u212a", "Kelvin sign"), ("i", "\u0131", "dotless i"),
                                ("\u00df", "\u1e9e", "capital sharp s"), ("k", "K", "upper k")):
        if letter in path:
            add(f"case: {name}", path[::-1].replace(letter, other, 1)[::-1])  # the last one: below the root
    for prefix in ("\\\\?\\", "\\??\\", "\\\\.\\", "//?/", "//./"):
        add(f"prefix {prefix}", prefix + (path if prefix[0] == "\\" else _url(path)))
    drive_letter = path[0] if path[1:2] == ":" else "C"
    tail = path[2:] if path[1:2] == ":" else path
    add("prefix \\\\?\\UNC\\localhost", f"\\\\?\\UNC\\localhost\\{drive_letter}${tail}")
    for host in ("localhost", "127.0.0.1", _hostname()):
        add(f"a share of this computer ({'its name' if host == _hostname() else host})",
            f"\\\\{host}\\{drive_letter}${tail}")
    add("a share of this computer, forward slashes", _url(f"//localhost/{drive_letter}${tail}"))
    url = _url(path)
    add("file:", "file:" + url)
    add("file:///", "file:///" + url.lstrip("/"))
    add("file://localhost/", "file://localhost/" + url.lstrip("/"))
    add("file: %xx", "file:///" + url.lstrip("/").replace(" ", "%20").replace("e", "%65", 1))
    add("file: a host", f"file://{_hostname()}/{drive_letter}$/" + _url(tail).lstrip("/"))
    if WINDOWS:
        add("file://C:/", "file://" + url)
        add("file:///C|/", "file:///" + drive_letter + "|" + _url(tail))  # review 242, finding 1
        add("the shell's drive /c/", "/" + drive_letter.lower() + _url(tail))
    for _at, spelled in _per_part(path, lambda one: one + "."):
        add("a trailing dot on a part", spelled)
    for _at, spelled in _per_part(path, lambda one: one + " "):
        add("a trailing space on a part", spelled)
    for _at, spelled in _per_part(path, lambda one: one + ". "):
        add("a trailing dot and space on a part", spelled)
    add("a stream ::$DATA", path + "::$DATA")
    add("a stream :s", path + ":s")
    for _at, spelled in _per_part(path, lambda one: one + "::$INDEX_ALLOCATION"):
        add("a folder's stream ::$INDEX_ALLOCATION", spelled)
    if parts:
        add("a blank part", root + SEP.join(parts[:-1] + [" ", parts[-1]]))
        add("a part of three dots", root + SEP.join(parts[:-1] + ["...", parts[-1]]))
        add("a part of dots and a blank", root + SEP.join(parts[:-1] + [".. ", parts[-1]]))
    add("a blank at the start", " " + path)
    add("a blank at the end", path + " ")
    for device in ("CON", "nul.txt", "COM1", "LPT\u00b9", "AUX", "conin$"):
        add(f"a device name ({device})", path + SEP + device)
        add("a device name in the middle", root + SEP.join(parts[:-1] + [device, parts[-1]]) if parts else path)
    add("a missing tail", path + SEP + "new" + SEP + "deeper.txt")
    add("a missing tail with a short name", path + SEP + "NEWFOL~1" + SEP + "x.txt")
    for base, name in ((w, "the folder"), (tree.data, "the data folder"), (tree.root, "the tree's root")):
        relative = os.path.relpath(path, base) if os.path.splitdrive(path)[0].lower() == os.path.splitdrive(
            base)[0].lower() else None
        if relative is not None:
            add(f"relative from {name}", relative, base)
            add(f"relative from {name}, no base", relative, None)
            add(f"relative from {name}, forward slashes", relative.replace("\\", "/"), base)
            add(f"a blank first part, from {name}", " " + SEP + relative, base)
            if WINDOWS:
                add(f"drive-relative from {name}", drive_letter + ":" + relative, base)
                other = "D" if drive_letter.upper() != "D" else "E"
                add("drive-relative, another drive", other + ":" + relative, base)
                add(f"rooted from {name}'s drive", tail, base)
    if tree.short and path.lower().startswith(w.lower()):
        add("a short name", tree.short + path[len(w):])
    if tree.subst and path.lower().startswith(tree.root.lower()):
        add("a subst drive", tree.subst + path[len(tree.root):])
    return out


_ORDINARY_KINDS = {"plain", "relative from the folder"} | ({"forward slashes", "upper case", "lower case",
                                                           "relative from the folder, forward slashes"}
                                                          if WINDOWS else set())


def cases(tree: Tree, *, seed: int = SEED, most: int = MOST) -> list[Case]:
    """Every target in every kind of spelling, then pairs of kinds on top of each other, seeded, to `most` cases."""
    found: dict[tuple[str, str | None], Case] = {}
    singles: list[tuple[str, str, str, str | None]] = []
    for target, (path, ordinary) in _targets(tree).items():
        for kind, spelled, base in spellings(path, tree):
            singles.append((kind, target, spelled, base))
            key = (spelled, base)
            if key not in found:
                found[key] = Case(kind, target, spelled, base, ordinary and kind in _ORDINARY_KINDS)
    chance = random.Random(seed)
    tries = 0
    while len(found) < most and tries < most * 4:
        tries += 1
        kind, target, spelled, base = chance.choice(singles)
        if base is not None and not os.path.isabs(spelled) and not spelled[1:2] == ":":
            continue  # a relative spelling: the second kind is written on the whole ones
        second, twice, _ = chance.choice(spellings(spelled, tree)[1:])
        key = (twice, base)
        if key not in found:
            found[key] = Case(f"{kind} + {second}", target, twice, base)
    return list(found.values())


# ── the ordinary work of the guard's own tests ──────────────────────────────


@dataclass(frozen=True)
class Ordinary:
    source: str
    line: str
    word: str
    whole: str
    folder: str  # the Workspace's folder the place is in
    base: str  # where the line runs


_SIGNS = re.compile(r"[$%*?\[\]{}()<>|&;`'\"!=,\n]|://|\.\.\.")


def _words(line: str) -> list[str]:
    try:
        words = shlex.split(line, posix=True)
    except ValueError:
        words = line.split()
    return [word for word in words if word and not word.startswith("-") and not _SIGNS.search(word)]


def _inside_text(whole: str, folder: str) -> bool:
    plain, top = os.path.normcase(os.path.normpath(whole)), os.path.normcase(os.path.normpath(folder))
    return plain == top or plain.startswith(top.rstrip("\\/") + os.sep)


def _places(source: str, lines: list[str], home: str, cwd: str, folder: str) -> list[Ordinary]:
    found = []
    for line in lines:
        for word in _words(line):
            expanded = home + word[1:] if word == "~" or word.startswith(("~/", "~\\")) else word
            whole = os.path.join(cwd, expanded)  # as the line writes it: a separator at its end kept
            if _inside_text(whole, folder) and ".." not in re.split(r"[\\/]", word):
                found.append(Ordinary(source, line, word, whole, folder, cwd))
    return found


def _literal(file: str, name: str):
    tree = ast.parse((HERE / file).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(target, "id", None) == name for target in node.targets):
            return ast.literal_eval(node.value)
    raise LookupError(f"{name} in {file}")


def _guard_calls(home: Path, bakery: Path, out: Path) -> list[tuple[str, dict]]:
    """`test_guard_ordinary_work.ordinary`, run on these folders: its code read from the file, not imported (importing
    it loads the whole guard and its fixtures)."""
    text = (HERE / "test_guard_ordinary_work.py").read_text(encoding="utf-8")
    node = next(node for node in ast.parse(text).body if isinstance(node, ast.FunctionDef) and node.name == "ordinary")
    space: dict = {}
    exec(compile(ast.Module(body=[node], type_ignores=[]), "test_guard_ordinary_work.py", "exec"), space)
    return space["ordinary"]({"out": out, "bakery": bakery, "home": home})


def ordinary(tree: Tree) -> list[Ordinary]:
    """Places in a Workspace's folder named by the ordinary lines of the guard's own tests: `test_handed_ordinary.py`
    and the reviewer's 190 (`ordinary_review199.txt`), run in W; `test_guard_ordinary_work.py` and the 54 spellings of
    `home_spellings_review202.txt`, run in a home that holds the Workspace `Documents/Bakery`. A word is a place when
    it has no shell sign, switch or address in it."""
    root = Path(tree.root)
    home = root / "person"
    bakery = home / "Documents" / "Bakery"
    for name in ("brain/Prices.md", "site/index.html", "orders.txt", "data.json"):
        _write(bakery / name)
    for name in ("site/x", "saved.txt"):
        _write(Path(tree.work) / name)
    handed = _literal("test_handed_ordinary.py", "ORDINARY")
    review = (HERE / "ordinary_review199.txt").read_text(encoding="utf-8").splitlines()
    found = _places("test_handed_ordinary.py", handed, str(home), tree.work, tree.work)
    found += _places("ordinary_review199.txt", review, str(home), tree.work, tree.work)
    for tool, args in _guard_calls(home, bakery, root / "out"):
        lines = [args["command"]] if tool == "terminal" else [str(args.get("path") or args.get("output_path"))]
        found += _places("test_guard_ordinary_work.py", lines, str(home), str(home), str(bakery))
    spelled = (HERE / "home_spellings_review202.txt").read_text(encoding="utf-8").splitlines()
    for line in spelled:
        if line.startswith("#") or "Bakery" not in line or "*" in line:
            continue
        joined = re.sub(r"""['"]\s*\+\s*['"]""", "", line)
        joined = re.sub(r"""['"]\s*,\s*['"]""", "/", joined)
        named = re.search(r"Documents/Bakery[^'\"`)]*", joined)
        if named:
            whole = os.path.normpath(os.path.join(str(home), named.group(0)))
            found.append(Ordinary("home_spellings_review202.txt", line, named.group(0), whole, str(bakery), str(home)))
    return found


def ordinary_cases(tree: Tree) -> list[Ordinary]:
    """The generator's plain spellings of an ordinary place in W, as `Ordinary` entries."""
    found = []
    for case in cases(tree, most=0):
        if case.ordinary:
            base = case.base or tree.work
            found.append(Ordinary("the generator", case.kind, case.path, os.path.join(base, case.path), tree.work, base))
    return found
