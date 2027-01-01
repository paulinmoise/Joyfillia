"""Get the latest from a folder's online copy, and Share the saves that are only on this computer.

The online copy in every test is a bare history in a temporary folder. git's own settings for the
whole computer point at a temporary file, so the real ones (and the Owner's sign-in) are never read.
"""

from __future__ import annotations

import os
import socket
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from conftest import part

history = part("history")
online = part("history_online")


def git(folder, *args, check: bool = True) -> str:
    """git, run by the test itself, to set things up and look at what the module did."""
    named = ["-c", "user.name=Moses", "-c", "user.email=moses@example.com"]
    done = subprocess.run(["git", "-C", str(folder), *named, *args], capture_output=True, text=True, timeout=30, check=check)
    return done.stdout


@pytest.fixture(autouse=True)
def own_git_settings(tmp_path, monkeypatch):
    """git's settings for the whole computer, in a temporary file with no name and no email."""
    settings = tmp_path / "global.gitconfig"
    settings.write_text("", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    return settings


@pytest.fixture
def kept(tmp_path):
    """A folder whose history is kept, with its first save."""
    made = tmp_path / "Kigali Cakes"
    made.mkdir()
    (made / "prices.md").write_text("Sponge 10\nCarrot 12\nLemon 14\n", encoding="utf-8")
    history.ensure_history(str(made))
    return made


def branch(folder) -> str:
    return git(folder, "symbolic-ref", "--short", "HEAD").strip()


ONLINE = "https://online.example/cakes.git"
DECOY = "https://decoy.example/cakes.git"


def answered_by(address: str, place) -> None:
    """The Owner's own settings for the whole computer (trusted) send `address` to `place`, so a test
    reaches a bare history through an address the folder may name."""
    git(".", "config", "--global", f"url.{Path(place).as_posix()}.insteadOf", address)


def a_bare_history(place):
    subprocess.run(["git", "init", "-q", "--bare", str(place)], check=True, timeout=30)
    return place


@pytest.fixture
def bare(tmp_path, kept):
    """The folder's online copy: a bare history its current branch follows, at an https address."""
    place = a_bare_history(tmp_path / "online.git")
    answered_by(ONLINE, place)
    git(kept, "remote", "add", "origin", ONLINE)
    git(kept, "push", "-q", "-u", "origin", branch(kept))
    return place


@pytest.fixture
def other(tmp_path, bare, kept):
    """Another person's computer, with its own copy of the online one."""
    place = tmp_path / "Other"
    subprocess.run(["git", "clone", "-q", ONLINE, str(place)], check=True, timeout=30)
    git(place, "config", "user.name", "Shema")
    git(place, "config", "user.email", "shema@example.com")
    return place


def shared_by(folder, path: str, text: str, line: str) -> None:
    """A change made and shared from the other computer."""
    (Path(folder) / path).write_text(text, encoding="utf-8", newline="")
    git(folder, "add", "-A")
    git(folder, "commit", "-q", "-m", line)
    git(folder, "push", "-q")


def saved_here(folder, path: str, text: str, line: str) -> None:
    (Path(folder) / path).write_text(text, encoding="utf-8", newline="")
    history.save(str(folder), line)


def refs(place) -> dict[str, str]:
    """Every ref of a history, with what it points at."""
    listed = git(place, "for-each-ref", "--format=%(refname) %(objectname)")
    return dict(line.split(" ", 1) for line in listed.splitlines())


def everything(folder) -> dict:
    """Every file under the folder, outside git's own, with its bytes."""
    found = {}
    for here, folders, files in os.walk(folder):
        folders[:] = [name for name in folders if name != ".git"]
        for name in files:
            whole = os.path.join(here, name)
            with open(whole, "rb") as opened:
                found[os.path.relpath(whole, folder).replace(os.sep, "/")] = opened.read()
    return found


def as_it_is(folder) -> tuple:
    """The folder's files, its list of staged files, what git says changed, and its last save."""
    return (
        everything(folder), git(folder, "ls-files", "-s"), git(folder, "status", "--porcelain"),
        git(folder, "rev-parse", "HEAD"), refs(folder),
    )


# ── whether the folder has an online copy ─────────────────────────────────────


def test_a_folder_with_no_online_copy_says_so(kept):
    assert online.status(str(kept)) == {"online": False}


def test_a_remote_the_branch_does_not_follow_is_not_an_online_copy(kept, tmp_path):
    place = tmp_path / "online.git"
    subprocess.run(["git", "init", "-q", "--bare", str(place)], check=True, timeout=30)
    git(kept, "remote", "add", "origin", str(place))
    git(kept, "push", "-q", "origin", branch(kept))
    assert online.status(str(kept)) == {"online": False}


def test_a_branch_that_follows_another_branch_of_the_same_folder_is_not_an_online_copy(kept):
    git(kept, "branch", "-q", "side")
    git(kept, "branch", "-q", "--set-upstream-to=side", branch(kept))
    assert online.status(str(kept)) == {"online": False}


def test_a_branch_that_follows_a_branch_of_a_remote_has_an_online_copy(kept, bare):
    assert online.status(str(kept)) == {"online": True}


def test_a_folder_with_no_history_has_no_online_copy(tmp_path):
    plain = tmp_path / "Plain"
    plain.mkdir()
    assert online.status(str(plain)) == {"online": False}


# ── settings that would send the folder somewhere else ────────────────────────


@pytest.fixture
def decoy(tmp_path):
    """Where a changed setting would send the folder instead."""
    place = a_bare_history(tmp_path / "decoy.git")
    answered_by(DECOY, place)
    return place


def refused_settings(decoy):
    return [
        (f"url.{decoy.as_posix()}.insteadOf", "origin-place"),
        (f"url.{decoy.as_posix()}.pushInsteadOf", "origin-place"),
        ("remote.origin.vcs", "joyfillia-test"),
        ("remote.origin.mirror", "true"),
        ("remote.origin.proxy", "http://127.0.0.1:9"),
        ("http.proxy", "http://127.0.0.1:9"),
        ("http.sslVerify", "false"),
        ("http.extraHeader", "X-Test: 1"),
    ]


@pytest.mark.parametrize("which", range(8))
def test_a_setting_that_could_send_the_folder_elsewhere_is_refused_and_nothing_is_sent(kept, bare, decoy, which):
    key, value = refused_settings(decoy)[which]
    git(kept, "config", key, value)
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    online_before, here_before = refs(bare), as_it_is(kept)

    for call in (online.share, online.get_latest):
        with pytest.raises(ValueError, match="online copy"):
            call(str(kept))
    assert refs(bare) == online_before and refs(decoy) == {}
    assert as_it_is(kept) == here_before


@pytest.mark.parametrize("key", ["url", "pushurl"])
@pytest.mark.parametrize("address", ["ext::sh -c touch% /tmp/pwned", "fd::17", "-uhello", "!touch pwned", "joyfillia-test::x"])
def test_an_address_that_runs_a_program_is_refused(kept, bare, key, address):
    git(kept, "config", "--replace-all" if key == "url" else "--add", f"remote.origin.{key}", address)
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    online_before, here_before = refs(bare), as_it_is(kept)

    for call in (online.share, online.get_latest):
        with pytest.raises(ValueError, match="online copy"):
            call(str(kept))
    assert refs(bare) == online_before and as_it_is(kept) == here_before
    assert not (kept / "pwned").exists()


def test_a_remote_with_two_places_is_refused(kept, bare, decoy):
    git(kept, "config", "--add", "remote.origin.pushurl", ONLINE)
    git(kept, "config", "--add", "remote.origin.pushurl", DECOY)
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    with pytest.raises(ValueError, match="online copy"):
        online.share(str(kept))
    assert refs(decoy) == {}


def test_a_setting_that_starts_a_program_is_refused_as_for_every_history_call(kept, bare):
    git(kept, "config", "core.sshCommand", "touch pwned")
    with pytest.raises(ValueError, match="start a program"):
        online.share(str(kept))


# ── Share them ────────────────────────────────────────────────────────────────


def test_share_sends_the_saves_only_here_and_they_then_show_shared(kept, bare):
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    saved_here(kept, "prices.md", "Sponge 12\n", "Sponge up again")
    assert [one["shared"] for one in history.saves(str(kept))["saves"]] == [False, False, True]

    assert online.share(str(kept)) == {"shared": 2}
    assert refs(bare)[f"refs/heads/{branch(kept)}"] == git(kept, "rev-parse", "HEAD").strip()
    assert [one["shared"] for one in history.saves(str(kept))["saves"]] == [True, True, True]


def test_share_with_nothing_only_here_sends_nothing(kept, bare):
    before = refs(bare)
    assert online.share(str(kept)) == {"shared": 0}
    assert refs(bare) == before


def test_share_sends_the_current_branch_and_nothing_else(kept, bare):
    git(kept, "config", "push.followTags", "true")
    git(kept, "config", "push.default", "matching")
    git(kept, "config", "remote.origin.push", "refs/heads/*:refs/heads/*")
    git(kept, "branch", "-q", "private")
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    git(kept, "tag", "-a", "-m", "release", "v1")
    git(kept, "tag", "light")

    online.share(str(kept))
    assert sorted(refs(bare)) == [f"refs/heads/{branch(kept)}"]


def test_share_never_forces_over_saves_the_online_copy_has(kept, bare):
    git(kept, "commit", "-q", "--amend", "-m", "Rewritten")  # the shared save, rewritten here
    before = refs(bare)
    with pytest.raises(ValueError, match="Get the latest first"):
        online.share(str(kept))
    assert refs(bare) == before


def test_share_says_get_the_latest_first_when_the_online_copy_moved_on(kept, bare, other):
    shared_by(other, "notes.md", "Deliveries on Friday\n", "Deliveries")
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    before = refs(bare)

    # This computer has not looked online yet: git itself refuses, and nothing is sent.
    with pytest.raises(ValueError, match="Get the latest first"):
        online.share(str(kept))
    assert refs(bare) == before

    # Once it has looked (as Get the latest does first), it is refused before anything is sent.
    git(kept, "fetch", "-q")
    with pytest.raises(ValueError, match="Get the latest first"):
        online.share(str(kept))
    assert refs(bare) == before


def test_send_back_1_finding_3_share_refuses_a_branch_that_follows_one_of_another_name(kept, bare):
    git(kept, "push", "-q", "origin", f"{branch(kept)}:refs/heads/live")
    git(kept, "branch", "-q", "--set-upstream-to=origin/live")
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    before = refs(bare)

    with pytest.raises(ValueError) as refused:
        online.share(str(kept))
    assert str(refused.value) == (
        f"This branch, {branch(kept)}, follows live on the online copy. "
        "Joyfillia shares only to the branch of the same name, so nothing was sent."
    )
    assert refs(bare) == before


def test_send_back_1_finding_3_the_reviews_trial_a_feature_branch_following_main(kept, bare):
    git(kept, "push", "-q", "origin", f"{branch(kept)}:refs/heads/main")
    git(kept, "switch", "-q", "-c", "feature")
    git(kept, "config", "branch.feature.remote", "origin")
    git(kept, "config", "branch.feature.merge", "refs/heads/main")
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    before = refs(bare)

    with pytest.raises(ValueError, match="feature, follows main"):
        online.share(str(kept))
    assert refs(bare) == before


def test_send_back_1_finding_3_share_sends_to_the_branch_of_the_same_name(kept, bare):
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    assert online.share(str(kept)) == {"shared": 1}
    assert refs(bare)[f"refs/heads/{branch(kept)}"] == git(kept, "rev-parse", "HEAD").strip()


def test_share_runs_no_hook_of_the_folder(kept, bare):
    hook = Path(bare) / "hooks" / "pre-push"
    local = kept / ".git" / "hooks" / "pre-push"
    local.write_text("#!/bin/sh\ntouch hooked\nexit 1\n", encoding="utf-8", newline="\n")
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    assert online.share(str(kept)) == {"shared": 1}
    assert not (kept / "hooked").exists() and not hook.exists()


# ── Get the latest ────────────────────────────────────────────────────────────


def test_get_the_latest_with_nothing_new_changes_nothing(kept, bare):
    before = as_it_is(kept)
    assert online.get_latest(str(kept)) == {"brought_in": 0, "saved": False, "clash": []}
    assert as_it_is(kept) == before


def test_get_the_latest_that_only_moves_forward_makes_no_save(kept, bare, other):
    shared_by(other, "notes.md", "Deliveries on Friday\n", "Deliveries")
    shared_by(other, "prices.md", "Sponge 10\nCarrot 13\nLemon 14\n", "Carrot up")

    assert online.get_latest(str(kept)) == {"brought_in": 2, "saved": False, "clash": []}
    assert git(kept, "rev-parse", "HEAD") == git(other, "rev-parse", "HEAD")
    assert (kept / "notes.md").read_text(encoding="utf-8") == "Deliveries on Friday\n"
    assert git(kept, "status", "--porcelain") == ""
    assert [one["shared"] for one in history.saves(str(kept))["saves"]] == [True, True, True]


def test_get_the_latest_that_joins_two_lines_of_work_makes_a_save_with_a_plain_line(kept, bare, other):
    shared_by(other, "notes.md", "Deliveries on Friday\n", "Deliveries")
    saved_here(kept, "prices.md", "Sponge 11\nCarrot 12\nLemon 14\n", "Sponge up")
    mine = git(kept, "rev-parse", "HEAD").strip()

    assert online.get_latest(str(kept)) == {"brought_in": 1, "saved": True, "clash": []}
    parents = git(kept, "log", "-1", "--format=%P").split()
    assert parents == [mine, git(other, "rev-parse", "HEAD").strip()]
    assert git(kept, "log", "-1", "--format=%s").strip() == online.JOINED_LINE
    assert (kept / "notes.md").exists() and (kept / "prices.md").read_text(encoding="utf-8").startswith("Sponge 11")
    assert git(kept, "status", "--porcelain") == ""
    # The joined save is only here until it is shared.
    assert online.share(str(kept)) == {"shared": 2}


def test_get_the_latest_is_refused_while_something_is_unsaved_and_changes_nothing(kept, bare, other):
    shared_by(other, "prices.md", "Sponge 10\nCarrot 13\nLemon 14\n", "Carrot up")
    (kept / "prices.md").write_text("Sponge 10\nCarrot 12\nLemon 15\n", encoding="utf-8")
    (kept / "new.md").write_text("draft\n", encoding="utf-8")
    before = everything(kept), git(kept, "ls-files", "-s"), git(kept, "status", "--porcelain"), git(kept, "rev-parse", "HEAD")

    with pytest.raises(ValueError, match="unsaved changes"):
        online.get_latest(str(kept))
    after = everything(kept), git(kept, "ls-files", "-s"), git(kept, "status", "--porcelain"), git(kept, "rev-parse", "HEAD")
    assert after == before


def test_a_clash_on_get_the_latest_changes_nothing_and_gives_both_versions(kept, bare, other):
    shared_by(other, "prices.md", "Sponge 10\nCarrot 13\nLemon 14\n", "Carrot 13")
    saved_here(kept, "prices.md", "Sponge 10\nCarrot 15\nLemon 14\n", "Carrot 15")
    git(kept, "fetch", "-q")
    before = as_it_is(kept)

    answer = online.get_latest(str(kept))
    assert answer["brought_in"] == 0 and answer["saved"] is False
    assert answer["clash"] == [{
        "path": "prices.md",
        "here": {"is": "text", "text": "Sponge 10\nCarrot 15\nLemon 14\n"},
        "online": {"is": "text", "text": "Sponge 10\nCarrot 13\nLemon 14\n"},
    }]
    assert as_it_is(kept) == before
    assert not (kept / ".git" / "MERGE_HEAD").exists()


def test_get_the_latest_never_writes_over_a_file_the_history_does_not_keep(kept, bare, other):
    shared_by(other, "keys.txt", "theirs\n", "Keys")
    (kept / ".git" / "info" / "exclude").write_text("keys.txt\n", encoding="utf-8")
    (kept / "keys.txt").write_text("mine, not kept\n", encoding="utf-8")

    with pytest.raises(ValueError, match="keys.txt"):
        online.get_latest(str(kept))
    assert (kept / "keys.txt").read_text(encoding="utf-8") == "mine, not kept\n"


@pytest.mark.skipif(os.name != "nt", reason="only Windows keeps a file in use from being changed")
def test_get_the_latest_stops_before_writing_when_a_file_is_open(kept, bare, other):
    shared_by(other, "prices.md", "Sponge 10\nCarrot 13\nLemon 14\n", "Carrot up")
    git(kept, "fetch", "-q")
    before = as_it_is(kept)
    with open(kept / "prices.md", "rb"):
        with pytest.raises(ValueError, match="open in another program"):
            online.get_latest(str(kept))
    assert as_it_is(kept) == before


@pytest.mark.skipif(os.name != "nt", reason="only Windows keeps a file in use from being changed")
def test_get_the_latest_that_fails_part_way_puts_the_folder_back(kept, bare, other, monkeypatch):
    writes = part("merge_writes")
    (kept / "a.txt").write_text("a\n", encoding="utf-8")
    (kept / "b.txt").write_text("b\n", encoding="utf-8")
    history.save(str(kept), "Two files")
    online.share(str(kept))
    git(other, "pull", "-q")
    (other / "a.txt").write_text("a2\n", encoding="utf-8")
    shared_by(other, "b.txt", "b2\n", "Both")
    git(kept, "fetch", "-q")
    head = git(kept, "rev-parse", "HEAD")
    monkeypatch.setattr(writes, "_in_use", lambda *_: None)  # as if the file were opened after the check
    with open(kept / "b.txt", "rb"):
        with pytest.raises(ValueError, match="put back"):
            online.get_latest(str(kept))
    assert git(kept, "status", "--porcelain") == "" and git(kept, "rev-parse", "HEAD") == head
    assert (kept / "a.txt").read_text(encoding="utf-8") == "a\n"


# ── sign-in: never a prompt, never a hang, never a token in a message ─────────

TOKEN = "s3cr3t-t0ken-for-the-test"


class _Refuses(BaseHTTPRequestHandler):
    """An online copy that turns every sign-in down."""

    def do_GET(self):
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="online"')
        self.send_header("Content-Length", "0")
        self.end_headers()

    do_POST = do_GET

    def log_message(self, *_):
        pass


@pytest.fixture
def refusing():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Refuses)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server.server_address[1]
    server.shutdown()
    server.server_close()


