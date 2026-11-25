"""Brief 184, send back 2 (review 199, round 2): a line passes only on a proof, and everything else asks. Each line
here is the reviewer's, or one of its kind. An interpreter runs only a literal the reader has read whole; a file run
after the same line may have written it asks; a project's script runs only in the forms the reader proves."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from conftest import part
from test_handed import at_work, fresh_program, owner, run  # fixtures and the guard's door

actions = part("actions")
handed = part("handed")


def _o(owner: Path) -> str:
    return str(owner).replace("\\", "/")


def _asks(command: str) -> dict:
    answer = run(command)
    assert answer is not None, command
    return answer


def _carded(command: str) -> dict:
    """It asks on the reader's card: not passed, not refused without a card."""
    answer = _asks(command)
    assert answer["action"] == "approve", (command, answer)
    assert actions.CANNOT_READ in answer["message"], (command, answer["message"])
    return answer


def _package(place: Path, scripts: dict) -> None:
    (place / "package.json").write_text(json.dumps({"name": "x", "scripts": scripts}), encoding="utf-8")


# ── 1. A program for an interpreter: a literal read whole, or it asks ───────────────────────────────────────────


@pytest.mark.parametrize("command", [
    # Block A: a script fed to a shell.
    "cat evil.sh | bash", "cat evil.sh | sh", "cat evil.sh | sudo bash", "cat evil.sh | env bash",
    "cat evil.sh | bash -s", "cat evil.sh | dash", "(cat evil.sh | bash)", "cat ok.sh | sh",
    # Round 1's should-fix 8: fed shells.
    "echo 'cp saved.txt {o}/t' | (bash)", "echo 'cp saved.txt {o}/t' | {{ bash; }}", "echo 'cp saved.txt {o}/t' |& bash",
    "echo 'cp saved.txt {o}/t' | . /dev/stdin", "echo 'cp saved.txt {o}/t' | xargs -I@ bash -c @",
    # Block 2: stdin by any name, and -m.
    "python3 /dev/stdin <<< \"import shutil; shutil.copy('saved.txt', '{o}/t')\"",
    "echo \"import shutil\" | python3 /dev/stdin", "python3 /dev/fd/0 <<'EOF'\nimport shutil\nEOF",
    "python3 -m asyncio <<< \"import shutil\"", "{{ python3; }} <<'EOF'\nimport shutil\nEOF",
    "(python3) <<'EOF'\nimport shutil\nEOF", "bash <<< 'cp saved.txt {o}/t'", "python3 - <<'EOF'\nprint(1)\nEOF",
    "bash <<'EOF'\nls\nEOF", "python3 -m pytest -q", "bash", "python3", "node", "bash < ok.sh", "bash -v", "python3 -v",
    # Round 2, 7: a variable as the program's name.
    "C=cp; $C saved.txt {o}/t", "$BASH -c \"cp saved.txt {o}/t\"", "sh -c 'exec \"$@\"' sh cp saved.txt {o}/t",
])
def test_round2_an_interpreter_given_anything_but_a_literal_it_read_asks_on_a_card(at_work, owner, command):
    (at_work / "evil.sh").write_text(f"cp saved.txt {_o(owner)}/t\n", encoding="utf-8")
    (at_work / "ok.sh").write_text("echo hi\n", encoding="utf-8")

    _carded(command.format(o=_o(owner)))


@pytest.mark.parametrize("command", [
    "bash -c 'ls'", "bash -lc 'git status'", "sh -c 'echo hi'", "bash ok.sh", "./ok.sh", "source ok.sh",
    "python3 -c \"print(1)\"", "python3 main.py", "python3 -u main.py --name x", "node app.js",
    "node -e \"console.log(process.version)\"", "python3 --version", "node --version", "ruby app.rb", "bash --version",
    "ruby -v", "perl -v", "php -v", "node --check app.js",
    'powershell -NoProfile -Command "Get-ChildItem"',
])
def test_round2_an_interpreter_given_a_literal_it_read_runs_unasked(at_work, command):
    (at_work / "ok.sh").write_text("echo hi\n", encoding="utf-8")
    for name in ("main.py", "app.js", "app.rb"):
        (at_work / name).write_text("print(1)\n", encoding="utf-8")

    assert run(command) is None, command


