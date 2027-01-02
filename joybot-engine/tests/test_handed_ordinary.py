"""Brief 184, send backs 1 and 2 (review 199): ordinary work through the whole guard. Nothing ordinary is refused
outright, and the reader's card ("cannot read") comes only for the lines named in `CARDED`, with the reason it gives."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest
from conftest import part
from test_handed import at_work, fresh_program, owner, run, whole  # fixtures and the guard's door

actions = part("actions")
guard = part("guard")

ORDINARY = [
    # The reviewer's named lines (review 199, 9).
    'eval "$(ssh-agent -s)"', 'eval "$(pyenv init -)"', "bash -c '(cd site && ls)'", 'bash -c "$HOME/bin/tool -v"',
    'powershell -c "$x = Get-Date; $x"', "powershell -Command \"$ErrorActionPreference='Stop'; npm run build\"",
    'powershell -c "(Get-Content saved.txt).Length"', 'cmd //c "%ProgramFiles%\\Git\\bin\\git.exe" status',
    'cmd //c "(echo a & echo b)"', "source .venv/bin/activate", ". .venv/bin/activate",
    "source .venv/bin/activate && python -m pytest -q", 'python3 -c "import re; print(re.sub(\'a\', \'b\', \'abc\'))"',
    'python3 -c "import datetime; print(datetime.datetime.now().isoformat())"', "python3 -c \"print('x'.encode())\"",
    'python3 -c "import os; print(os.getcwd())"', 'python3 -c "import pathlib; print(pathlib.Path.cwd())"',
    "python3 - <<'EOF'\nprint(1)\nEOF", 'node -e "console.log(process.cwd())"', "node -p \"require('os').platform()\"",
    'node -e "console.log(1 + 2)"', "perl -pi -e 's/a/b/' saved.txt", "cat build.sh | sh", "cat build.sh | bash",
    'cmd //c "for %i in (*.txt) do type %i"', "for f in *.txt; do echo $f; done", "for f in *.txt; do wc -l \"$f\"; done",
    # Looking around.
    "ls", "ls -la", "ls site", "dir", "pwd", "cd site && ls", "cat saved.txt", "head -n 5 saved.txt",
    "tail -n 20 saved.txt", "wc -l saved.txt", "grep -rn kept .", "rg kept", "find . -name '*.txt'",
    "find . -type f | head", "tree -L 2", "du -sh .", "stat saved.txt", "file saved.txt", "which python",
    "where python", "type saved.txt", "Get-ChildItem", "Get-ChildItem -Recurse -Filter *.txt", "Get-Content saved.txt",
    "Get-Location", "Test-Path saved.txt", "Select-String -Path saved.txt -Pattern kept", "sort saved.txt | uniq",
    "cat saved.txt | grep kept | wc -l", "echo $PATH", "echo $HOME", "echo %PATH%", "echo hi", "printf '%s\\n' a b",
    "date", "whoami", "hostname", "uname -a", "env | sort", "set | findstr PATH", "python --version",
    "python3 --version", "node --version", "npm --version", "pnpm -v", "yarn --version", "git --version",
    # git, here.
    "git status", "git status --short", "git log --oneline -5", "git diff", "git diff --stat", "git branch",
    "git branch -a", "git show HEAD --stat", "git add saved.txt", "git add -A", "git commit -m \"save work\"",
    "git stash list", "git remote -v", "git rev-parse HEAD", "git log --format=%H -1", "git blame saved.txt",
    "git config user.name", "git init", "git checkout -b feature", "git switch -c feature", "git tag",
    # Making and changing files inside the folder.
    "mkdir -p site/css", "mkdir build", "touch site/index.html", "cp saved.txt site/copy.txt",
    "mv site/copy.txt site/moved.txt", "echo hello > site/a.txt", "echo more >> site/a.txt",
    "cat saved.txt > site/b.txt", "tee site/c.txt < saved.txt", "sed -n '1p' saved.txt", "sed 's/a/b/' saved.txt",
    "New-Item -ItemType Directory site/x", "Set-Content site/d.txt hello", "Copy-Item saved.txt site/e.txt",
    "Out-File -FilePath site/f.txt -InputObject hi", "X=site; touch $X/a.txt", "X=site/a.txt; cp saved.txt $X",
    "export OUT=site; mkdir -p $OUT/css", "cd site; X=a.txt; touch $X", "touch $PWD/site/a.txt",
    # A project's scripts and installs (a quiet package.json).
    "npm run build", "npm test", "npm start", "npm install", "npm ci", "npm run lint", "npm run build -- --watch",
    "yarn", "yarn build", "yarn test", "pnpm build", "pnpm test", "pnpm install", "npx tsc --noEmit", "npm ls",
    "npm outdated", "npm view left-pad", "npm run build && npm test", "npm test 2>&1 | tee site/test.log",
    "npm run build > site/build.log", "npm install && npm run build",
    # Python and node programs, as a program (what they run is not read: named as not covered).
    "python main.py", "python3 -m pytest -q", "python -m pip list", "python -m venv .venv2", "python -m http.server 8000",
    "pip list", "pip show requests", "pip freeze", "node app.js", "node --test", "deno run app.ts", "ruby app.rb",
    "go build ./...", "go test ./...", "cargo build", "cargo test", "make", "make test", "dotnet build", "java -version",
    # Shells handed a line.
    "bash -c 'ls -la'", "bash -lc 'git status'", "sh -c 'echo hi'", 'cmd //c "dir"', 'cmd /c "echo hi"',
    'powershell -NoProfile -Command "Get-ChildItem"', 'pwsh -c "Get-Date"', 'powershell -c "Get-Process | Select -First 3"',
    "bash build.sh", "sh build.sh", "./build.sh", "bash <<< 'ls'", "bash -c 'X=site; touch $X/a.txt'",
    'echo "$(date)"', 'echo "today is $(date +%F)"', "echo \"files: `ls | wc -l`\"", "ls $(pwd)",
    'git commit -m "build $(date +%F)"', "time npm test", "timeout 60 npm test", "nohup python main.py",
    "env NODE_ENV=production npm run build", "NODE_ENV=production npm run build", "xargs -n1 echo < saved.txt",
    "find . -name '*.txt' -exec wc -l {} \\;", "git -c core.pager=cat log -1", "ssh-keygen -l -f key.pub",
    # Long lines and quoting.
    "echo 'it''s'", 'echo "a \\"quoted\\" word"', "echo hi # a note", "ls # what is here", "grep -n '#' saved.txt",
    'echo "#not a comment"', "curl -s http://localhost:3000/health", "curl -I http://127.0.0.1:8000",
]
"""Ordinary lines, the reviewer's named ones first (review 199, 9)."""