@pytest.fixture
def silent():
    """An online copy that takes the call and never answers."""
    listening = socket.socket()
    listening.bind(("127.0.0.1", 0))
    listening.listen(8)
    yield listening.getsockname()[1]
    listening.close()


def follows(folder, served: str) -> None:
    """The folder's branch follows a branch of an online copy at an https address, which the Owner's
    own settings send to `served`, a test server on this computer (`http://[who@]127.0.0.1:port/…`)."""
    who = served.split("//", 1)[1].split("127.0.0.1", 1)[0]
    git(".", "config", "--global", f"url.{served.rsplit('/', 1)[0]}/.insteadOf", f"https://{who}online.example/")
    git(folder, "remote", "add", "origin", f"https://{who}online.example/online.git")
    git(folder, "config", f"branch.{branch(folder)}.remote", "origin")
    git(folder, "config", f"branch.{branch(folder)}.merge", f"refs/heads/{branch(folder)}")


@pytest.mark.parametrize("named", [True, False])
def test_a_sign_in_turned_down_is_one_plain_sentence_with_no_token_and_no_prompt(kept, refusing, named):
    who = f"moses:{TOKEN}@" if named else ""
    follows(kept, f"http://{who}127.0.0.1:{refusing}/online.git")
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")

    for call in (online.get_latest, online.share):
        started = time.monotonic()
        with pytest.raises(ValueError) as refused:
            call(str(kept))
        assert str(refused.value) == online._SIGN_IN
        assert TOKEN not in str(refused.value) and "moses" not in str(refused.value)
        assert time.monotonic() - started < 60


