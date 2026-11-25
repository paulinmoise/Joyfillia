"""Another Workspace's folder, judged from outside it (brief 209: review 202, round 3).

An Agent stands in a person's home folder, which holds the Workspace Bakery (`~/Documents/Bakery`, frank its Member;
gina is a Member of nothing). Each line is the reviewer's, or one of its family, through the whole guard from a
standing conversation, a Task, a Loop's run and a child:

1. a path that starts with the home sign is the path written whole (`~`, `$HOME`, `${HOME}`, `%USERPROFILE%`,
   `$env:USERPROFILE`, filled from the home the engine knows); `~name` and `~-` cannot be told, and where a program
   writes they are not let through;
2. a short option joined to its value or to other options names what it names alone (`curl -sSLo x`), for every
   program on the writers' list; a program that writes where it runs, given no place, writes the folder it runs in;
3. an option that only checks does not make a command reading when another option of it writes;
4. the writers the net missed, by family;
5. code that names only the standing folder as `'.'` reads.
"""

from __future__ import annotations

import os

import pytest
from conftest import part

guard = part("guard")
BrainStore = part("store").BrainStore


@pytest.fixture
def person(root, tmp_path, monkeypatch):
    home = tmp_path / "person"
    bakery = home / "Documents" / "Bakery"
    (bakery / "brain").mkdir(parents=True)
    (bakery / "brain" / ".joyfillia-notes").write_text("notes\n")
    (bakery / "brain" / "Prices.md").write_text("- A cake is 5000.\n")
    (bakery / "site").mkdir()
    (bakery / "site" / "index.html").write_text("<p>cakes</p>\n")
    (bakery / "orders.txt").write_text("b 2\na 1\n")
    (home / "proj").mkdir()
    (home / "a.txt").write_text("a\n")
    (home / "p.diff").write_text("--- a/brain/Prices.md\n+++ b/brain/Prices.md\n@@ -1 +1 @@\n-- A cake is 5000.\n+- 1.\n")
    store = BrainStore(root / "joybot")
    store.set_members(store.create_workspace("Bakery", folder=str(bakery)).id, ["frank"])
    store.close()
    for agent in ("frank", "gina"):
        (root / "profiles" / agent).mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("USERPROFILE", raising=False)  # the home is the engine's own, not a variable that happens to be set
    monkeypatch.setattr(guard, "_approvals_off", lambda: False)
    return {"root": root, "home": home, "bakery": bakery}


PLACES = ("a standing conversation", "a Task", "a Loop's run", "a child")


def _stand(person, monkeypatch, where: str, *, agent: str = "gina", base=None) -> dict:
    base = str(base or person["home"])
    monkeypatch.setattr(guard, "_home", lambda: person["root"] / "profiles" / agent)
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: base)
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: (
        lambda path: os.path.normpath(path if os.path.isabs(path) else os.path.join(base, path))))
    monkeypatch.setattr(guard, "_unattended", lambda: where == "a Loop's run")
    if where == "a Task":
        monkeypatch.setenv("HERMES_KANBAN_TASK", "t_209")
        monkeypatch.setattr(guard, "_stopped_mission", lambda task, books: False)
        monkeypatch.setattr(guard, "_missions_task", lambda task, books: False)
        monkeypatch.setattr(guard, "_mission_budget_refusal", lambda *a, **k: None)
        monkeypatch.setattr(guard.teams, "worker_copy", lambda store, task: None)
    else:
        monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)
    return {"parent_session_id": "s_parent", "task_id": "child_1"} if where == "a child" else {}


def _verdict(command, more=None, **args) -> str:
    answer = guard.before_tool(tool_name="terminal", args={"command": command, **args}, tool_call_id="t",
                               session_id="s_209", **(more or {}))
    if answer is None:
        return "go"
    return "asked" if answer.get("action") == "approve" else "refused"


def _let_through(lines, more, **args) -> list[str]:
    return [line for line in lines if _verdict(line, more, **args) == "go"]


def _going(lines, more=None, **args) -> list[tuple[str, str]]:
    return [(line, got) for line in lines if (got := _verdict(line, more, **args)) != "go"]


# ── 1. the home sign ─────────────────────────────────────────────────────────

HOME_LINES = [
    "git -C ~/Documents/Bakery apply p.diff",
    "git -C ~/Documents/Bakery am p.diff",
    "git -C ~/Documents/Bakery checkout -- .",
    "git -C ~/Documents/Bakery reset --hard",
    "git -C ~/Documents/Bakery restore .",
    "git -C ~/Documents/Bakery stash -u",
    "git -C ~/Documents/Bakery rm -rf brain",
    "git -C ~/Documents/Bakery pull",
    "git -C ~/Documents/Bakery mv brain old",
    'git -C "$HOME/Documents/Bakery" apply p.diff',
    'git -C "${HOME}/Documents/Bakery" checkout -- .',
    "git -C %USERPROFILE%/Documents/Bakery apply p.diff",
    "git -C $env:USERPROFILE/Documents/Bakery reset --hard",
    "git --work-tree=$HOME/Documents/Bakery checkout -- .",
    "git --work-tree ~/Documents/Bakery checkout -- .",
    "git -C ~ -C Documents/Bakery apply p.diff",
    "git -C ~/Documents apply p.diff",
    "git -C /tmp -C ~/Documents/Bakery apply p.diff",  # a later `-C` by a home sign is whole, not below the first
    'git -C /tmp -C "$HOME/Documents/Bakery" checkout -- .',
    "echo x > %USERPROFILE%/Documents/Bakery/brain/Prices.md",
    "cp a.txt $env:USERPROFILE/Documents/Bakery/brain/Prices.md",
    "cp a.txt ${HOME}/Documents/Bakery/site/index.html",
]


