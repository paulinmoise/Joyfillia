"""Ordinary work near a Workspace that is not the Agent's (send back 2 of review 202: reading is reading).

An Agent stands in a person's home folder, which holds a Workspace (`~/Documents/Bakery`). The cut: for a folder
above a Workspace, only what removes, moves or changes the permissions of that folder itself, or unpacks or copies a
tree into it, is refused; inside a Workspace's folder, what writes, deletes or moves there. Everything else is
reading, whatever the program's name. The lines are the reviewer's "cost" (lines 7, 8 and 9 of round 2).
"""

from __future__ import annotations

import os
from pathlib import Path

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


# ── beside the Missions' folders, and in a Task's own (brief 407) ────────────────────────────────────────────────


@pytest.fixture
def missions(person, monkeypatch):
    """`~/Joyfillia/Missions/Mission-1` with a Task's folder and the one before it, whose report it reads."""
    monkeypatch.setattr(part("low"), "agents_place", lambda: person["home"] / "Joyfillia" / "Agents")
    earlier, mine, _review = map(Path, part("task_folders").make(1, ["Report", "Site"], data_folder=person["root"]))
    (earlier / "report").mkdir()
    (earlier / "report" / "market-report.md").write_text("# The market\n")
    (earlier / "data.csv").write_text("b,2\na,1\n")
    (mine / "img").mkdir()
    (mine / "index.html").write_text("<p>cakes</p>\n")
    (mine / "notes.md").write_text("notes\n")
    return {**person, "earlier": earlier, "mine": mine}


def _at_work_in(person, folder, monkeypatch):
    """gina at work on the Task whose recorded folder is `folder`."""
    store = BrainStore(person["root"] / "joybot")
    store.write(lambda db: part("mission_books")._record_folders(db, {"t_407": str(folder)}, "2027-01-02T00:00:00Z"))
    store.close()
    _as(person, monkeypatch, "gina")
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_407")
    monkeypatch.setenv("HERMES_KANBAN_WORKSPACE", str(folder))
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: str(folder))
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: (
        lambda path: os.path.normpath(path if os.path.isabs(path) else os.path.join(str(folder), path))))


def ordinary_in_a_task(missions):
    """What a Task does in its own folder, and reads in the one before it."""
    mine, earlier = missions["mine"].as_posix(), missions["earlier"].as_posix()
    commands = [
        # Its own files, by every name for them.
        "ls", "ls -la .", "cat notes.md", "echo x > report.md", "echo x >> ./report.md", "mkdir -p report/img",
        "printf 'x' > report/market-report.md", "cp notes.md copy.md", "mv copy.md img/", "rm img/copy.md", "rm -rf img", "rm -rf ./*",
        "touch a.txt b.txt", "sed -i s/a/b/ index.html", "tee log.txt < notes.md", f'echo x > "{mine}/report.md"',
        f'rm "{mine}/notes.md"', f'cd "{mine}" && echo x > report.md', "cd $HERMES_KANBAN_WORKSPACE && echo x > report.md",
        "echo x > $HERMES_KANBAN_WORKSPACE/report.md", 'echo x > "$PWD/report.md"', "cd img && echo x > ../report.md",
        "echo x > img/../report.md", 'F=report.md; echo x > "$F"', 'for f in *.md; do cp "$f" "img/$f"; done',
        "tar czf site.tgz .", "tar xf site.tgz", "unzip pack.zip", "zip -r site.zip img", "git init", "git status", "git add -A",
        'git commit -m "save work"', "git checkout -b draft", f'git -C "{mine}" status',
        "find . -name '*.md'", "find . -name '*.tmp' -delete", "ln notes.md also.md", "chmod u+w notes.md",
        'python -c "print(1)"', "python -c \"open('report.md', 'w').write('x')\"",
        "python -c \"import os; print(os.listdir('.'))\"", "npm install", "npm run build", "make", "npm run build > build.log 2>&1",
        # Text that looks like a climb and is none.
        "sed -i 's#../img/#img/#g' index.html", "sed 's|img/|../img/|g' index.html", "sed 's#\\.\\./##' index.html > clean.html",
        "awk '{gsub(\"img/\", \"../img/\"); print}' index.html > clean.html",
        "echo '<img src=\"../img/a.png\">' >> index.html", "grep -n '../img' index.html",
        "python -c \"open('index.html', 'w').write('<img src=../img/a.png>')\"",
        # The Task before it, read.
        f'cat "{earlier}/report/market-report.md"', "cat ../1-Report/report/market-report.md", f'ls -la "{earlier}"', "ls ..",
        f'cp "{earlier}/data.csv" .', "cp -r ../1-Report/report earlier", f'sort "{earlier}/data.csv" > sorted.csv',
        "sort < ../1-Report/data.csv > sorted.csv", f'python read.py "{earlier}/data.csv"', "D=../1-Report; cat $D/data.csv",
        "grep -rn market ..", "find .. -name '*.md'", "wc -l ../1-Report/data.csv | tee count.txt", "diff notes.md ../1-Report/data.csv",
        "cd ../1-Report && cat data.csv", "cat ../1-Report/data.csv | python count.py > counted.csv",
    ]
    return [
        *(("terminal", {"command": command}) for command in commands),
        ("write_file", {"path": "report.md", "content": "See ../1-Report/report/market-report.md"}),
        ("write_file", {"path": str(missions["mine"] / "report" / "new.md"), "content": "x"}),
        ("patch", {"mode": "replace", "path": "index.html", "old_string": "img/", "new_string": "../img/"}),
        ("read_file", {"path": str(missions["earlier"] / "data.csv")}),
        ("search_files", {"pattern": "market", "path": ".."}),
        ("text_to_speech", {"text": "hello", "output_path": str(missions["mine"] / "hello.mp3")}),
        ("kanban_complete", {"summary": "Done.", "artifacts": ["report.md", str(missions["earlier"] / "data.csv")]}),
    ]


def test_a_task_at_work_in_its_own_folder_is_answered_as_if_the_rule_were_not_there(missions, monkeypatch):
    """Brief 407: no new question and no new refusal, for a Task in its own folder or reading the one before it."""
    _at_work_in(missions, missions["mine"], monkeypatch)
    calls = ordinary_in_a_task(missions)

    answers = [_call(tool, args) for tool, args in calls]
    monkeypatch.setattr(guard.own_rules, "task_verdict", lambda *args, **more: None)
    before = [_call(tool, args) for tool, args in calls]

    changed = [(args, now, then) for (_tool, args), now, then in zip(calls, answers, before) if now != then]
    assert changed == []


@pytest.mark.parametrize("agent", ["gina", "frank"])
def test_ordinary_work_in_a_home_that_holds_the_missions_goes(missions, monkeypatch, agent):
    _as(missions, monkeypatch, agent)
    stopped = [(args, answer) for tool, args in ordinary(missions) if (answer := _call(tool, args)) is not None]
    assert stopped == []


def test_a_file_moved_into_a_folder_above_names_no_workspace(person, monkeypatch):
    """`mv report.pdf ~/Documents/` was told it would move the Workspace's folder (review 202, round 2)."""
    _as(person, monkeypatch, "gina")
    assert _call("terminal", {"command": "mv ~/Downloads/report.pdf ~/Documents/"}) is None
    said = _call("terminal", {"command": f'mv "{person["home"] / "Documents"}" /tmp/gone'})
    assert said["action"] == "block" and "Only the Owner does that" in said["message"]