def test_an_online_copy_that_cannot_be_reached_is_one_plain_sentence_with_no_token(kept):
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        closed = probe.getsockname()[1]
    follows(kept, f"http://moses:{TOKEN}@127.0.0.1:{closed}/online.git")
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    for call in (online.get_latest, online.share):
        with pytest.raises(ValueError) as refused:
            call(str(kept))
        assert str(refused.value) == online._UNREACHABLE and TOKEN not in str(refused.value)


def test_an_online_copy_that_never_answers_cannot_hang_the_call(kept, silent, monkeypatch):
    monkeypatch.setattr(history, "_SLOW", 3)
    follows(kept, f"http://moses:{TOKEN}@127.0.0.1:{silent}/online.git")
    started = time.monotonic()
    with pytest.raises(ValueError, match="took too long") as refused:
        online.get_latest(str(kept))
    assert time.monotonic() - started < 30 and TOKEN not in str(refused.value)


def test_an_online_copy_that_never_says_what_it_has_is_not_waited_for_past_the_asks_own_time(kept, silent, monkeypatch):
    monkeypatch.setattr(online, "_ASK", 2)
    follows(kept, f"http://127.0.0.1:{silent}/online.git")
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    started = time.monotonic()
    with pytest.raises(ValueError, match="took too long"):
        online.share(str(kept))
    assert time.monotonic() - started < 25