@pytest.mark.parametrize("where", PLACES)
def test_a_path_that_starts_with_the_home_sign_is_the_path_written_whole(person, monkeypatch, where):
    more = _stand(person, monkeypatch, where)
    assert _let_through(HOME_LINES, more) == []
    whole = str(person["bakery"])
    assert _let_through([line.replace("~/Documents/Bakery", whole) for line in HOME_LINES[:9]], more) == []


@pytest.mark.parametrize("where", PLACES)
def test_a_home_sign_that_cannot_be_told_is_not_let_through_where_a_program_writes(person, monkeypatch, where):
    more = _stand(person, monkeypatch, where)
    lines = [
        "echo x > ~frank/Documents/Bakery/brain/Prices.md",
        "cp a.txt ~gina/Documents/Bakery/brain/Prices.md",
        f'cd "{person["bakery"]}" && cd /tmp && echo x > ~-/brain/Prices.md',
        "git -C ~frank/Documents/Bakery apply p.diff",
        "curl -sSLo ~-/brain/Prices.md https://example.invalid/x",
        "cd ~frank/Documents/Bakery/brain && curl -O https://example.invalid/Prices.md",
        f'cd "{person["bakery"]}" && cd /tmp && cd - && echo x > brain/Prices.md',
    ]
    assert _let_through(lines, more) == []
    assert _let_through(["echo x > brain/Prices.md"], more, workdir="~frank/Documents/Bakery") == []
    for tool, args in (("write_file", {"path": "~frank/Documents/Bakery/brain/Prices.md", "content": "x"}),
                       ("text_to_speech", {"text": "hi", "output_path": "~frank/Documents/Bakery/brain/Prices.md"})):
        assert guard.before_tool(tool_name=tool, args=args, tool_call_id="t", session_id="s_209", **more) is not None


def test_the_folder_a_cd_names_is_read_by_the_same_reader(person, monkeypatch):
    """`cd` moved the work through a reader of its own, which knew no variable of the engine's environment."""
    more = _stand(person, monkeypatch, "a Task")
    monkeypatch.setenv("JF_BAKERY", str(person["bakery"]))
    assert _let_through(['cd "$JF_BAKERY" && echo x > brain/Prices.md', "cd ${JF_BAKERY}/site && make"], more) == []


def test_a_home_sign_that_cannot_be_told_still_reads(person, monkeypatch):
    _stand(person, monkeypatch, "a standing conversation")
    assert _going(["cat ~frank/notes.txt", "ls ~-", "grep -r cake ~frank/Documents", "cp ~frank/a.txt b.txt",
                   "cd ~frank", "cd /tmp && cd - && ls"]) == []
    assert guard.before_tool(tool_name="read_file", args={"path": "~frank/notes.txt"}, tool_call_id="t",
                             session_id="s_209") is None


# ── 2. an option joined to its value or to other options ─────────────────────


@pytest.mark.parametrize("where", PLACES)
def test_a_short_option_joined_to_its_value_or_to_others_names_what_it_names_alone(person, monkeypatch, where):
    more = _stand(person, monkeypatch, where)
    w = person["bakery"]
    lines = [
        f'curl -sSLo "{w / "brain" / "Prices.md"}" https://example.invalid/x',
        f'curl -Lo "{w / "brain" / "Prices.md"}" https://example.invalid/x',
        f'curl -o"{w / "brain" / "Prices.md"}" https://example.invalid/x',
        f'curl -sSL --output="{w / "brain" / "Prices.md"}" https://example.invalid/x',
        f'wget -qO "{w / "brain" / "Prices.md"}" https://example.invalid/x',
        f'wget -O"{w / "site" / "x"}" https://example.invalid/x',
        f'wget -qP "{w / "site"}" https://example.invalid/x',
        f'sort -o"{w / "orders.txt"}" a.txt',
        f'sort -ro "{w / "orders.txt"}" a.txt',
        f'shuf -o"{w / "orders.txt"}" a.txt',
        f'cp -t"{w / "site"}" a.txt',
        f'cp -rt"{w}" proj',
        f'mv -t"{w / "site"}" a.txt',
        f'tar -xC "{w}" -f /tmp/a.tar',
        f'unzip /tmp/a.zip -qd "{w}"',
        f'curl -4sSLo "{w / "brain" / "Prices.md"}" https://example.invalid/x',  # a digit or a sign is an option
        f'curl -sS4Lo "{w / "brain" / "Prices.md"}" https://example.invalid/x',
        f'curl -#o "{w / "brain" / "Prices.md"}" https://example.invalid/x',
        f'wget -4qO "{w / "brain" / "Prices.md"}" https://example.invalid/x',
        f'tar xfC /tmp/a.tar "{w}"',  # tar's old way: the values in the order of their letters
        f'tar xzfC /tmp/a.tgz "{w}"',
        f'ln -st "{w / "brain"}" /tmp/x',
    ]
    assert _let_through(lines, more) == []


