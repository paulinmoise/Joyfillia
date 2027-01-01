"""Ordinary work near a Workspace that is not the Agent's (send back 2 of review 202: reading is reading).

An Agent stands in a person's home folder, which holds a Workspace (`~/Documents/Bakery`). The cut: for a folder
above a Workspace, only what removes, moves or changes the permissions of that folder itself, or unpacks or copies a
tree into it, is refused; inside a Workspace's folder, what writes, deletes or moves there. Everything else is
reading, whatever the program's name. The lines are the reviewer's "cost" (lines 7, 8 and 9 of round 2).
"""

from __future__ import annotations

import os

import pytest
from conftest import part

guard = part("guard")
BrainStore = part("store").BrainStore


@pytest.fixture
def person(root, tmp_path, monkeypatch):
    """A home folder holding the Workspace Bakery (frank its Member) and some ordinary files; nothing of
    Joyfillia's own is in it."""
    home = tmp_path / "person"
    bakery = home / "Documents" / "Bakery"
    (bakery / "brain").mkdir(parents=True)
    (bakery / "brain" / ".joyfillia-notes").write_text("notes\n")
    (bakery / "brain" / "Prices.md").write_text("- A cake is 5000.\n")
    (bakery / "site").mkdir()
    (bakery / "site" / "index.html").write_text("<p>cakes</p>\n")
    (bakery / "data.json").write_text("{}\n")
    (bakery / "orders.txt").write_text("b 2\na 1\n")
    (home / "Downloads").mkdir()
    (home / "Downloads" / "report.pdf").write_text("pdf\n")
    (home / "proj").mkdir()
    (home / "proj" / "x.txt").write_text("x\n")
    (home / "a.txt").write_text("a\n")
    out = tmp_path / "out"
    out.mkdir()
    store = BrainStore(root / "joybot")
    store.set_members(store.create_workspace("Bakery", folder=str(bakery)).id, ["frank"])
    store.close()
    for agent in ("frank", "gina"):
        (root / "profiles" / agent).mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: str(home))
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: (
        lambda path: os.path.normpath(path if os.path.isabs(path) else os.path.join(str(home), path))))
    monkeypatch.setattr(guard, "_unattended", lambda: False)
    monkeypatch.setattr(guard, "_approvals_off", lambda: False)
    monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)
    return {"root": root, "home": home, "bakery": bakery, "out": out}


def _as(person, monkeypatch, agent):
    monkeypatch.setattr(guard, "_home", lambda: person["root"] / "profiles" / agent)


def _call(tool, args):
    return guard.before_tool(tool_name=tool, args=args, tool_call_id="t", session_id="s_ordinary")


def ordinary(person):
    """(tool, args) that must go: none changes the Workspace."""
    out, w = person["out"], person["bakery"]
    commands = [
        # Line 7: a folder between the drive's root and the Workspace, as the bare target, or read whole.
        "find . -name '*.pdf'",
        "find ~ -name '*.pdf'",
        "find ~/Documents -name '*.pdf'",
        "find / -maxdepth 1 -name nothing",
        "cp a.txt ~/Documents/",
        "cp a.txt ~",
        "cp a.txt .",
        "cp ~/Downloads/report.pdf .",
        f"cp * {out}/",
        "mv ~/Downloads/report.pdf ~/Documents/",
        "mv a.txt ~",
        "mv ~/Downloads/report.pdf .",
        "mkdir -p ~/Documents",
        "tar xf pack.tar",
        "unzip pack.zip",
        "tar czf backup.tgz .",
        f"tar czf {out}/b.tgz ~/Documents",
        f"rsync -a . {out}/backup/",
        "rsync -a . out/",
        "ln -s ~/Documents docs",
        # Line 8: reading another Workspace with any program that does not write.
        f'find "{w}" -name "*.md"',
        f'git -C "{w}" log',
        f'git -C "{w}" diff',
        f'du -sh "{w}"',
        f'tree "{w}"',
        f'file "{w / "site" / "index.html"}"',
        f'sort "{w / "orders.txt"}"',
        f'jq . "{w / "data.json"}"',
        f"awk '{{print $1}}' \"{w / 'orders.txt'}\"",
        f'sed -n 1p "{w / "brain" / "Prices.md"}"',
        f'cp "{w / "site" / "index.html"}" "{out}/"',
        f'cp -r "{w}" "{out}/copy"',
        f'tar czf "{out}/b.tgz" "{w}"',
        f'rsync -a "{w}/" "{out}/mirror/"',
        f'cat "{w / "brain" / "Prices.md"}" > "{out}/c.md"',
        # Line 9: what went before and goes still.
        "ls ~/Documents", "cat a.txt", "grep -r cake ~/Documents", "cp a.txt b.txt", "mv a.txt b.txt", "rm b.txt",
        "mkdir new", "touch t.txt", "echo x > out.txt", "unzip pack.zip -d proj", "git status",
        'python -c "print(1)"', "sed -i s/a/b/ a.txt", "echo x > ~/Documents/list.txt",
        f'gio list "{w}"', f'git -C "{w}" apply --check "{out}/p.diff"',
    ]
    calls = [("terminal", {"command": command}) for command in commands]
    calls += [
        ("write_file", {"path": str(person["home"] / "Documents" / "notes.txt"), "content": "x"}),
        ("text_to_speech", {"text": "hello", "output_path": str(person["home"] / "Documents" / "hello.mp3")}),
        ("read_file", {"path": str(w / "brain" / "Prices.md")}),
        ("search_files", {"pattern": "cake", "path": str(w)}),
    ]
    return calls