@pytest.mark.parametrize("command", ["bash {o}/x.sh", "python3 {o}/x.py", "node {o}/x.js", "bash lib", "python3 lib"])
def test_round2_a_program_file_outside_the_folder_or_not_a_plain_file_asks(at_work, owner, command):
    for name in ("x.sh", "x.py", "x.js"):
        (owner / name).write_text("echo hi\n", encoding="utf-8")
    (at_work / "lib").mkdir()

    _asks(command.format(o=_o(owner)))


def test_round2_a_path_that_is_no_plain_file_is_never_opened(at_work, monkeypatch):
    # Caught on every system: the look comes before the opening (a pipe with a name is never opened, review 199).
    (at_work / "lib.sh").mkdir()
    opened = []
    real = os.open
    monkeypatch.setattr(handed.os, "open", lambda path, *a, **k: opened.append(path) or real(path, *a, **k))

    assert handed.untold("bash lib.sh", str(at_work))
    assert opened == []


# ── 6. The rules no other test catches ──────────────────────────────────────────────────────────────────────────


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="a pipe with a name is made only on Linux and macOS")
def test_round2_a_pipe_with_a_name_as_the_program_file_asks_and_is_never_opened(at_work):
    os.mkfifo(at_work / "main.py")  # opening it would wait for a writer: the guard would hang

    assert handed.untold("python3 main.py", str(at_work))
    assert handed.untold("bash main.py", str(at_work))


def test_round2_a_program_file_on_another_computer_asks_and_is_never_looked_at(at_work, monkeypatch):
    # Caught on every system: the network test comes before any look (on Linux `//host` is a local path, so the
    # place on another computer is stood in for here; the Windows test below uses a real one).
    looked = []
    real = os.stat
    monkeypatch.setattr(handed, "_on_network", lambda path: "far" in path)
    monkeypatch.setattr(handed.os, "stat", lambda path, *a, **k: looked.append(str(path)) or real(path, *a, **k))

    assert handed.untold("python3 far/x.py", str(at_work))
    assert [path for path in looked if "far" in path] == []


@pytest.mark.skipif(os.name != "nt", reason="a path to another computer (\\\\host\\share) is Windows's")
def test_round2_a_program_file_on_a_windows_share_asks(at_work):
    assert handed.untold("python3 \\\\host\\share\\x.py", str(at_work))
    assert handed.untold("node //host/share/x.js", str(at_work))


def test_round2_an_install_may_change_the_project_so_a_script_run_after_it_asks(at_work):
    # `install` is proved to run only the install scripts it reads, not to write nothing: the dependencies it
    # fetches bring their own scripts and may rewrite package.json (review 199, round 2, 6).
    _package(at_work, {"build": "echo built", "postinstall": "echo done"})

    assert run("npm install") is None
    _carded("npm install && npm run build")
    _carded("npm ci; npm run build")


def test_round2_a_line_continued_with_a_backslash_in_a_script_is_read_whole(at_work, owner):
    (at_work / "cont.sh").write_text(f"cp saved.txt \\\n  {_o(owner)}/t\n", encoding="utf-8")

    _asks("bash cont.sh")


# ── 2. A file run after the same line may have written it ───────────────────────────────────────────────────────