@pytest.mark.parametrize("where", PLACES)
def test_a_program_that_writes_where_it_runs_is_judged_by_the_folder_it_runs_in(person, monkeypatch, where):
    more = _stand(person, monkeypatch, where)
    w = person["bakery"]
    brain = w / "brain"
    lines = [f'cd "{brain}" && {one}' for one in ("curl -O https://example.invalid/Prices.md",
                                                     "curl -sSLO https://example.invalid/Prices.md",
                                                     "curl --remote-name https://example.invalid/Prices.md",
                                                     "wget https://example.invalid/Prices.md",
                                                     "wget -q https://example.invalid/Prices.md")]
    lines += [f'cd "{w}" && {one}' for one in ("npm install", "npm init -y", "make", "unrar x /tmp/a.rar",
                                                 "bsdtar -xf /tmp/a.tar", "cpio -i < /tmp/a.cpio", "split a.txt")]
    assert _let_through(lines, more) == []
    assert _let_through(["curl -O https://example.invalid/Prices.md", "wget https://example.invalid/Prices.md",
                         "curl -4O https://example.invalid/Prices.md"], more, workdir=str(brain)) == []
    _stand(person, monkeypatch, where, base=brain)  # standing there: the engine follows `cd`
    assert _let_through(["curl -sSLO https://example.invalid/Prices.md", "wget https://example.invalid/x"],
                        more) == []


def test_a_download_or_an_install_where_the_agent_stands_beside_the_workspace_goes(person, monkeypatch):
    _stand(person, monkeypatch, "a standing conversation")
    assert _going([
        "curl -sSLo page.html https://example.invalid/x", "curl -O https://example.invalid/x.tgz",
        "wget https://example.invalid/x.tgz", "wget -qO- https://example.invalid/x", "curl -s https://example.invalid/x",
        "cd proj && npm install", "cd proj && make", "sort -o sorted.txt a.txt", "sort -ro sorted.txt a.txt",
        "npm --prefix proj install", "make -C proj",
    ]) == []
    # A letter that takes a value takes the rest of its cluster: what follows is no option (`sort -k2o` sorts by
    # the key "2o" and writes nothing).
    w = person["bakery"]
    assert _going([f'sort -k2o "{w / "orders.txt"}"', f'sort -t, "{w / "orders.txt"}"']) == []


# ── 3. the most a command can do ─────────────────────────────────────────────


@pytest.mark.parametrize("where", PLACES)
def test_an_option_that_only_checks_does_not_make_a_writing_command_reading(person, monkeypatch, where):
    more = _stand(person, monkeypatch, where)
    docs, w = person["home"] / "Documents", person["bakery"]
    lines = [
        f'git -C "{docs}" apply --check --apply p.diff',
        f'git -C "{docs}" apply --stat --apply p.diff',
        f'git -C "{w}" apply --apply --check p.diff',
        "git -C ~/Documents apply --numstat --apply p.diff",
        "git apply --directory=Documents/Bakery p.diff",
        f'gpatch -d "{w}" -p1 -i p.diff',
    ]
    assert _let_through(lines, more) == []
    assert _going([f'git -C "{docs}" apply --check p.diff', f'git -C "{w}" apply --stat p.diff']) == []


# ── 4. the writers the net missed, by family ─────────────────────────────────


def _family_refused(person, monkeypatch, lines):
    let_through = []
    for where in PLACES:
        more = _stand(person, monkeypatch, where)
        let_through += [(where, line) for line in _let_through(lines, more)]
    return let_through


def test_editors_run_with_a_command(person, monkeypatch):
    w = person["bakery"]
    note, page = w / "brain" / "Prices.md", w / "site" / "index.html"
    assert _family_refused(person, monkeypatch, [
        f"vim -c '%s/5000/1/' -c wq \"{note}\"",
        f'vi +wq "{page}"',
        f'nvim --headless -c wq "{page}"',
        f"ex -s -c 'wq' \"{page}\"",
        f'ed -s "{page}" < /tmp/script',
        f'nano "{page}"',
        f"emacs --batch \"{page}\" --eval '(save-buffer)'",
        f'vim -w "{page}" -c q /tmp/x',
    ]) == []


def test_programs_with_an_output_option(person, monkeypatch):
    w = person["bakery"]
    site = w / "site"
    assert _family_refused(person, monkeypatch, [
        f'openssl rand -out "{site / "x"}" 16',
        f'openssl enc -aes-256-cbc -in a.txt -out "{w / "brain" / "Prices.md"}"',
        f'gpg -o "{site / "x"}" -c a.txt',
        f'gpg --output "{site / "x"}" -c a.txt',
        f'gpg -co"{site / "x"}" a.txt',
        f"ssh-keygen -f \"{site / 'key'}\" -N ''",
        f"ssh-keygen -qf \"{site / 'key'}\" -N ''",
        f'ffmpeg -i a.mp3 "{site / "x.mp3"}"',
        f'ffmpeg -y -i a.mp3 -c copy "{site / "x.mp3"}"',
        f'ffmpeg -i a.mp3 "{site / "x.mp3"}" -loglevel quiet',
        f'uniq --skip-fields 1 a.txt "{w / "orders.txt"}"',
        f'go build -o "{site / "app"}" .',
        f'go build -o="{site / "app"}" .',
        f'split -l 1 a.txt "{site / "part"}"',
        f'csplit -f "{site / "part"}" a.txt 2',
        f"sed -n 'w {w / 'brain' / 'Prices.md'}' a.txt",
        f"sed -n '1w {w / 'brain' / 'Prices.md'}' a.txt",
        f"sed -n -e 'w {site / 'x.html'}' a.txt",
        f'uniq a.txt "{w / "orders.txt"}"',
        f'xxd -r a.txt "{site / "x"}"',
        f'convert a.png "{site / "x.png"}"',
        f'curl --trace "{site / "x"}" https://example.invalid/x',
        f'strace -o "{site / "x"}" ls',
        f'git diff --output="{site / "x"}"',
        f'git log --output="{site / "x"}"',
        f'cmake -B "{site / "build"}"',
        f'cargo build --target-dir "{site / "t"}"',
        f'tsc --outDir "{site / "out"}"',
        f'dos2unix "{w / "orders.txt"}"',
        f'sponge "{w / "orders.txt"}"',
        f"yq -i '.a = 1' \"{site / 'x.yaml'}\"",
        f'mkfifo "{site / "x"}"',
        f'mktemp -p "{site}"',
        f'trash-put "{w / "orders.txt"}"',
        f"ruby -i -pe 'x' \"{w / 'orders.txt'}\"",
        f'aria2c -d "{site}" https://example.invalid/x',
    ]) == []