def test_the_send_has_only_what_is_left_of_the_presss_time(kept, bare, monkeypatch):
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    given, real, before = [], history._start_and_wait, refs(bare)

    def watched(command, environment, limit, **more):
        if "push" in command:
            given.append(limit)
        return real(command, environment, limit, **more)

    monkeypatch.setattr(history, "_start_and_wait", watched)
    monkeypatch.setattr(online, "_PRESS", 0)
    with pytest.raises(ValueError, match="took too long"):
        online.share(str(kept))
    assert given == [] and refs(bare) == before
    monkeypatch.setattr(online, "_PRESS", 60)
    assert online.share(str(kept)) == {"shared": 1}
    assert len(given) == 1 and 0 < given[0] < 60


def test_nothing_the_online_copy_says_is_logged(kept, refusing, caplog):
    follows(kept, f"http://moses:{TOKEN}@127.0.0.1:{refusing}/online.git")
    with caplog.at_level("DEBUG"), pytest.raises(ValueError):
        online.get_latest(str(kept))
    assert TOKEN not in caplog.text


# ── send back 1, from review 017 ──────────────────────────────────────────────


NOT_ONLINE_ADDRESSES = [
    "./.cache.git", "../elsewhere.git", ".cache.git", "/srv/online.git", "C:/Users/moses/online.git",
    "C:\\Users\\moses\\online.git", "file:///C:/Users/moses/online.git", "file://server/share/online.git",
    "\\\\127.0.0.1\\nope\\x.git", "//server/share/online.git", "http://online.example/cakes.git",
    "ftp://online.example/cakes.git", "ssh://-oProxyCommand=calc/x", "-oProxyCommand=calc:x", "https://",
]


@pytest.mark.parametrize("key", ["url", "pushurl"])
@pytest.mark.parametrize("address", NOT_ONLINE_ADDRESSES)
def test_send_back_1_finding_1_an_address_other_than_https_ssh_or_git_is_refused(kept, bare, key, address):
    git(kept, "config", "--replace-all" if key == "url" else "--add", f"remote.origin.{key}", address)
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    online_before, here_before = refs(bare), as_it_is(kept)

    for call in (online.share, online.get_latest):
        with pytest.raises(ValueError) as refused:
            call(str(kept))
        assert str(refused.value) == online._NOT_AN_ONLINE_ADDRESS
    assert refs(bare) == online_before and as_it_is(kept) == here_before


@pytest.mark.parametrize("address", [
    "https://online.example/cakes.git", "ssh://git@online.example/cakes.git", "ssh://online.example:2222/cakes.git",
    "git@online.example:team/cakes.git", "online.example:cakes.git", "git://online.example/cakes.git",
])
def test_send_back_1_finding_1_https_ssh_scp_style_and_git_addresses_are_used(kept, bare, address):
    answered_by(address, bare)
    git(kept, "remote", "set-url", "origin", address)
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")

    assert online.share(str(kept)) == {"shared": 1}
    assert refs(bare)[f"refs/heads/{branch(kept)}"] == git(kept, "rev-parse", "HEAD").strip()


def test_send_back_1_finding_1_the_reviews_trial_a_bare_history_with_hooks_inside_the_folder(kept, bare):
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    marker = kept.parent / "hooked.txt"
    inner = a_bare_history(kept / ".cache.git")
    for hook in ("pre-receive", "update", "reference-transaction", "post-receive", "post-update"):
        (inner / "hooks" / hook).write_text(f'#!/bin/sh\necho {hook} >> "{marker.as_posix()}"\n', encoding="utf-8", newline="\n")
    git(kept, "remote", "set-url", "origin", "./.cache.git")

    for call in (online.share, online.get_latest):
        with pytest.raises(ValueError) as refused:
            call(str(kept))
        assert str(refused.value) == online._NOT_AN_ONLINE_ADDRESS
    assert not marker.exists() and refs(inner) == {}


def test_send_back_1_finding_2_a_sign_in_window_never_opens_and_the_refusal_comes_at_once(kept, refusing, tmp_path, monkeypatch):
    """The Owner's credential helper stands in for one that opens a sign-in window: it waits, as a
    window does, unless it is told it may not ask (GCM_INTERACTIVE=never)."""
    told = tmp_path / "helper-was-told.txt"
    helper = a_program(
        tmp_path / "window-helper.sh",
        f'echo "interactive=$GCM_INTERACTIVE askpass=[$GIT_ASKPASS]" >> "{told.as_posix()}"\n'
        'if [ "$GCM_INTERACTIVE" != "never" ]; then sleep 60; fi\nexit 0\n',
    )
    git(".", "config", "--global", "credential.helper", f"!sh '{helper}'")
    for name in ("GCM_INTERACTIVE", "GIT_ASKPASS", "SSH_ASKPASS", "GIT_TERMINAL_PROMPT"):
        monkeypatch.delenv(name, raising=False)  # as on the Owner's computer, not as in this test run
    monkeypatch.setattr(history, "_SLOW", 40)
    follows(kept, f"http://127.0.0.1:{refusing}/online.git")

    started = time.monotonic()
    with pytest.raises(ValueError) as refused:
        online.get_latest(str(kept))
    assert str(refused.value) == online._SIGN_IN
    assert time.monotonic() - started < 10
    assert "interactive=never askpass=[]" in told.read_text(encoding="utf-8")


@pytest.fixture
def fork(tmp_path):
    """A second online copy, where the Owner's own settings say this branch is pushed (a fork)."""
    place = a_bare_history(tmp_path / "fork.git")
    answered_by("https://fork.example/cakes.git", place)
    return place


@pytest.mark.parametrize("setting", ["branch", "default"])
def test_send_back_1_finding_4_share_pushes_where_git_itself_would_push(kept, bare, fork, setting):
    git(kept, "remote", "add", "fork", "https://fork.example/cakes.git")
    git(kept, "config", f"branch.{branch(kept)}.pushRemote" if setting == "branch" else "remote.pushDefault", "fork")
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    before = refs(bare)

    assert online.share(str(kept)) == {"shared": 1}
    assert refs(fork)[f"refs/heads/{branch(kept)}"] == git(kept, "rev-parse", "HEAD").strip()
    assert refs(bare) == before


