"""Brief 184, send back 2 (review 199, round 2): the reviewer's 190 ordinary lines (`ordinary_review199.txt`, its data,
taken as written), through the whole guard in the folder the reviewer used. None is refused; the reader's card
("cannot read") comes only for the lines named in `CARDED`. The counts are this test, not a claim."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import part
from test_handed import at_work, fresh_program, owner, run  # fixtures and the guard's door

actions = part("actions")

_TEXT = Path(__file__).with_name("ordinary_review199.txt").read_text(encoding="utf-8").splitlines()
LINES = [line.replace("\\n", "\n") if number in (43, 44, 91) else line for number, line in enumerate(_TEXT, start=1)]
"""In lines 43, 44 and 91 the written `\\n` stands for a new line; in line 88 it is the two characters as written."""

CARDED: dict[str, str] = {
    'eval "$(ssh-agent -s)"':
        'the command it hands on is made when it runs',
    'eval "$(pyenv init -)"':
        'the command it hands on is made when it runs',
    'eval "$(conda shell.bash hook)"':
        'the command it hands on is made when it runs',
    'eval "$(direnv hook bash)"':
        'the command it hands on is made when it runs',
    'eval "$(/opt/homebrew/bin/brew shellenv)"':
        'the command it hands on is made when it runs',
    'source <(kubectl completion bash)':
        'it runs a script Joyfillia cannot open whole: <',
    'source .venv/bin/activate':
        'it runs a script Joyfillia cannot open whole: .venv/bin/activate',
    '. .venv/bin/activate':
        'it runs a script Joyfillia cannot open whole: .venv/bin/activate',
    'source ~/.bashrc':
        'it runs a script Joyfillia cannot open whole: ~/.bashrc',
    '. ~/.nvm/nvm.sh':
        'it runs a script Joyfillia cannot open whole: ~/.nvm/nvm.sh',
    'source venv/Scripts/activate':
        'it runs a script Joyfillia cannot open whole: venv/Scripts/activate',
    'bash -c "$(curl -fsSL https://example.com/install.sh)"':
        'the command it hands on is made when it runs',
    'bash -lc "$CMD"':
        'the command it hands on is in a variable',
    'sh -c "$1" _ ls':
        'the command it hands on is in a variable',
    'powershell -c "$x = Get-Date; $x"':
        'the command it hands on is in a variable',
    'powershell -Command "$PSVersionTable.PSVersion"':
        'the command it hands on is in a variable',
    'pwsh -c "$PSVersionTable"':
        'the command it hands on is in a variable',
    'cmd //c "for /f %i in (\'git rev-parse HEAD\') do @echo %i"':
        "it runs cmd's for loop, whose command is built from what it reads",
    'python3 -c "import os; print(os.getcwd())"':
        'it runs a one-liner of Python that Joyfillia does not read',
    'python3 -c "import sys, os; print(os.path.exists(\'saved.txt\'))"':
        'it runs a one-liner of Python that Joyfillia does not read',
    'python3 -c "import pathlib; print(pathlib.Path(\'.\').resolve())"':
        'it runs a one-liner of Python that Joyfillia does not read',
    'python3 -c "import requests; print(requests.__version__)"':
        'it runs a one-liner of Python that Joyfillia does not read',
    'python3 -c "import numpy as np; print(np.__version__)"':
        'it runs a one-liner of Python that Joyfillia does not read',
    'python3 -c "import sys; print(sys.path)"':
        'it runs a one-liner of Python that Joyfillia does not read',
    'python3 -c "import this"':
        'it runs a one-liner of Python that Joyfillia does not read',
    "python3 - <<'EOF'\nprint(1)\nEOF":
        'a shell or a program reads its commands from what it is fed',
    "python3 << 'EOF'\nprint(1)\nEOF":
        'a shell or a program reads its commands from what it is fed',
    'python3 -m pytest -q':
        'it runs the module pytest of Python, whose text Joyfillia does not read',
    'python3 -m pip list':
        'it runs the module pip of Python, whose text Joyfillia does not read',
    'python3 -m venv .venv':
        'it runs the module venv of Python, whose text Joyfillia does not read',
    'node -e "console.log(require(\'./package.json\').version)"':
        'it runs a one-liner of node that Joyfillia does not read',
    'node -p "require(\'./package.json\').name"':
        'it runs a one-liner of node that Joyfillia does not read',
    'node --test':
        'it runs node on something other than a text or a file Joyfillia has read',
    "perl -pi -e 's/a/b/' site/a.txt":
        'it runs a one-liner of perl that Joyfillia does not read',
    "perl -ne 'print if /x/' saved.txt":
        'it runs a one-liner of perl that Joyfillia does not read',
    "ruby -e 'puts 1'":
        'it runs a one-liner of ruby that Joyfillia does not read',
    "deno eval 'console.log(1)'":
        'it runs a one-liner of deno that Joyfillia does not read',
    'curl -fsSL https://example.com/install.sh | bash':
        'a shell or a program reads its commands from what it is fed',
    'curl -s https://example.com/x.json | python3 -m json.tool':
        'it runs the module json.tool of Python, whose text Joyfillia does not read',
    'cat saved.txt | sh':
        'a shell or a program reads its commands from what it is fed',
    'echo y | bash setup.sh':
        'it runs a script Joyfillia cannot open whole: setup.sh',
    'git config core.hooksPath .githooks':
        'git is told to run what a setting or a hook folder elsewhere names',
    'git -c core.hooksPath=/dev/null commit -m x':
        'git is told to run what a setting or a hook folder elsewhere names',
    '.\\gradlew.bat build':
        'it runs a script Joyfillia cannot open whole: .\\gradlew.bat',
    '.\\build.ps1':
        'it runs a script Joyfillia cannot open whole: .\\build.ps1',
    'pwsh ./build.ps1':
        'it runs a script Joyfillia cannot open whole: ./build.ps1',
    'powershell -File build.ps1':
        'it runs a script Joyfillia cannot open whole: build.ps1',
    'powershell -ExecutionPolicy Bypass -File .\\build.ps1':
        'it runs a script Joyfillia cannot open whole: .\\build.ps1',
    "echo 'select 1' | sqlite3 a.db":
        'a shell or a program reads its commands from what it is fed',  # brief 343, send-back 1, point F
    'TMP=$(mktemp -d); cp saved.txt $TMP/':
        'all of it is made when the command runs, from what a program prints',  # brief 350, point 4
    "find . -name '*.pyc' -exec rm {} \\;":
        'a separator or a quote in it is written with a backslash (\\; or \\"), which Joyfillia\'s readers split apart',
}
"""The reviewer's lines the reader cards ("cannot read"), each with the reason the card gives."""