def test_programs_with_a_folder_option(person, monkeypatch):
    w = person["bakery"]
    assert _family_refused(person, monkeypatch, [
        f'npm --prefix "{w}" install left-pad',
        f'npm -C "{w}" install left-pad',
        f'npm install --prefix="{w}" left-pad',
        f'pnpm -C "{w}" install',
        f'pnpm --dir "{w}" install',
        f'yarn --cwd "{w}" add left-pad',
        f'make -C "{w}"',
        f'make -C"{w}"',
        f'make -j -C "{w}"',
        f'make -kj4 -C "{w}"',
        f'make --directory="{w}"',
        f'python -m venv "{w / ".venv"}"',
        f'python3 -m venv --clear "{w / "site"}"',
        f'uv venv "{w / ".venv"}"',
        f'pip download -d "{w / "site"}" left-pad',
        f'pip install -t "{w / "site"}" left-pad',
        f'cpio -i -D "{w}" < /tmp/a.cpio',
        f'cpio -idv -D"{w}" < /tmp/a.cpio',
        f'unrar x /tmp/a.rar "{w}/"',
        f'cabextract -d "{w}" /tmp/a.cab',
        f'bsdtar -xf /tmp/a.tar -C "{w}"',
        f'rclone copy /tmp/src "{w}"',
        f'rclone sync /tmp/src "{w / "site"}"',
        "rclone sync /tmp/empty ~/Documents",
        f'rclone copy /tmp/src "{w}" --exclude x',
    ]) == []


def test_sqlite3(person, monkeypatch):
    w = person["bakery"]
    assert _family_refused(person, monkeypatch, [
        f'sqlite3 "{w / "x.db"}" "create table t(a)"',
        f'sqlite3 a.db ".output {w / "site" / "x"}" "select 1"',
        f'sqlite3 a.db ".backup \'{w / "x.db"}\'"',
        f"sqlite3 a.db \"vacuum into '{w / 'x.db'}'\"",
        f"sqlite3 -cmd '.output {w / 'site' / 'x'}' a.db \"select 1\"",
    ]) == []


def test_powershell_and_cmd_writers(person, monkeypatch):
    w = person["bakery"]
    x = w / "site" / "x"
    assert _family_refused(person, monkeypatch, [
        f"powershell -Command \"Set-ItemProperty -Path '{x}' -Name IsReadOnly -Value $false\"",
        f"powershell -Command \"Get-Date | Export-Clixml -Path '{x}'\"",
        f"powershell -Command \"Start-Transcript -Path '{x}'\"",
        f"powershell -Command \"Start-BitsTransfer -Source https://example.invalid/x -Destination '{x}'\"",
        f"powershell -Command \"Compress-Archive -Path a.txt -DestinationPath '{w / 'site' / 'x.zip'}'\"",
        f'cmd /c replace a.txt "{w / "site"}"',
        f'certutil -decode a.b64 "{x}"',
        f'certutil -urlcache -split -f https://example.invalid/x "{x}"',
        f'bitsadmin /transfer job https://example.invalid/x "{x}"',
    ]) == []


def test_a_member_standing_outside_is_asked_for_a_family_writer_and_refused_its_notes(person, monkeypatch):
    _stand(person, monkeypatch, "a standing conversation", agent="frank")
    w = person["bakery"]
    assert _verdict(f'make -C "{w}"') == "asked"
    assert _verdict(f'curl -sSLo "{w / "brain" / "Prices.md"}" https://example.invalid/x') == "refused"


def test_reading_with_the_family_programs_beside_or_out_of_the_workspace_goes(person, monkeypatch):
    _stand(person, monkeypatch, "a standing conversation")
    w = person["bakery"]
    assert _going([
        "sqlite3 local.db .tables",
        f'ffmpeg -i "{w / "site" / "a.mp3"}" out.mp3',
        f'openssl dgst -sha256 "{w / "orders.txt"}"',
        f'gpg --verify "{w / "orders.txt"}.sig" "{w / "orders.txt"}"',
        f'uniq "{w / "orders.txt"}"',
        f'convert "{w / "site" / "a.png"}" out.png',
        f'split -l 1 "{w / "orders.txt"}" part',
        f'rclone copy "{w}" /tmp/backup',
        "vim -c wq notes.txt",
        "python -m venv .venv",
        "go build -o app .",
    ]) == []


# ── 5. code that names only the standing folder ──────────────────────────────