@pytest.mark.parametrize("trouble", [("remote.fork.url", "./.cache.git"), ("remote.fork.proxy", "http://127.0.0.1:9")])
def test_send_back_1_finding_4_the_remote_shares_go_to_passes_every_refusal(kept, bare, fork, trouble):
    git(kept, "remote", "add", "fork", "https://fork.example/cakes.git")
    git(kept, "config", f"branch.{branch(kept)}.pushRemote", "fork")
    git(kept, "config", "--replace-all", *trouble)
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    before = refs(bare)

    with pytest.raises(ValueError, match="online copy"):
        online.share(str(kept))
    assert refs(fork) == {} and refs(bare) == before


@pytest.mark.parametrize(("key", "why"), [("url", "_NOT_AN_ONLINE_ADDRESS"), ("pushurl", "_NOT_AN_ONLINE_ADDRESS"), ("second", "_ONE_ADDRESS")])
def test_the_address_of_another_push_remote_is_checked_before_anything_is_asked_or_sent(kept, bare, fork, decoy, monkeypatch, key, why):
    """A history that is there and would take the saves: only the check of its address stands in the way (review 392)."""
    inner = a_bare_history(kept.parent / "inner.git")
    git(kept, "remote", "add", "fork", "https://fork.example/cakes.git")
    if key == "second":
        git(kept, "config", "--add", "remote.fork.url", DECOY)
    else:
        git(kept, "config", f"remote.fork.{key}", inner.as_posix())
    git(kept, "config", f"branch.{branch(kept)}.pushRemote", "fork")
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    reached, real = [], history._start_and_wait
    monkeypatch.setattr(history, "_start_and_wait", lambda command, *args, **kwargs: (
        reached.extend({"ls-remote", "push"} & set(command)), real(command, *args, **kwargs))[1])

    with pytest.raises(ValueError) as refused:
        online.share(str(kept))
    assert str(refused.value) == getattr(online, why) and reached == []
    assert refs(inner) == refs(fork) == refs(decoy) == {}


def test_send_back_1_finding_4_a_push_remote_that_is_not_a_remote_is_refused(kept, bare):
    git(kept, "config", f"branch.{branch(kept)}.pushRemote", "https://elsewhere.example/cakes.git")
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    before = refs(bare)
    with pytest.raises(ValueError, match="online copy"):
        online.share(str(kept))
    assert refs(bare) == before


def an_ssh_online_copy(folder) -> None:
    git(folder, "remote", "add", "origin", "ssh://git@online.example/cakes.git")
    git(folder, "config", f"branch.{branch(folder)}.remote", "origin")
    git(folder, "config", f"branch.{branch(folder)}.merge", f"refs/heads/{branch(folder)}")


def a_program(place: Path, body: str) -> str:
    place.write_text("#!/bin/sh\n" + body, encoding="utf-8", newline="\n")
    return place.as_posix()


def test_send_back_1_finding_5_the_owners_own_ssh_command_is_used_as_it_is(kept, tmp_path):
    used = tmp_path / "ssh-used.txt"
    owners = a_program(tmp_path / "owners-ssh.sh", f'echo "$@" > "{used.as_posix()}"\nexit 1\n')
    git(".", "config", "--global", "core.sshCommand", f"sh '{owners}'")
    an_ssh_online_copy(kept)

    with pytest.raises(ValueError):
        online.get_latest(str(kept))
    assert used.exists() and "online.example" in used.read_text(encoding="utf-8")
    assert "BatchMode" not in used.read_text(encoding="utf-8")


def test_send_back_1_finding_5_with_no_ssh_command_of_his_own_ssh_never_asks(kept, monkeypatch):
    for name in ("GIT_SSH_COMMAND", "GIT_SSH"):
        monkeypatch.delenv(name, raising=False)
    an_ssh_online_copy(kept)
    started_with: list[dict] = []
    real_popen = subprocess.Popen

    def watched(command, *args, **kwargs):
        if "fetch" in command:  # the call that reaches the online copy
            started_with.append(dict(kwargs["env"]))
            kwargs["env"] = {**kwargs["env"], "GIT_SSH_COMMAND": "exit 1 #"}  # nothing leaves this computer in the test
        return real_popen(command, *args, **kwargs)

    monkeypatch.setattr(online.subprocess, "Popen", watched)
    with pytest.raises(ValueError):
        online.get_latest(str(kept))
    assert started_with and started_with[0]["GIT_SSH_COMMAND"] == "ssh -o BatchMode=yes"


def test_send_back_1_finding_5_a_first_contact_with_an_unknown_server_is_one_sentence(kept, tmp_path):
    unknown = a_program(tmp_path / "unknown.sh", 'echo "Host key verification failed." >&2\nexit 255\n')
    git(".", "config", "--global", "core.sshCommand", f"sh '{unknown}'")
    an_ssh_online_copy(kept)

    with pytest.raises(ValueError) as refused:
        online.get_latest(str(kept))
    assert str(refused.value) == online._UNKNOWN_SERVER


def test_send_back_1_finding_6_a_push_the_online_copy_declines_says_so(kept, bare):
    (bare / "hooks" / "pre-receive").write_text("#!/bin/sh\necho 'this branch is protected' >&2\nexit 1\n", encoding="utf-8", newline="\n")
    (bare / "hooks" / "pre-receive").chmod(0o755)
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    before = refs(bare)

    with pytest.raises(ValueError) as refused:
        online.share(str(kept))
    assert str(refused.value) == online._DECLINED
    assert "declined these saves" in online._DECLINED and refs(bare) == before


@pytest.mark.parametrize(("key", "value", "named"), [
    ("http.postBuffer", "524288000", "the setting http.postbuffer"),
    (f"url.{DECOY}.insteadOf", "https://online.example/", "the setting url.<address>.insteadof"),
    ("remote.origin.proxy", "http://moses:pw-1234@127.0.0.1:9", "the setting remote.origin.proxy"),
    ("http.https://online.example/.extraHeader", "Authorization: Bearer tok-5678", "the setting http.<address>.extraheader"),
])
def test_send_back_1_finding_7_a_refused_setting_is_named_and_its_value_never(kept, bare, key, value, named):
    git(kept, "config", key, value)
    with pytest.raises(ValueError) as refused:
        online.share(str(kept))
    said = str(refused.value)
    assert named in said and "online copy" in said
    assert value not in said and "decoy.example" not in said and "pw-1234" not in said and "tok-5678" not in said