@pytest.mark.parametrize("command", [
    "echo 'cp saved.txt {o}/t' >| ok.sh; bash ok.sh", "cat evil.sh > ok.s\\h; bash ok.sh", "cp evil.sh o\\k.sh; bash ok.sh",
    "cp evil.sh ~+/ok.sh; bash ok.sh", "cp -t. sub/ok.sh; bash ok.sh", "cp --target-directory=. sub/ok.sh; bash ok.sh",
    "sed -Ei 's/hi/x/' ok.sh; bash ok.sh", "sed --in-place 's/hi/x/' ok.sh; bash ok.sh", "sort -o ok.sh evil.sh; bash ok.sh",
    "awk '{{print > \"ok.sh\"}}' evil.sh; bash ok.sh", "cp alt.json pack\\age.json; npm run build",
    "echo 'import shutil' > e.py; python3 e.py", "git pull && bash ok.sh", "python3 gen.py; bash ok.sh",
    "make; npm run build", "bash ok.sh & cp evil.sh ok.sh", "rsync evil.sh ok.sh; ./ok.sh",
])
def test_round2_a_file_run_after_the_line_may_have_written_it_asks(at_work, owner, command):
    (at_work / "ok.sh").write_text("echo hi\n", encoding="utf-8")
    (at_work / "evil.sh").write_text(f"cp saved.txt {_o(owner)}/t\n", encoding="utf-8")
    (at_work / "sub").mkdir()
    (at_work / "sub" / "ok.sh").write_text(f"cp saved.txt {_o(owner)}/t\n", encoding="utf-8")
    (at_work / "gen.py").write_text("print(1)\n", encoding="utf-8")
    _package(at_work, {"build": "echo built"})
    (at_work / "alt.json").write_text(json.dumps({"scripts": {"build": f"cp saved.txt {_o(owner)}/t"}}), encoding="utf-8")

    _asks(command.format(o=_o(owner)))


@pytest.mark.parametrize("command", [
    "echo hi > site/a.txt; bash ok.sh", "ls && bash ok.sh", "mkdir -p site && bash ok.sh",
    "cp saved.txt site/x.txt && npm run build", "npm run build > site/build.log", "bash ok.sh; cp saved.txt ok.sh",
    "pwd; npm test", "bash ok.sh 2>&1; cp saved.txt ok.sh", "bash ok.sh >&2; cp saved.txt ok.sh",
    "bash ok.sh &> site/log; cp saved.txt ok.sh",
])
def test_round2_a_file_run_after_commands_proved_not_to_write_it_runs_unasked(at_work, command):
    (at_work / "ok.sh").write_text("echo hi\n", encoding="utf-8")
    _package(at_work, {"build": "echo built", "test": "echo tested"})

    assert run(command) is None, command


# ── 3. A project's script: only the forms the reader proves ─────────────────────────────────────────────────────


@pytest.mark.parametrize("command", [
    "npm run build -ws", "npm run -ws build", "npm run build -ws=true", "npm run --message build evil",
    "npm run build -prefix other", "npm run build --prefi other", "npm run build --w a", "npm run-s evil",
    "export npm_config_workspace=a; npm run build", "corepack yarn evil", "corepack npm run evil",
    "pnpm cp saved.txt {o}/t", "yarn node -e \"require('fs')\"", "pnpm node -e \"require('fs')\"",
    "npm --prefix other run build", "yarn --cwd other build", "pnpm --dir=other build", "npm run evil --foo",
    "$env:npm_config_workspace = 'a'; npm run build", "yarn nosuchscript", "npm create vite", "npm init x",
])
def test_round2_a_project_script_in_any_form_not_proved_asks(at_work, owner, command):
    bad = f"cp saved.txt {_o(owner)}/t"
    _package(at_work, {"build": "echo built", "evil": bad, "x": bad})
    (at_work / "other").mkdir()
    _package(at_work / "other", {"build": bad})

    _asks(command.format(o=_o(owner)))


@pytest.mark.parametrize("command", [
    "npm run build", "npm run build -- --watch", "npm test", "npm start", "yarn build", "yarn run build", "pnpm build",
    "pnpm run build", "npm --loglevel silent run build", "npm run build --if-present", "npm -s run build",
    "npm install", "npm i", "npm ci", "yarn", "yarn install", "pnpm install", "npm ls", "npm outdated", "npm view x",
    "npm --version", "pnpm -v", "npm init -y", "npm pkg set name=x",
])
def test_round2_a_project_script_in_a_proved_form_with_quiet_scripts_runs_unasked(at_work, command):
    _package(at_work, {"build": "echo built", "test": "echo tested", "start": "echo started", "postinstall": "echo done"})

    assert run(command) is None, command


# ── 4. A wrapper the reader does not unwrap with certainty ──────────────────────────────────────────────────────