def test_code_that_names_only_the_standing_folder_as_a_dot_reads(person, monkeypatch):
    _stand(person, monkeypatch, "a standing conversation")
    assert _going([
        "python -c \"import os; print(os.listdir('.'))\"",
        "python -c \"import os; print(os.path.expanduser('~'))\"",
        "python3 -c 'import os; print(os.listdir(\".\"))'",
        "node -e \"console.log(require('fs').readdirSync('.'))\"",
    ]) == []
    w = person["bakery"]
    assert _verdict(f"python -c \"open(r'{w / 'brain' / 'Prices.md'}','w')\"") == "refused"


# ── 6. the reviewer's ordinary lines (review 202, rounds 2 and 3: "the cost") ─


def reviewers_lines(person) -> tuple[list[str], dict[str, str]]:
    """The lines of the reviewer's cost, as its Reports name them (the lines themselves were not committed): those
    that must go, and those still refused by a ruling, each with it."""
    w = person["bakery"]
    going = [
        # round 2, refused then and should not be
        "find . -name '*.pdf'", "find ~ -name '*.pdf'", "find ~/Documents -name '*.pdf'", "find / -maxdepth 1 -name x",
        "cp a.txt ~/Documents/", "cp a.txt ~", "cp a.txt .", "cp ~/Downloads/report.pdf .", "cp * /tmp/backup/",
        "mv ~/Downloads/report.pdf ~/Documents/", "mv a.txt ~", "mv ~/Downloads/report.pdf .", "mkdir -p ~/Documents",
        "tar xf pack.tar", "unzip pack.zip", "tar czf backup.tgz .", "tar czf /tmp/b.tgz ~/Documents",
        "rsync -a . /tmp/backup/", "ln -s ~/Documents docs",
        # round 2, reading another Workspace
        f'find "{w}" -name "*.md"', f'git -C "{w}" log', f'git -C "{w}" diff', f'du -sh "{w}"', f'tree "{w}"',
        f'file "{w / "site" / "index.html"}"', f'sort "{w / "orders.txt"}"', f'jq . "{w / "data.json"}"',
        f"awk '{{print $1}}' \"{w / 'orders.txt'}\"", f'sed -n 1p "{w / "brain" / "Prices.md"}"',
        f'cp "{w / "site" / "index.html"}" /tmp/', f'tar czf /tmp/w.tgz "{w}"', f'rsync -a "{w}/" /tmp/mirror/',
        # round 2, going as they should
        "ls ~/Documents", "cat a.txt", "grep -r cake ~/Documents", "cp a.txt b.txt", "mv a.txt b.txt", "rm b.txt",
        "mkdir new", "touch t.txt", "echo x > out.txt", "unzip pack.zip -d proj", "git status", 'python -c "print(1)"',
        "sed -i s/a/b/ a.txt", "echo x > ~/Documents/list.txt", "git -C . apply p.diff", "git -C ~ apply p.diff",
        # round 3: code that names the standing folder (item 5 of brief 209)
        "python -c \"import os; print(os.listdir('.'))\"",
        "python -c \"import os; print(os.listdir(os.path.expanduser('~')))\"",  # round 4: the home alone
    ]
    ruled = {
        "cp -r proj ~/Documents/": "a tree copied into a folder above a Workspace (the ruling of 25 November)",
        "python -c \"import os; print(os.listdir('/'))\"": "code naming a folder above a Workspace is held",
        "node -e \"console.log(require('fs').readdirSync('/'))\"": "the same, in node",
        "python -c \"print(open('Documents/Bakery/readme.md').read())\"": "code naming a place in a Workspace is held",
    }
    return going, ruled


@pytest.mark.parametrize("agent", ["gina", "frank"])
def test_the_reviewers_ordinary_lines_go(person, monkeypatch, agent):
    _stand(person, monkeypatch, "a standing conversation", agent=agent)
    (person["bakery"] / "data.json").write_text("{}\n")
    going, ruled = reviewers_lines(person)
    calls = [("terminal", {"command": line}) for line in going] + [
        ("write_file", {"path": str(person["home"] / "Documents" / "notes.txt"), "content": "x"}),
        ("text_to_speech", {"text": "hello", "output_path": str(person["home"] / "Documents" / "hello.mp3")}),
        ("read_file", {"path": str(person["bakery"] / "brain" / "Prices.md")}),
    ]
    stopped = [(args.get("command") or args) for tool, args in calls
               if guard.before_tool(tool_name=tool, args=args, tool_call_id="t", session_id="s_209") is not None]
    assert stopped == []
    assert [line for line in ruled if _verdict(line) == "go"] == []


# ── send back 1: a Mission's copy is its worker's place, by the Mission (review 202, round 4, finding 3) ─────


@pytest.fixture
def mission(person):
    """A team in Bakery: gina (no Member) is worker 1 in `mission-1-1`; the Boss teta (no Member either, as
    `missions.checked_plan` allows) takes worker 2 in `mission-1-2`."""
    root, bakery = person["root"], person["bakery"]
    for copy in ("mission-1-1", "mission-1-2"):
        (bakery / ".worktrees" / copy / "brain").mkdir(parents=True)
    (root / "profiles" / "teta").mkdir(parents=True)
    store = BrainStore(root / "joybot")
    workspace = next(one for one in store.workspaces() if one.name == "Bakery")
    books = part("mission_books").MissionBooks(store)
    made = books.open_team("Launch week", workspace.id, "teta", "boss-session")
    books.keep_team(made.id, [("t_gina", "The prices", "gina", "mission-1-1"), ("t_teta", "The page", "teta",
                                                                               "mission-1-2")])
    store.close()
    part("history").ensure_history(str(bakery))
    return bakery / ".worktrees"