CARDED = {
    'eval "$(ssh-agent -s)"':
        'the command it hands on is made when it runs',
    'eval "$(pyenv init -)"':
        'the command it hands on is made when it runs',
    'powershell -c "$x = Get-Date; $x"':
        'the command it hands on is in a variable',
    'source .venv/bin/activate':
        'the command it hands on is made when it runs',
    '. .venv/bin/activate':
        'the command it hands on is made when it runs',
    'source .venv/bin/activate && python -m pytest -q':
        'the command it hands on is made when it runs',
    'python3 -c "import os; print(os.getcwd())"':
        'it runs a one-liner of Python that Joyfillia does not read',
    'python3 -c "import pathlib; print(pathlib.Path.cwd())"':
        'it runs a one-liner of Python that Joyfillia does not read',
    "python3 - <<'EOF'\nprint(1)\nEOF":
        'a shell or a program reads its commands from what it is fed',
    "perl -pi -e 's/a/b/' saved.txt":
        'it runs a one-liner of perl that Joyfillia does not read',
    'cat build.sh | sh':
        'a shell or a program reads its commands from what it is fed',
    'cat build.sh | bash':
        'a shell or a program reads its commands from what it is fed',
    'npm install && npm run build':
        'the same command changes package.json before it runs it',
    'python3 -m pytest -q':
        'it runs the module pytest of Python, whose text Joyfillia does not read',
    'python -m pip list':
        'it runs the module pip of Python, whose text Joyfillia does not read',
    'python -m venv .venv2':
        'it runs the module venv of Python, whose text Joyfillia does not read',
    'python -m http.server 8000':
        'it runs the module http.server of Python, whose text Joyfillia does not read',
    'node --test':
        'it runs node on something other than a text or a file Joyfillia has read',
    "bash <<< 'ls'":
        'a shell or a program reads its commands from what it is fed',
    "find . -name '*.txt' -exec wc -l {} \\;":
        'a separator or a quote in it is written with a backslash (\\; or \\"), which Joyfillia\'s readers split apart',
}
"""The ordinary lines the reader cards, each with its reason. Lines that only read are here only for a one-liner
whose language is not read, or (send back 2, review 199 round 2: a line passes only on a proof) for a program the
reader cannot prove it read whole: fed, `-m`, a line made when it runs, a file changed before it runs. More cards is the
accepted cost of that round; a refusal is not."""