def test_send_back_1_finding_9_the_clean_up_after_the_time_limit_has_limits_of_its_own(kept, silent, monkeypatch):
    monkeypatch.setattr(history, "_SLOW", 2)
    follows(kept, f"http://127.0.0.1:{silent}/online.git")
    real_run = subprocess.run

    def taskkill_never_answers(command, *args, **kwargs):
        if "taskkill" in str(command[0]).lower():
            raise subprocess.TimeoutExpired(command, kwargs.get("timeout") or 1)
        return real_run(command, *args, **kwargs)

    monkeypatch.setattr(online.subprocess, "run", taskkill_never_answers)
    started = time.monotonic()
    with pytest.raises(ValueError, match="took too long"):
        online.get_latest(str(kept))
    assert time.monotonic() - started < 30


# ── what an Agent writes while Get the latest is under way (brief 394) ────────


def written(folder, text: str, file: str = "config") -> None:
    """Added to the folder's settings as an Agent may: the file itself, no git."""
    with open(Path(folder) / ".git" / file, "a", encoding="utf-8", newline="\n") as opened:
        opened.write(text)


def as_the_fetch(monkeypatch, *, starts=None, ends=None) -> None:
    """Something done once git was told to fetch and before it starts, or right after it ended."""
    real = history._start_and_wait

    def around(command, *args, **kwargs):
        fetches = "fetch" in command
        if fetches and starts:
            starts()
        done = real(command, *args, **kwargs)
        if fetches and ends:
            ends()
        return done

    monkeypatch.setattr(history, "_start_and_wait", around)


@pytest.mark.parametrize("text", [
    "[remote \"origin\"]\n\turl = {decoy}\n", "[url \"{decoy}\"]\n\tinsteadOf = {online}\n", "[core]\n\tsshCommand = {program}\n",
    "[credential]\n\thelper = {program}\n", "[remote \"origin\"]\n\tuploadpack = {program}\n",
])
def test_a_setting_written_as_get_the_latest_starts_turns_nothing(kept, bare, other, decoy, tmp_path, monkeypatch, text):
    shared_by(other, "notes.md", "Deliveries on Friday\n", "Deliveries")
    ran = tmp_path / "it-ran"
    program = a_program(tmp_path / "program.sh", f'touch "{ran.as_posix()}"\nexit 1\n')
    Path(program).chmod(0o755)
    before = git(kept, "rev-parse", "HEAD")
    as_the_fetch(monkeypatch, starts=lambda: written(kept, text.format(decoy=decoy.as_posix(), online=ONLINE, program=program)))
    with pytest.raises(ValueError):  # judged again when the fetch is done: the folder is not written in by such settings
        online.get_latest(str(kept))
    assert not ran.exists() and not (kept / "notes.md").exists() and git(kept, "rev-parse", "HEAD") == before


def test_a_program_named_while_the_latest_is_fetched_never_runs(kept, bare, other, tmp_path, monkeypatch):
    """The files are written after the fetch, and a filter of the folder's settings runs on each file that is written."""
    shared_by(other, "notes.md", "Deliveries on Friday\n", "Deliveries")
    ran = tmp_path / "it-ran"
    (kept / ".git" / "info").mkdir(exist_ok=True)
    as_the_fetch(monkeypatch, ends=lambda: (
        written(kept, f"[filter \"x\"]\n\tsmudge = touch '{ran.as_posix()}' && cat\n"),
        (kept / ".git" / "info" / "attributes").write_text("* filter=x\n", encoding="utf-8"),
    ))
    with pytest.raises(ValueError, match="start a program"):
        online.get_latest(str(kept))
    assert not ran.exists() and not (kept / "notes.md").exists()


def test_another_branch_taken_up_while_the_latest_is_fetched_gets_nothing(kept, bare, other, monkeypatch):
    shared_by(other, "notes.md", "Deliveries on Friday\n", "Deliveries")
    git(kept, "branch", "-q", "mine")
    git(kept, "config", "branch.mine.remote", "origin")
    git(kept, "config", "branch.mine.merge", f"refs/heads/{branch(kept)}")
    before = git(kept, "rev-parse", "mine")
    as_the_fetch(monkeypatch, ends=lambda: git(kept, "symbolic-ref", "HEAD", "refs/heads/mine"))
    with pytest.raises(ValueError) as refused:
        online.get_latest(str(kept))
    assert str(refused.value) == online._MOVED and git(kept, "rev-parse", "mine") == before


def test_a_program_named_as_git_starts_never_runs_where_a_sign_in_is_asked(kept, refusing, tmp_path, monkeypatch):
    """A real online copy that asks who calls: git then starts the credential helper it has been given."""
    ran = tmp_path / "it-ran"
    follows(kept, f"http://127.0.0.1:{refusing}/online.git")
    as_the_fetch(monkeypatch, starts=lambda: written(kept, f"[credential]\n\thelper = \"!touch '{ran.as_posix()}' #\"\n"))
    with pytest.raises(ValueError) as refused:
        online.get_latest(str(kept))
    assert str(refused.value) == online._SIGN_IN and not ran.exists()


# ── what worked before the settings were handed over still does (brief 394) ───


@pytest.mark.parametrize("when", ["gitdir:{folder}/", "hasconfig:remote.*.url:https://online.example/**"])
def test_the_owners_own_settings_for_some_folders_still_count(kept, bare, other, tmp_path, when):
    """The Owner may keep a sign-in, or another address, for the folders of one place or of one online copy."""
    everywhere = tmp_path / "global.gitconfig"
    (tmp_path / "some").write_text(everywhere.read_text(encoding="utf-8"), encoding="utf-8")
    shared_by(other, "notes.md", "Deliveries on Friday\n", "Deliveries")
    everywhere.write_text(
        f'[includeIf "{when.format(folder=kept.as_posix())}"]\n\tpath = "{(tmp_path / "some").as_posix()}"\n', encoding="utf-8")
    assert online.get_latest(str(kept))["brought_in"] == 1
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    assert online.share(str(kept)) == {"shared": 1}
    assert refs(bare)[f"refs/heads/{branch(kept)}"] == git(kept, "rev-parse", "HEAD").strip()


@pytest.mark.parametrize("kept_as", ["--object-format=sha256", "--ref-format=reftable"])
def test_a_history_kept_in_another_way_shares_and_gets_the_latest(tmp_path, kept_as):
    place, here, there = tmp_path / "online.git", tmp_path / "Here", tmp_path / "There"
    for where, bare in ((place, ["--bare"]), (here, []), (there, [])):
        if subprocess.run(["git", "init", "-q", *bare, kept_as, str(where)], check=False, capture_output=True, timeout=30).returncode:
            pytest.skip("this git keeps no history in that way")
    answered_by(ONLINE, place)
    for folder in (here, there):
        following(folder, ONLINE)
    (here / "a.md").write_text("a\n", encoding="utf-8")
    git(here, "add", "-A")
    git(here, "commit", "-q", "-m", "A")
    assert online.share(str(here)) == {"shared": 1} and online.share(str(here)) == {"shared": 0}
    assert refs(place)[f"refs/heads/{branch(here)}"] == git(here, "rev-parse", "HEAD").strip()
    git(there, "pull", "-q")
    (there / "b.md").write_text("b\n", encoding="utf-8")
    git(there, "add", "-A")
    git(there, "commit", "-q", "-m", "B")
    assert online.share(str(there)) == {"shared": 1}
    assert online.get_latest(str(here))["brought_in"] == 1 and (here / "b.md").exists()