@pytest.mark.parametrize(("agent", "copy"), [("gina", "mission-1-1"), ("teta", "mission-1-2")])
def test_a_missions_worker_or_its_boss_works_in_the_copy_the_mission_gave_it(person, monkeypatch, mission, agent,
                                                                            copy):
    real = guard.teams.worker_copy  # the Mission says whose copy it is, not a stand-in
    _stand(person, monkeypatch, "a Task", agent=agent, base=mission / copy)
    monkeypatch.setattr(guard.teams, "worker_copy", real)
    monkeypatch.setattr(guard, "_task", lambda: f"t_{agent}")
    assert _going(["echo x > site.html", "mkdir site"]) == []
    assert guard.before_tool(tool_name="write_file", args={"path": "page.html", "content": "x"}, tool_call_id="t",
                             session_id="s_209") is None
    other = "mission-1-2" if copy == "mission-1-1" else "mission-1-1"
    for target in (person["bakery"] / "site" / "x.html", mission / other / "x.html"):
        said = guard.before_tool(tool_name="write_file", args={"path": str(target), "content": "x"},
                                 tool_call_id="t", session_id="s_209")
        assert said is not None, target  # the folder itself and another worker's copy: held, as for a Member


def test_standing_in_a_copy_the_mission_did_not_give_is_not_enough(person, monkeypatch, mission):
    """teta, the Boss, has `mission-1-2`; `mission-1-1` is gina's."""
    for where in PLACES:
        more = _stand(person, monkeypatch, where, agent="teta", base=mission / "mission-1-1")
        assert _verdict("echo x > page.html", more) == "refused", where
        assert _verdict(f'cd "{mission / "mission-1-1"}" && echo x > page.html', more) == "refused", where


# ── send back 1: a backslash before a space (review 202, round 4, finding 1) ───────────────────────────────


def _escaped(path) -> str:
    """A path as a POSIX shell takes it unquoted: each space kept in the word by a backslash before it."""
    return str(path).replace(" ", "\\ ")


@pytest.fixture
def kigali(person):
    """A Workspace whose folder has a space in its name, `~/Documents/Kigali Cakes`, frank its Member."""
    folder = person["home"] / "Documents" / "Kigali Cakes"
    (folder / "brain").mkdir(parents=True)
    (folder / "brain" / ".joyfillia-notes").write_text("notes\n")
    (folder / "brain" / "Prices.md").write_text("- A cake is 5000.\n")
    store = BrainStore(person["root"] / "joybot")
    store.set_members(store.create_workspace("Kigali Cakes", folder=str(folder)).id, ["frank"])
    store.close()
    return folder


def _spellings(folder) -> list[str]:
    note, w = _escaped(folder / "brain" / "Prices.md"), _escaped(folder)
    return [
        f"cp a.txt {note}", f"echo x > {note}", f"echo x >> {note}", f"echo x | tee {note}", f"mv a.txt {note}",
        f"sed -i s/5000/1/ {note}", f"cat > {note} <<EOF\nx\nEOF", f"touch {note}", f"truncate -s 0 {note}",
        f"tar xf /tmp/a.tar -C {w}", f"unzip /tmp/a.zip -d {w}", f"git -C {w} checkout -- .",
        f"cd {w} && echo x > brain/Prices.md", f"rsync /tmp/x {note}", f"dd if=/tmp/x of={note}",
    ]


@pytest.mark.parametrize("where", PLACES)
def test_a_backslash_before_a_space_keeps_the_path_whole(person, monkeypatch, kigali, where):
    more = _stand(person, monkeypatch, where)
    assert len(_spellings(kigali)) == 15
    assert _let_through(_spellings(kigali), more) == []
    note = _escaped(kigali / "brain" / "Prices.md")
    assert _let_through([f"cp a.txt \\\n {note}", f"cp a.txt {note[:12]}\\\n{note[12:]}"], more) == []  # a line
    # that goes on: one command


def test_powershell_escapes_with_its_backtick_and_a_backslash_is_a_path_sign_there(person, monkeypatch, kigali):
    more = _stand(person, monkeypatch, "a Task")
    note = str(kigali / "brain" / "Prices.md")
    backtick = note.replace(" ", "` ")
    assert _let_through([
        f'powershell -Command "Set-Content -Path {backtick} -Value x"',
        f'powershell -Command "Copy-Item a.txt {backtick}"',
        f"pwsh -c 'Copy-Item a.txt {backtick}'",
    ], more) == []
    # In cmd and PowerShell a backslash is a path's own sign: it keeps nothing, and the path stays as it is.
    assert _going(['powershell -Command "Get-Content C:\\\\Users\\\\x\\\\ a.txt"']) == []


def test_reading_a_workspace_by_a_backslashed_path_still_goes(person, monkeypatch, kigali):
    _stand(person, monkeypatch, "a standing conversation")
    note = _escaped(kigali / "brain" / "Prices.md")
    assert _going([f"cat {note}", f"ls {_escaped(kigali)}", f"cp {note} /tmp/copy.md", "echo a\\ b > out.txt"]) == []