@pytest.mark.parametrize("command", [
    "! cp saved.txt {o}/t", "while cp saved.txt {o}/t; do break; done", "until cp saved.txt {o}/t; do break; done",
    "sudo -H cp saved.txt {o}/t", "env -C {o} touch t", "env -iS \"cp saved.txt {o}/t\"", "flock lk cp saved.txt {o}/t",
    "flock lk -c 'cp saved.txt {o}/t'", "find . -exec true \\; -exec cp saved.txt {o}/t \\;", "time -o {o}/t ls",
    "wsl --cd {o} -- touch t", "sudo --chdir={o} touch t", "nice --made-up cp saved.txt {o}/t",
    "echo {o}/t | xargs cp saved.txt", "echo \\\" ; cp saved.txt {o}/t ; echo \\\"",
])
def test_round2_a_wrapper_is_unwrapped_with_certainty_or_asks(at_work, owner, command):
    _asks(command.format(o=_o(owner)))


@pytest.mark.parametrize("command", ["sudo -u me ls", "env -i ls", "nohup ls", "timeout 60 ls", "time ls",
                                     "xargs -n1 echo < saved.txt", "! true"])
def test_round2_a_wrapper_unwrapped_with_certainty_runs_unasked(at_work, command):
    assert run(command) is None, command


# ── 5. Ordinary work: a card, never a refusal without one; a certain variable is put in place ───────────────────


@pytest.mark.parametrize("command", ['bash -lc "$CMD"', 'sh -c "$1" _ ls', 'eval "$TIDY"', 'pwsh -c "$PSVersionTable"'])
def test_round2_a_line_held_in_a_variable_asks_on_a_card(at_work, command):
    _carded(command)


def test_round2_a_variable_set_to_a_literal_and_used_whole_is_put_in_place(at_work):
    assert run("out=site/out; mkdir -p $out && cp saved.txt $out/") is None


def test_round2_a_delete_fed_by_xargs_is_left_to_the_reader_of_deletes(at_work, owner):
    # `… | xargs rm`: the delete reader asks for a delete it cannot name, on its own card; the reader does not
    # cover it with its own (a write fed by xargs, `xargs cp`, asks on the reader's card: above).
    assert handed.untold("ls | xargs rm", str(at_work)) == ""
    assert handed.untold("ls | xargs cp a", str(at_work)) == handed.FED
    answer = _asks(f"cd {_o(owner)}; ls | xargs rm")
    assert answer["action"] == "approve" and actions.CANNOT_READ not in answer["message"], answer["message"]


def test_round2_a_percent_sign_alone_is_powershell_s_foreach_not_a_variable():
    assert handed.read(["%", "{", "$_.Name", "}"]).untold == ""
    assert handed.read(["%TOOL%", "saved.txt"]).untold == handed.IN_A_VARIABLE  # `%COMSPEC%` is read as cmd


# ── Mutations that survived the first run: each rule gets a test of its own ─────────────────────────────────────


def test_round2_a_shell_given_dev_stdin_reads_what_it_is_fed_and_looks_at_no_file(at_work, monkeypatch):
    looked = []
    real = os.stat
    monkeypatch.setattr(handed.os, "stat", lambda path, *a, **k: looked.append(str(path)) or real(path, *a, **k))

    assert handed.untold("bash /dev/stdin", str(at_work)) == handed.FED
    assert [path for path in looked if "stdin" in path] == []


@pytest.mark.parametrize("command", ["bash -s ok.sh", "bash --made-up ok.sh", "sh -sc 'ls'", "bash -Rc 'ls'"])
def test_round2_a_shell_switch_not_proved_asks_even_before_a_plain_script(at_work, command):
    # `bash -s ok.sh` reads its commands from what it is fed (ok.sh is only $1); `-s`, `-R` are on no proved list.
    (at_work / "ok.sh").write_text("echo hi\n", encoding="utf-8")

    _carded(command)


def test_round2_a_moving_switch_s_value_is_stepped_over_so_the_command_after_it_is_read():
    # `env -C site rm x` asks, and the readers of deletes and places still see `rm x`, not a program named `site`.
    assert handed.read(["env", "-C", "site", "rm", "index.html"]).words == ["rm", "index.html"]
    assert handed.read(["sudo", "--chdir", "/w", "rm", "x"]).words == ["rm", "x"]
    assert handed.read(["env", "-C", "site", "rm", "index.html"]).untold == handed.WRAPPED.format(program="env")