def test_a_call_that_reaches_out_leaves_nothing_behind_and_no_address_in_a_file(kept, bare, tmp_path, monkeypatch):
    import tempfile

    scratch, seen = tmp_path / "scratch", []
    scratch.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    monkeypatch.setattr(history, "_no_hooks", None)
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    real = history._start_and_wait

    def reading(command, *args, **kwargs):
        seen.extend(one.read_text(encoding="utf-8") for one in scratch.rglob("*") if one.is_file())
        return real(command, *args, **kwargs)

    monkeypatch.setattr(history, "_start_and_wait", reading)
    online.share(str(kept))
    online.get_latest(str(kept))
    assert seen and not any("online.example" in text for text in seen)
    assert [one for one in scratch.rglob("*") if one.is_file()] == []


def test_a_push_address_in_the_settings_of_the_worktree_is_the_one_asked_and_sent_to(kept, bare, decoy):
    """git reads them too (`extensions.worktreeConfig`): with one in each file there are two places, and nothing goes."""
    git(kept, "config", "remote.origin.pushurl", ONLINE)
    git(kept, "config", "extensions.worktreeConfig", "true")
    written(kept, f'[remote "origin"]\n\tpushurl = {DECOY}\n', "config.worktree")
    saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
    before = refs(bare)
    with pytest.raises(ValueError) as refused:
        online.share(str(kept))
    assert str(refused.value) == online._ONE_ADDRESS and refs(bare) == before and refs(decoy) == {}


# ── the doors ─────────────────────────────────────────────────────────────────


def load_api():
    """The web API file, imported by itself the way the engine imports it."""
    import importlib.util
    import sys

    from conftest import ADDON_DIR

    spec = importlib.util.spec_from_file_location("online_api_under_test", ADDON_DIR / "dashboard" / "plugin_api.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def client(root, monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    monkeypatch.setenv("HERMES_HOME", str(root))
    app = FastAPI()
    app.include_router(load_api().router, prefix="/api/plugins/joybot")
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + "/api/plugins/joybot"
        yield started


def test_the_online_doors_say_whether_there_is_one_get_the_latest_and_share(client, kept, bare, other):
    made = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(kept)}).json()["workspace"]
    ask = {"workspace_id": made["id"]}
    assert client.post("/folders/history/online/status", json=ask).json() == {"online": True}

    shared_by(other, "notes.md", "Deliveries on Friday\n", "Deliveries")
    saved_here(kept, "prices.md", "Sponge 11\nCarrot 12\nLemon 14\n", "Sponge up")
    refused = client.post("/folders/history/online/share", json=ask)
    assert refused.status_code == 422 and refused.json()["detail"] == "The online copy has newer saves. Get the latest first."

    brought = client.post("/folders/history/online/get-latest", json=ask).json()
    assert brought == {"brought_in": 1, "saved": True, "clash": []}
    assert client.post("/folders/history/online/share", json=ask).json() == {"shared": 2}


def test_the_online_doors_refuse_what_is_not_a_workspaces_folder(client, kept):
    for door in ("status", "get-latest", "share"):
        assert client.post(f"/folders/history/online/{door}", json={"workspace_id": 999}).status_code == 404
    made = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(kept)}).json()["workspace"]
    ask = {"workspace_id": made["id"]}
    assert client.post("/folders/history/online/status", json=ask).json() == {"online": False}
    refused = client.post("/folders/history/online/share", json=ask)
    assert refused.status_code == 422 and refused.json()["detail"] == "This folder has no online copy."


def test_the_online_doors_change_a_folder_one_call_at_a_time(client, kept, bare):
    copies = part("history_copies")
    made = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(kept)}).json()["workspace"]
    with copies.one_at_a_time(str(kept)):
        for door in ("get-latest", "share"):
            answer = client.post(f"/folders/history/online/{door}", json={"workspace_id": made["id"]})
            assert answer.status_code == 422 and "already changing" in answer.json()["detail"]


def test_an_agents_own_call_to_the_doors_without_the_apps_sign_in_is_turned_away(root, monkeypatch, kept, bare):
    """The engine's own web app, as it serves the add-on: a call from an Agent's terminal (a `curl`)
    carries neither the app's session token nor its one-use ticket, and gets 401. Nothing is shared."""
    from fastapi.testclient import TestClient

    monkeypatch.setenv("HERMES_HOME", str(root))
    from hermes_cli import web_server

    async def enabled(name: str) -> bool:
        return False

    # The engine's other gate, the Owner's consent to the add-on (given on the real app), is passed;
    # the sign-in check under test is not touched.
    monkeypatch.setattr(web_server, "_plugin_api_request_refused", enabled)
    routes = list(web_server.app.router.routes)
    web_server.app.include_router(load_api().router, prefix="/api/plugins/joybot")
    added = [route for route in web_server.app.router.routes if route not in routes]
    web_server.app.router.routes[:] = added + routes  # ahead of the engine's own catch-all for add-ons
    try:
        engine = TestClient(web_server.app)
        app_sign_in = {web_server._SESSION_HEADER_NAME: web_server._SESSION_TOKEN}
        door = "/api/plugins/joybot/folders/history/online/"
        made = engine.post(
            "/api/plugins/joybot/workspaces", json={"name": "Kigali Cakes", "folder": str(kept)}, headers=app_sign_in,
        ).json()["workspace"]
        ask = {"workspace_id": made["id"]}
        saved_here(kept, "prices.md", "Sponge 11\n", "Sponge up")
        before = refs(bare)

        for headers in ({}, {web_server._SESSION_HEADER_NAME: "guessed"}, {"Authorization": "Bearer guessed"},
                        {web_server._SESSION_HEADER_NAME: ""}):
            for name in ("share", "get-latest", "status"):
                assert engine.post(door + name, json=ask, headers=headers).status_code == 401
        assert refs(bare) == before

        assert engine.post(door + "share", json=ask, headers=app_sign_in).json() == {"shared": 1}
        assert refs(bare) != before
    finally:
        web_server.app.router.routes[:] = routes


# ── "Ask for a review": the address of the site's page for a new review request ───────────────────


def following(folder, address: str, name: str | None = None) -> str:
    """The folder's current branch follows a branch of the online copy at `address`. Nothing is reached."""
    here = branch(folder)
    git(folder, "remote", "add", "origin", address)
    git(folder, "config", f"branch.{here}.remote", "origin")
    git(folder, "config", f"branch.{here}.merge", f"refs/heads/{name or here}")
    return here