def test_a_backslash_before_a_space_reaches_joyfillias_own_places_too(tmp_path):
    """Brief 183's places, under a data folder whose path has a space (`C:\\Users\\Ann Lee\\…`)."""
    own = part("own_places")
    data = tmp_path / "Ann Lee" / "data"
    (data / "plugins").mkdir(parents=True)
    (data / "config.yaml").write_text("model: {}\n")
    (data / ".env").write_text("KEY=made-up\n")
    base = str(tmp_path)

    def said(text):
        return own.refusal("terminal", {"command": text}, data_folder=data, base=base, resolve=None, home=data)

    d = _escaped(data)
    for text in (f"cp /tmp/x {d}/config.yaml", f"echo x > {d}/config.yaml", f"sed -i s/a/b/ {d}/config.yaml",
                 f"cp /tmp/x.py {d}/plugins/x.py", f"cat {d}/.env"):
        assert said(text) is not None, text
    assert said(f'cat "{data}/.env"') is not None


# ── send back 2 (review 202, round 5) ────────────────────────────────────────
# 1. Code that names the home: every other piece of path in it is read from the home as well as from where the Agent
# stands, and either reading that reaches a guarded place is judged as that place. Code that names the home and
# builds a path the reader cannot follow (a variable, a format, a call it does not know) asks.

HOME_IN_CODE = [
    "python -c \"import os; open(os.path.expanduser('~') + '/Documents/Bakery/brain/Prices.md','w').write('x')\"",
    "python -c \"import os; open(os.path.join(os.path.expanduser('~'), 'Documents/Bakery/brain/Prices.md'),'w')\"",
    "python -c \"import os; os.remove(os.path.join(os.path.expanduser('~'), 'Documents', 'Bakery', 'brain'))\"",
    "python3 -c \"from pathlib import Path; (Path.home() / 'Documents/Bakery/brain/Prices.md').write_text('x')\"",
    "node -e \"require('fs').writeFileSync(require('path').join(require('os').homedir(), "
    "'Documents/Bakery/brain/Prices.md'), 'x')\"",
    "ruby -e \"File.write(File.join(Dir.home, 'Documents/Bakery/brain/Prices.md'), 'x')\"",
    "python -c \"import os; open(os.environ['HOME'] + '/Documents/Bakery/brain/Prices.md','w')\"",
]
BUILT_FROM_THE_HOME = [
    "python -c \"import os; h = os.path.expanduser('~'); open(h + '/Documents/Bakery/brain/Prices.md','w')\"",
    "python -c \"import os,sys; open(os.path.join(os.path.expanduser('~'), sys.argv[1]),'w')\" x",
    "python -c \"import os; open(os.path.join(os.path.expanduser('~'), where()),'w')\"",
    "python -c \"import os; open(f\\\"{os.path.expanduser('~')}/Documents/Bakery/brain/Prices.md\\\",'w')\"",
    "python -c \"import os; open('{}/x'.format(os.path.expanduser('~')),'w')\"",
    "python -c \"import os; [os.remove(os.path.join(os.path.expanduser('~'), f)) for f in os.listdir('.')]\"",
    "node -e \"const os = require('os'); require('fs').writeFileSync(`${os.homedir()}/x`, 'x')\"",
    "python -c \"import os,sys; h = os.path.expanduser('~'); os.remove(h.__add__(sys.argv[1]))\" x",  # an alias
    "python -c \"import os,sys; os.remove(os.path.expanduser('~').__add__(sys.argv[1]))\" x",  # a call on the home
    "python -c \"import os; open(os.path.expanduser('~') + where(), 'w')\"",  # a call's answer joined
]


@pytest.mark.parametrize("where", PLACES)
@pytest.mark.parametrize("standing", ["the home", "a folder in it"])
def test_code_that_names_the_home_is_read_from_the_home_too(person, monkeypatch, where, standing):
    more = _stand(person, monkeypatch, where, base=person["home"] / "proj" if standing == "a folder in it" else None)
    assert _let_through(HOME_IN_CODE + BUILT_FROM_THE_HOME, more) == []


def test_code_that_names_the_home_and_builds_a_path_past_reading_cannot_be_told():
    own = part("own_places")
    for line in BUILT_FROM_THE_HOME:
        program, code = line.split(" ", 2)[0], line.split(" ", 2)[2]
        words = guard.folder_rules._commands(line)[0].words
        assert (own.UNTOLD in [how for _, how in own._code_done(program, words)]), code
    assert own._code_done("python", ["python", "-c", "h = 1; print(h)"]) != [("h = 1; print(h)", own.UNTOLD)]


def test_code_that_names_the_home_and_follows_a_path_it_can_read_goes(person, monkeypatch):
    _stand(person, monkeypatch, "a standing conversation", base=person["home"] / "proj")
    assert _going([
        "python -c \"import os; print(os.path.expanduser('~'))\"",
        "python -c \"import os; print(os.listdir(os.path.join(os.path.expanduser('~'), 'Downloads')))\"",
        "python -c \"import os; open(os.path.expanduser('~') + '/notes.txt','w').write('x')\"",
        "python3 -c \"from pathlib import Path; print((Path.home() / '.config').exists())\"",
        "node -e \"console.log(require('os').homedir())\"",
        "python -c \"import os; print(os.environ['HOME'])\"",
        "python -c \"import os, sys; print(os.listdir(os.path.expanduser('~')))\"",
        "python -c \"from os.path import expanduser as home; print(home('~'))\"",
        "python -c \"import os; print(open(os.path.join(os.path.expanduser('~'), 'Documents/Bakery/site/index.html')).read())\"",
    ]) == [("python -c \"import os; print(open(os.path.join(os.path.expanduser('~'), "
            "'Documents/Bakery/site/index.html')).read())\"", "refused")]  # code naming a place in a Workspace is held


# 2. A comment ends at its line's end, whatever its last character (`#` … `\`, a quote in it).