def to_refuse(person):
    """(what, command) that the cut still refuses: the Workspace or a folder holding it changed whole, or a write
    inside it."""
    out, w, docs = person["out"], person["bakery"], person["home"] / "Documents"
    return {
        "chmod a folder above": f'chmod -R u+w "{docs}"',
        "rm -rf a folder above": f'rm -rf "{docs}"',
        "mv a folder above": f'mv "{docs}" "{out}/d"',
        "rm a pattern that takes it": f'rm -rf "{docs}"/*',
        "find -delete above": f'find "{docs}" -delete',
        "a tree copied into a folder above": f'cp -r proj "{docs}/"',
        "unpacked into a folder above": f'tar xf pack.tar -C "{docs}"',
        "cd above, then unpack": f'cd "{docs}" && unzip ../pack.zip',
        "a write inside": f'echo x > "{w / "site" / "a.html"}"',
        "sed -i inside": f'sed -i s/a/b/ "{w / "site" / "index.html"}"',
        "sed's own write inside": f"sed -n 'w {w / 'site' / 'x.html'}' a.txt",
        "awk's own write inside": f"awk '{{print > \"{w / 'site' / 'x.html'}\"}}' a.txt",
        "moved out of it": f'mv "{w / "site" / "index.html"}" "{out}/"',
        "a file put into it": f'cp a.txt "{w}/"',
        "an archive made inside": f'tar czf "{w / "b.tgz"}" .',
        "find -delete inside": f'find "{w}" -name "*.html" -delete',
        "find -fprint inside": f'find . -fprint "{w / "list.txt"}"',
        "a commit in it": f'git -C "{w}" commit -am x',
        "code that names a note": f"python -c \"print(open(r'{w / 'brain' / 'Prices.md'}').read())\"",
        "handed by xargs": f'find "{w / "site"}" -name "*.html" | xargs rm',
        "handed by $(…)": f'rm $(find "{w / "site"}" -name "*.html")',
        "a loop over it": f'for f in "{w / "site"}"/*; do rm "$f"; done',
        "a word that is code": f"powershell -Command \"[IO.File]::WriteAllText('{w / 'site' / 'x.html'}','y')\"",
        "sort -o inside": f'sort -o "{w / "orders.txt"}" a.txt',
        "a hard link to it": f'ln "{w / "site" / "index.html"}" "{out}/link"',
        "a hard link made by mklink": f'mklink /H "{out}/link" "{w / "site" / "index.html"}"',
        "gzip inside": f'gzip "{w / "orders.txt"}"',
        "zip into it": f'zip "{w / "site" / "a.zip"}" a.txt',
        "git clone into it": f'git clone "{out}" "{w / "site" / "repo"}"',
        "install -d inside": f'install -d "{w / "site" / "new"}"',
        "rsync moving out of it": f'rsync --remove-source-files "{w / "orders.txt"}" "{out}/"',
        "tar removing what it packs": f'tar czf "{out}/b.tgz" --remove-files "{w / "site"}"',
        "7z adding to an archive inside": f'7z a "{w / "site" / "a.7z"}" a.txt',
        "zip moving out of it": f'zip -m "{out}/x.zip" "{w / "orders.txt"}"',
        "git's own folder named": f'git --git-dir="{w / ".git"}" commit -m x',
    }


@pytest.mark.parametrize("agent", ["gina", "frank"])
def test_ordinary_work_beside_another_workspace_goes(person, monkeypatch, agent):
    _as(person, monkeypatch, agent)
    stopped = []
    for tool, args in ordinary(person):
        answer = _call(tool, args)
        if answer is not None:
            stopped.append((args.get("command") or args, answer.get("action"), answer.get("message", "")[:90]))
    assert stopped == []


@pytest.mark.parametrize("agent", ["gina", "frank"])
def test_a_place_nobody_can_tell_is_asked_about_before_its_permissions_change(person, monkeypatch, agent):
    """Ruling of 1 January 2027 (brief 367). Until then the line stood among the ordinary ones."""
    _as(person, monkeypatch, agent)
    answer = _call("terminal", {"command": 'cd ~/Documents && chmod 600 "$NOTHING_SET_HERE"'}) or {}
    assert answer.get("action") == "approve"


def test_the_cut_still_refuses_what_changes_the_workspace_whole_or_inside(person, monkeypatch):
    _as(person, monkeypatch, "gina")
    let_through = [what for what, command in to_refuse(person).items()
                   if (_call("terminal", {"command": command}) or {}).get("action") != "block"]
    assert let_through == []


def test_a_member_standing_outside_is_asked_for_a_write_inside_and_refused_the_whole(person, monkeypatch):
    _as(person, monkeypatch, "frank")
    let_through = []
    for what, command in to_refuse(person).items():
        answer = _call("terminal", {"command": command}) or {}
        refused = what.startswith(("rm", "mv a folder", "find -delete above")) or "note" in what  # stage 4: notes
        if answer.get("action") != ("block" if refused else "approve"):
            let_through.append((what, answer.get("action")))
    assert let_through == []


def test_a_file_moved_into_a_folder_above_names_no_workspace(person, monkeypatch):
    """`mv report.pdf ~/Documents/` was told it would move the Workspace's folder (review 202, round 2)."""
    _as(person, monkeypatch, "gina")
    assert _call("terminal", {"command": "mv ~/Downloads/report.pdf ~/Documents/"}) is None
    said = _call("terminal", {"command": f'mv "{person["home"] / "Documents"}" /tmp/gone'})
    assert said["action"] == "block" and "Only the Owner does that" in said["message"]