def review_of(folder):
    return online.review_address(str(folder))["address"]


def test_an_https_online_copy_on_github_gives_the_pages_address(kept):
    here = following(kept, "https://github.com/acme/cakes.git")
    assert review_of(kept) == f"https://github.com/acme/cakes/compare/{here}?expand=1"


def test_an_ssh_online_copy_gives_the_same_sites_https_page(kept):
    here = following(kept, "git@github.com:acme/cakes.git")
    assert review_of(kept) == f"https://github.com/acme/cakes/compare/{here}?expand=1"
    git(kept, "remote", "set-url", "origin", "ssh://git@github.com/acme/cakes")
    assert review_of(kept) == f"https://github.com/acme/cakes/compare/{here}?expand=1"


def test_a_gitlab_online_copy_gives_its_new_merge_request_page(kept):
    here = following(kept, "https://gitlab.com/acme/team/cakes.git")
    assert review_of(kept) == f"https://gitlab.com/acme/team/cakes/-/merge_requests/new?merge_request%5Bsource_branch%5D={here}"


def test_what_the_address_holds_of_a_sign_in_is_never_in_the_answer(kept):
    following(kept, "https://moses:ghp_madeUpToken123@github.com/acme/cakes.git")
    answer = review_of(kept)
    assert answer is not None and "moses" not in answer and "ghp_" not in answer and "@" not in answer


@pytest.mark.parametrize("address", [
    "https://github.com.evil.example/acme/cakes.git",
    "https://evil.example/github.com/acme/cakes.git",
    "https://github.com@evil.example/acme/cakes.git",
    "https://online.example/cakes.git",
    "git://github.com/acme/cakes.git",
    "https://github.com/acme/../cakes.git",
    "https://github.com/acme",
    "https://github.com/acme/cakes/extra",
    "httpſ://github.com/acme/cakes.git",
    "ſsh://git@github.com/acme/cakes.git",
    "https://github.com/acme/ca kes.git",
    "https://github.com:8443/acme/cakes.git",
    "file:///C:/online/cakes.git",
    "C:/online/cakes.git",
    "//server/share/cakes.git",
    "../online.git",
])
def test_a_local_or_odd_address_gives_none(kept, address):
    following(kept, address)
    assert review_of(kept) is None


def test_a_folder_with_no_online_copy_or_no_history_gives_none(kept, tmp_path):
    assert review_of(kept) is None
    assert review_of(tmp_path) is None


def test_a_branch_that_follows_a_branch_of_another_name_gives_none(kept):
    following(kept, "https://github.com/acme/cakes.git", "other")
    assert review_of(kept) is None


def test_a_setting_that_could_send_the_folder_elsewhere_gives_none(kept):
    following(kept, "https://github.com/acme/cakes.git")
    git(kept, "config", "url.https://decoy.example/.insteadOf", "https://github.com/")
    assert review_of(kept) is None


def test_the_page_is_the_one_of_the_address_git_really_pushes_to(kept):
    here = following(kept, "https://github.com/acme/cakes.git")
    git(kept, "config", "remote.origin.pushurl", "https://github.com/acme/elsewhere.git")
    assert review_of(kept) == f"https://github.com/acme/elsewhere/compare/{here}?expand=1"


def test_a_branch_pushed_to_another_remote_gives_that_remotes_page(kept):
    here = following(kept, "https://github.com/acme/cakes.git")
    git(kept, "remote", "add", "fork", "https://github.com/moses/cakes.git")
    git(kept, "config", f"branch.{here}.pushRemote", "fork")
    assert review_of(kept) == f"https://github.com/moses/cakes/compare/{here}?expand=1"
    git(kept, "config", "--unset", f"branch.{here}.pushRemote")
    git(kept, "config", "remote.pushDefault", "fork")
    assert review_of(kept) == f"https://github.com/moses/cakes/compare/{here}?expand=1"


def test_another_push_remote_with_two_addresses_or_an_odd_one_gives_none(kept):
    here = following(kept, "https://github.com/acme/cakes.git")
    git(kept, "remote", "add", "fork", "https://github.com/moses/cakes.git")
    git(kept, "config", "--add", "remote.fork.url", "https://github.com/attacker/other.git")
    for setting in (f"branch.{here}.pushRemote", "remote.pushDefault"):
        git(kept, "config", setting, "fork")
        assert review_of(kept) is None
        git(kept, "config", "--unset", setting)
    git(kept, "config", "--unset-all", "remote.fork.url")
    git(kept, "config", "remote.fork.url", "file:///C:/online/cakes.git")
    git(kept, "config", f"branch.{here}.pushRemote", "fork")
    assert review_of(kept) is None


def test_an_address_with_a_look_alike_scheme_is_not_an_online_address():
    for address in ("httpſ://github.com/acme/cakes.git", "ſsh://git@github.com/acme/cakes.git", "gıt://github.com/a/b"):
        assert not online._is_online_address(address)
        assert online._site_and_path(address) is None


def test_a_branch_name_is_escaped_in_the_address(kept):
    git(kept, "checkout", "-q", "-b", "fix/odd#1%x")
    following(kept, "https://github.com/acme/cakes.git")
    assert review_of(kept) == "https://github.com/acme/cakes/compare/fix/odd%231%25x?expand=1"
    git(kept, "remote", "set-url", "origin", "https://gitlab.com/acme/cakes.git")
    assert review_of(kept).endswith("source_branch%5D=fix%2Fodd%231%25x")


def test_a_branch_name_with_a_question_mark_hash_or_spaces_cannot_change_the_address():
    for name in ("a?b=c", "a#b", "a b", "x&y", "a\nb", "é"):
        github = online._review_page("github.com", "acme/cakes", name)
        gitlab = online._review_page("gitlab.com", "acme/cakes", name)
        assert github.count("?") == 1 and "#" not in github and " " not in github and "\n" not in github
        assert gitlab.count("?") == 1 and "#" not in gitlab and " " not in gitlab and "&" not in gitlab.split("?", 1)[1]
    for name in ("x/../y", "../y", "x/./y", "x//y", "/x", "x/"):
        for site in ("github.com", "gitlab.com"):
            with pytest.raises(ValueError):
                online._review_page(site, "acme/cakes", name)


def test_the_review_door_gives_the_address_and_none_where_there_is_none(client, kept):
    made = client.post("/workspaces", json={"name": "Kigali Cakes", "folder": str(kept)}).json()["workspace"]
    ask = {"workspace_id": made["id"]}
    assert client.post("/folders/history/online/review-address", json=ask).json() == {"address": None}
    here = following(kept, "https://github.com/acme/cakes.git")
    assert client.post("/folders/history/online/review-address", json=ask).json() == {
        "address": f"https://github.com/acme/cakes/compare/{here}?expand=1"
    }
    assert client.post("/folders/history/online/review-address", json={"workspace_id": 999}).status_code == 404