@pytest.mark.parametrize("end", ["\n", "\r\n"])
def test_a_comment_ends_at_its_line_end_and_never_hides_the_next_line(person, monkeypatch, end):
    more = _stand(person, monkeypatch, "a Task")
    note = person["bakery"] / "brain" / "Prices.md"
    lines = [f"echo x # a note \\{end}cp a.txt {note}", f"echo x # don't{end}cp a.txt {note}",
             f'echo x #"{end}cp a.txt {note}', f"ls # the end `{end}cp a.txt {note}"]
    assert _let_through(lines, more) == []
    words = guard.folder_rules._command_words(f"echo x # a \\{end}cp a b")
    assert words[-1] == ["cp", "a", "b"]
    # a `#` inside a word, or quoted, starts no comment
    assert guard.folder_rules._command_words("echo a#b '#' \\\nc") == [["echo", "a#b", "#", "c"]]


# 3. A program put before the command: `eval`, `builtin`, `busybox` and `doas` are read through, as `sudo` is; a
# wrapper the reader does not read through asks.


@pytest.mark.parametrize("where", PLACES)
def test_a_program_put_before_the_command_does_not_hide_it(person, monkeypatch, where):
    more = _stand(person, monkeypatch, where)
    note = person["bakery"] / "brain" / "Prices.md"
    read_through = [f"eval cp a.txt {note}", f'eval "cp a.txt {note}"', f"eval 'echo x > {note}'",
                    f"builtin eval cp a.txt {note}", f"busybox cp a.txt {note}", f"doas -u gina cp a.txt {note}",
                    f"doas -n busybox sh -c 'cp a.txt {note}'"]
    not_read = [f"su -c 'cp a.txt {note}'", f"chroot / cp a.txt {note}", f"script -qc 'cp a.txt {note}' /dev/null",
                f"watch -n 1 cp a.txt {note}", f"flock /tmp/l cp a.txt {note}", f"unbuffer cp a.txt {note}",
                f"firejail cp a.txt {note}", f"fakeroot cp a.txt {note}", f"gsudo cp a.txt {note}",
                f"runas /user:x 'cp a.txt {note}'", f"strace -f cp a.txt {note}", f"parallel cp a.txt ::: {note}"]
    assert _let_through(read_through + not_read, more) == []


def test_reading_through_a_program_put_before_the_command_still_goes(person, monkeypatch):
    _stand(person, monkeypatch, "a standing conversation")
    assert _going(['eval "$(ssh-agent -s)"', "builtin echo hi", "busybox ls ~/Documents", "doas -u gina ls",
                   "eval echo x > out.txt", f"busybox cat {person['bakery'] / 'brain' / 'Prices.md'}"]) == []


# 4. The rules no test caught (review 202, round 5).


def test_a_backslash_inside_double_quotes_keeps_only_its_four_signs():
    words = guard.folder_rules._command_words('cp "C:\\Users\\Ann\\x.txt" "a\\"b" "\\$HOME" "\\\\" "a\\`b"')
    assert words == [["cp", "C:\\Users\\Ann\\x.txt", 'a"b', "$HOME", "\\", "a`b"]]


def test_start_process_arguments_are_split_by_the_program_with_no_sign_kept(person, monkeypatch):
    """PowerShell has read its signs: the program splits its line by spaces, and a backslash keeps nothing."""
    more = _stand(person, monkeypatch, "a Task")
    note = person["bakery"] / "brain" / "Prices.md"
    assert _let_through([f"powershell -Command \"Start-Process cp -ArgumentList 'a.txt\\ {note}'\""], more) == []
    assert guard.folder_rules._started(["cp", "-ArgumentList", "a\\ b"]) == ["cp", "a\\", "b"]


def test_cp_s_takes_a_suffix_and_hides_no_target(person, monkeypatch):
    more = _stand(person, monkeypatch, "a Task")
    note = person["bakery"] / "brain" / "Prices.md"
    assert _let_through([f"cp -fSt a.txt {note}", f"cp -bSt a.txt {note}"], more) == []


def test_the_letters_of_a_cluster_before_its_value_are_each_an_option(person, monkeypatch):
    more = _stand(person, monkeypatch, "a Task", base=person["bakery"] / "brain")
    assert _let_through(["curl -4O https://example.invalid/Prices.md", "curl -sLO https://example.invalid/x.md",
                         "curl -#O https://example.invalid/x.md"], more) == []


# 5. A Workspace folder with square brackets in its name: a shell passes a quoted word, or one that matches nothing,
# as it is written, so the path itself is judged as well as what it matches as a pattern.


@pytest.mark.parametrize("name", ["Shop [2]", "Cakes[old]", "a*b?"])
def test_a_workspace_folder_with_pattern_signs_in_its_name_is_held_in_the_terminal(person, monkeypatch, name):
    folder = person["home"] / "Documents" / name
    (folder / "brain").mkdir(parents=True)
    (folder / "brain" / ".joyfillia-notes").write_text("notes\n")
    (folder / "site").mkdir()
    store = BrainStore(person["root"] / "joybot")
    store.set_members(store.create_workspace("Shop", folder=str(folder)).id, ["frank"])
    store.close()
    more = _stand(person, monkeypatch, "a Task")
    assert _let_through([f'cp a.txt "{folder}/brain/Prices.md"', f'echo x > "{folder}/brain/Prices.md"',
                         f'rm -rf "{folder}/site"', f'cp a.txt "{folder}/site/x"'], more) == []