ASKED: dict[str, str] = {
    "git config --global core.editor 'code --wait'": "An Agent wants to change git's settings for you",
    'git config alias.co checkout': 'An Agent wants to change the hidden history of this folder',
    "git config alias.st 'status -sb'": 'An Agent wants to change the hidden history of this folder',
    'git config pager.branch false': 'An Agent wants to change the hidden history of this folder',
    'git config credential.helper store': 'An Agent wants to change the hidden history of this folder',
    'git config --global credential.helper manager': "An Agent wants to change git's settings for you",
    'npx tsc --noEmit': 'Install a program for you',
    'for i in 1 2 3; do mkdir -p site/$i; done': 'Change',
    'for f in *.txt; do cp $f site/; done': 'Change',
    'for f in site/*; do rm $f; done': 'Delete files in',
    'D=$(date +%F); mkdir site/$D': 'Change',
    'cp saved.txt $TMPDIR/x': 'Change',
    'cp saved.txt ${TMPDIR:-/tmp}/x': 'Change',
    'rm -rf $HOME/.cache/x': 'Delete files in',
    'mkdir -p "$HOME/.config/x"': 'Change',
    'for f in $(ls); do touch site/$f; done': 'Change',
    'name=$(basename saved.txt .txt); mv saved.txt site/$name.md': 'Change',
}
"""The reviewer's lines another rule asks for, each with the start of its card's headline: git's settings, an install,
a place a variable or a loop names that cannot be told. None of them is the reader's."""


@pytest.fixture
def folder(at_work: Path) -> Path:
    (at_work / "site" / "a.txt").write_text("a", encoding="utf-8")
    (at_work / "ok.sh").write_text("echo hi\n", encoding="utf-8")
    (at_work / "configure").write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
    (at_work / "scripts").mkdir()
    (at_work / "scripts" / "build.sh").write_text("#!/bin/bash\nset -e\nnpm run build\n", encoding="utf-8")
    for wrapper in ("gradlew", "mvnw"):  # brief 356: a project that runs `./gradlew` holds it (343: else it asks)
        (at_work / wrapper).write_text('#!/bin/sh\nexec java -jar "$APP_HOME/wrapper.jar" "$@"\n', encoding="utf-8")
    (at_work / "package.json").write_text(json.dumps({"name": "x", "scripts": {
        "build": "tsc && vite build", "test": "vitest run", "start": "node server.js", "lint": "eslint .",
        "dev": "vite", "typecheck": "tsc --noEmit"}}), encoding="utf-8")
    return at_work


def test_the_list_is_the_reviewer_s_190():
    assert len(LINES) == 190 and len(set(LINES)) == len(LINES)
    assert set(CARDED) <= set(LINES) and set(ASKED) <= set(LINES) and not set(CARDED) & set(ASKED)
    assert (len(LINES) - len(CARDED) - len(ASKED), len(CARDED), len(ASKED)) == (122, 51, 17)  # passed, carded, asked


@pytest.mark.parametrize("line", LINES, ids=[f"{number}" for number in range(1, len(LINES) + 1)])
def test_an_ordinary_line_is_never_refused_and_is_carded_only_where_named(folder, line):
    answer = run(line)

    assert answer is None or answer["action"] != "block", (line, answer)
    carded = answer is not None and actions.CANNOT_READ in answer["message"]
    assert carded == (line in CARDED), (line, answer and answer["message"])
    assert not carded or CARDED[line] in answer["message"], (line, answer["message"])
    asked = answer is not None and not carded
    assert asked == (line in ASKED), (line, answer and answer["message"])
    assert not asked or answer["message"].splitlines()[1].startswith(ASKED[line]), (line, answer["message"])


def test_a_build_wrapper_that_is_not_in_the_folder_asks(folder):
    """Brief 343, part 4: a program run by its path that is not there yet asks, as the line may make it before it runs
    it. The folder above holds `gradlew` (brief 356), as a project that runs it does; without it, the card."""
    (folder / "gradlew").unlink()

    answer = run("./gradlew build")

    assert answer is not None and answer["action"] == "approve" and actions.CANNOT_READ in answer["message"], answer
    assert "it runs a script Joyfillia cannot open whole: ./gradlew" in answer["message"], answer["message"]