ASKED = {"npx tsc --noEmit": "Install a program for you"}
"""The ordinary lines another rule asks for, with the start of its card's headline: `npx` may fetch the program."""


@pytest.fixture
def project(at_work: Path) -> Path:
    (at_work / "package.json").write_text(json.dumps({"name": "x", "scripts": {
        "build": "echo built", "test": "echo tested", "start": "echo started", "lint": "echo linted",
        "postinstall": "echo installed"}}), encoding="utf-8")
    (at_work / "build.sh").write_text("echo building\nls\n", encoding="utf-8")
    activate = next((place for place in (Path(sys.prefix) / "Scripts" / "activate", Path(sys.prefix) / "bin" / "activate")
                     if place.is_file()), None)
    (at_work / ".venv" / "bin").mkdir(parents=True)
    (at_work / ".venv" / "bin" / "activate").write_text(
        activate.read_text(encoding="utf-8") if activate else "export VIRTUAL_ENV=.venv\n", encoding="utf-8")
    return at_work


@pytest.mark.parametrize("line", ORDINARY)
def test_199_ordinary_work_is_not_refused_and_is_carded_as_unread_only_where_named(project, line):
    answer = run(line)

    assert answer is None or answer["action"] != "block", (line, answer)
    unread = answer is not None and actions.CANNOT_READ in answer["message"]
    assert unread == (line in CARDED), (line, answer and answer["message"])
    asked = answer is not None and not unread
    assert asked == (line in ASKED), (line, answer and answer["message"])
    assert not asked or answer["message"].splitlines()[1].startswith(ASKED[line]), (line, answer["message"])
    assert not unread or CARDED[line] in answer["message"], (line, answer["message"])


@pytest.fixture
def task_folder(project: Path, root: Path, monkeypatch) -> Path:
    """The same project in the folder of a Mission's Task, with Shema at work on it (brief 407)."""
    folder = Path(part("task_folders").make(1, ["Build the site"], data_folder=root)[0])
    shutil.copytree(project, folder, dirs_exist_ok=True)
    store = part("store").BrainStore(root / "joybot")
    store.write(lambda db: part("mission_books")._record_folders(db, {"t_407": str(folder)}, "2027-01-02T00:00:00Z"))
    store.close()
    monkeypatch.setenv("HERMES_KANBAN_TASK", "t_407")
    monkeypatch.setattr(guard.folder_rules, "hermes_base", lambda task_id: str(folder))
    monkeypatch.setattr(guard.folder_rules, "hermes_resolve", lambda task_id: whole(str(folder)))
    return folder


def test_407_ordinary_work_in_a_tasks_folder_is_answered_as_if_the_rule_were_not_there(task_folder, monkeypatch):
    answers = [run(line) for line in ORDINARY]
    monkeypatch.setattr(guard.own_rules, "task_verdict", lambda *args, **more: None)
    before = [run(line) for line in ORDINARY]

    assert [(line, now, then) for line, now, then in zip(ORDINARY, answers, before) if now != then] == []


def test_199_the_named_cards_are_ordinary_lines():
    assert set(CARDED) <= set(ORDINARY) and set(ASKED) <= set(ORDINARY)
    assert (len(ORDINARY) - len(CARDED) - len(ASKED), len(CARDED), len(ASKED)) == (170, 20, 1)  # passed, carded, asked
