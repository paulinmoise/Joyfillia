"""A plugin from a link: the rules of its address, the fetch, and the update (stage 6, phase 7).

Nothing here reaches the internet. The address rules are tested on their own; the real network step is
tested with its resolver and its connection stood in for; the fetch is tested on a git repository made
in a temporary folder, reached through the test's own stand-in for the network step, which is given the
https address (the address check is not skipped) and maps it to that folder.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import part

link = part("plugin_link")
Refused = part("plugin_shelf").Refused


# ── the address, on its own ──────────────────────────────────────────────────

REFUSED = {
    "ssh": "ssh://git@git.example.org/ana/timer.git",
    "scp": "git@git.example.org:ana/timer.git",
    "file": "file:///C:/plugins/timer",
    "drive": r"C:\plugins\timer",
    "drive-slash": "C:/plugins/timer",
    "share": r"\\nas\plugins\timer",
    "share-slash": "//nas/plugins/timer",
    "git": "git://git.example.org/ana/timer.git",
    "http": "http://git.example.org/ana/timer.git",
    "ipv4": "https://127.0.0.1/ana/timer.git",
    "ipv6": "https://[::1]/ana/timer.git",
    "private": "https://10.0.0.5/ana/timer.git",
    "localhost": "https://localhost/ana/timer.git",
    "one-label": "https://intranet/ana/timer.git",
    "dot-local": "https://nas.local/ana/timer.git",
    "port": "https://git.example.org:8443/ana/timer.git",
    "user": "https://user@git.example.org/ana/timer.git",
    "user-pass": "https://ana:secret@git.example.org/ana/timer.git",
    "octal": "https://0177.0.0.1/ana/timer.git",
    "number": "https://2130706433/ana/timer.git",
    "trailing-dot": "https://localhost./ana/timer.git",
    "ext": "ext::sh -c touch% /tmp/x",
    "no-path": "https://git.example.org/",
    "dot-dot": "https://git.example.org/ana/../timer.git",
    "percent": "https://git.example.org/ana/%2e%2e/timer.git",
    "query": "https://git.example.org/ana/timer.git?x=1",
    "fragment": "https://git.example.org/ana/timer.git#main",
    "space": "https://git.example.org/ana/ti mer.git",
    "backslash": "https://git.example.org\\ana\\timer.git",
    "newline": "https://git.example.org/ana/\ntimer.git",
    "unicode": "https://gіt.example.org/ana/timer.git",
    "empty": "",
}


@pytest.mark.parametrize("address", REFUSED.values(), ids=REFUSED.keys())
def test_an_address_off_the_rules_is_refused(address):
    with pytest.raises(Refused):
        link.checked_address(address)


def test_an_address_that_is_not_text_is_refused():
    with pytest.raises(Refused):
        link.checked_address(None)


def test_https_to_a_named_host_passes_and_is_kept_plain():
    checked = link.checked_address("  HTTPS://Git.Example.org:443/ana/timer.git/ ")
    assert (checked.host, checked.path, checked.url) == ("git.example.org", "/ana/timer.git", "https://git.example.org/ana/timer.git")


@pytest.mark.parametrize("folder", ["../up", "/abs", "C:/x", "a\\b", "a//b", ".git/x", "a/./b", "x" * 300], ids=lambda f: f[:8])
def test_a_folder_inside_the_repository_off_the_rules_is_refused(folder):
    with pytest.raises(Refused):
        link.checked_folder(folder)


def test_a_folder_inside_the_repository_is_kept_with_forward_slashes():
    assert link.checked_folder(" plugins/timer/ ") == "plugins/timer"
    assert link.checked_folder("") == ""
    assert link.checked_folder(None) == ""


def test_a_link_s_source_is_its_address_and_folder_and_reads_back():
    address = link.checked_address("https://git.example.org/ana/set.git")
    source = link.link_source(address, "plugins/timer")
    assert source == "https://git.example.org/ana/set.git#plugins/timer"
    back, folder = link.read_source(source)
    assert (back, folder) == (address, "plugins/timer")
    assert link.read_source(link.link_source(address, "")) == (address, "")


# ── the real network step, its resolver and its connection stood in for ─────

ADVERTISEMENT = "application/x-git-upload-pack-advertisement"
PUBLIC = "93.184.216.34"
TIMER = "https://git.example.org/ana/timer.git"


class Wire:
    """The network as the real step sees it: what a name resolves to, and what each request answers."""

    def __init__(self, addresses=(PUBLIC,), answers=None):
        self.addresses = list(addresses)
        self.answers = list(answers or [(200, None, ADVERTISEMENT)])
        self.resolved: list[str] = []
        self.asked: list[tuple[str, str, str]] = []

    def resolve(self, host):
        self.resolved.append(host)
        return self.addresses

    def ask(self, pinned, host, target):
        self.asked.append((pinned, host, target))
        return self.answers.pop(0)

    def internet(self):
        return link.Internet(resolve=self.resolve, ask=self.ask)


NOT_PUBLIC = {
    "loopback": "127.0.0.1",
    "private-10": "10.0.0.5",
    "private-192": "192.168.1.1",
    "link-local": "169.254.169.254",
    "shared": "100.64.0.1",
    "zero": "0.0.0.0",
    "v6-loopback": "::1",
    "v6-link-local": "fe80::1",
    "v6-unique-local": "fd00::1",
    "v6-mapped": "::ffff:127.0.0.1",
    "v6-scoped": "fe80::1%2",
    "multicast": "224.0.0.1",
    "not-an-address": "git.example.org",
}


@pytest.mark.parametrize("resolved", NOT_PUBLIC.values(), ids=NOT_PUBLIC.keys())
def test_a_name_that_resolves_off_the_internet_is_refused_before_it_is_asked(resolved):
    wire = Wire(addresses=[resolved])
    with pytest.raises(Refused):
        wire.internet().reach(link.checked_address(TIMER))
    assert wire.asked == []


def test_one_address_off_the_internet_among_public_ones_is_refused():
    wire = Wire(addresses=[PUBLIC, "10.0.0.5"])
    with pytest.raises(Refused):
        wire.internet().reach(link.checked_address(TIMER))
    assert wire.asked == []


def test_a_name_that_resolves_to_nothing_is_refused():
    with pytest.raises(Refused):
        Wire(addresses=[]).internet().reach(link.checked_address(TIMER))


def test_git_is_pinned_to_the_checked_address_and_follows_no_redirect_of_its_own():
    wire = Wire()
    reached = wire.internet().reach(link.checked_address(TIMER))
    assert reached.url == TIMER
    assert wire.asked == [(PUBLIC, "git.example.org", "/ana/timer.git/info/refs?service=git-upload-pack")]
    settings = list(reached.settings)
    assert "http.followRedirects=false" in settings
    assert f"http.curloptResolve=git.example.org:443:{PUBLIC}" in settings
    assert "protocol.https.allow=always" in settings
    assert not any(s.startswith("protocol.") and s != "protocol.https.allow=always" for s in settings)


def test_an_ipv6_pin_is_written_in_brackets():
    reached = Wire(addresses=["2606:2800:220:1:248:1893:25c8:1946"]).internet().reach(link.checked_address(TIMER))
    assert "http.curloptResolve=git.example.org:443:[2606:2800:220:1:248:1893:25c8:1946]" in reached.settings


def test_an_ipv4_address_is_pinned_before_an_ipv6_one():
    reached = Wire(addresses=["2606:2800:220:1:248:1893:25c8:1946", PUBLIC]).internet().reach(link.checked_address(TIMER))
    assert f"http.curloptResolve=git.example.org:443:{PUBLIC}" in reached.settings


def test_a_redirect_to_another_host_is_refused():
    wire = Wire(answers=[(301, "https://evil.example.net/ana/timer.git/info/refs?service=git-upload-pack", "")])
    with pytest.raises(Refused) as refused:
        wire.internet().reach(link.checked_address(TIMER))
    assert "evil.example.net" in str(refused.value)
    assert len(wire.asked) == 1


@pytest.mark.parametrize(
    "location",
    [
        "http://git.example.org/ana/timer.git/info/refs?service=git-upload-pack",
        "https://127.0.0.1/ana/timer.git/info/refs?service=git-upload-pack",
        "https://git.example.org:8443/ana/timer.git/info/refs?service=git-upload-pack",
        "https://user@git.example.org/ana/timer.git/info/refs?service=git-upload-pack",
        "https://git.example.org/somewhere/else",
        "file:///C:/x/info/refs?service=git-upload-pack",
        "",
    ],
    ids=["http", "ip", "port", "user", "odd-tail", "file", "empty"],
)
def test_a_redirect_off_the_rules_is_refused(location):
    wire = Wire(answers=[(302, location, "")])
    with pytest.raises(Refused):
        wire.internet().reach(link.checked_address(TIMER))
    assert len(wire.asked) == 1


def test_a_redirect_on_the_same_host_is_followed_and_checked_again():
    wire = Wire(answers=[(301, "/ana/clock.git/info/refs?service=git-upload-pack", ""), (200, None, ADVERTISEMENT)])
    reached = wire.internet().reach(link.checked_address(TIMER))
    assert reached.url == "https://git.example.org/ana/clock.git"
    assert [target for _, _, target in wire.asked][-1] == "/ana/clock.git/info/refs?service=git-upload-pack"
    assert {pinned for pinned, _, _ in wire.asked} == {PUBLIC}


def test_redirects_without_end_are_refused():
    hop = (307, "/ana/timer.git/info/refs?service=git-upload-pack", "")
    wire = Wire(answers=[hop] * 10)
    with pytest.raises(Refused):
        wire.internet().reach(link.checked_address(TIMER))
    assert len(wire.asked) <= 4


@pytest.mark.parametrize("answer", [(404, None, "text/html"), (401, None, ""), (500, None, ""), (200, None, "text/html")], ids=["404", "401", "500", "not-git"])
def test_an_answer_that_is_not_a_public_repository_is_refused(answer):
    with pytest.raises(Refused):
        Wire(answers=[answer]).internet().reach(link.checked_address(TIMER))


# ── the fetch, through the test's own stand-in for the network ──────────────


def git(folder: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(folder), "-c", "user.name=Ana", "-c", "user.email=ana@example.org", *args],
        capture_output=True, text=True, check=True,
    )
    return done.stdout.strip()


def plugin_json(version: str = "1.0.0", hosts: tuple[str, ...] = ()) -> str:
    data = {"id": "egg-timer", "name": "Egg timer", "description": "Counts down.", "version": version, "actions": []}
    data["kind"] = "service" if hosts else "simple"
    if hosts:
        data["reach"] = {"network": list(hosts)}
    return json.dumps(data)


def repository(folder: Path, files: dict[str, str | bytes]) -> Path:
    """A git repository with one commit holding `files`."""
    folder.mkdir(parents=True, exist_ok=True)
    git(folder, "init", "-q", "-b", "main")
    commit(folder, files)
    return folder


def commit(folder: Path, files: dict[str, str | bytes], line: str = "a change") -> str:
    for name, content in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
    git(folder, "add", "-A")
    git(folder, "commit", "-q", "-m", line)
    return git(folder, "rev-parse", "HEAD")


class StandIn:
    """The test's stand-in for the network step: given the checked https address, it hands git the
    repository in a temporary folder that address maps to. Every address it is given is kept."""

    def __init__(self, places: dict[str, Path]):
        self.places = places
        self.asked: list[str] = []

    def reach(self, address):
        self.asked.append(address.url)
        return link.Reached(self.places[address.url].as_uri(), ("-c", "protocol.file.allow=always"))


TIMER_FILES = {"plugin.json": plugin_json(), "index.html": "<p>Timer</p>", "app.js": "1;"}


@pytest.fixture
def remote(tmp_path):
    return repository(tmp_path / "remote" / "timer", TIMER_FILES)


@pytest.fixture
def network(remote):
    return StandIn({TIMER: remote})


def test_a_commit_is_fetched_with_its_files_and_nothing_else(tmp_path, remote, network):
    fetched = link.fetch(TIMER, "", into=tmp_path / "work", network=network)
    assert fetched.commit == git(remote, "rev-parse", "HEAD")
    assert fetched.source == TIMER
    assert sorted(p.relative_to(fetched.files).as_posix() for p in fetched.files.rglob("*")) == ["app.js", "index.html", "plugin.json"]
    assert (fetched.files / "index.html").read_text(encoding="utf-8") == "<p>Timer</p>"
    assert network.asked == [TIMER]


@pytest.mark.parametrize("address", REFUSED.values(), ids=REFUSED.keys())
def test_a_refused_address_is_refused_before_any_fetch(tmp_path, address):
    network = StandIn({})
    with pytest.raises(Refused):
        link.fetch(address, "", into=tmp_path / "work", network=network)
    assert network.asked == []
    assert not (tmp_path / "work" / "git").exists()


def test_only_the_named_folder_is_fetched(tmp_path):
    remote = repository(tmp_path / "set", {"README.md": "set", "plugins/timer/plugin.json": plugin_json(), "plugins/timer/index.html": "<p>T</p>"})
    fetched = link.fetch(TIMER, "plugins/timer", into=tmp_path / "work", network=StandIn({TIMER: remote}))
    assert sorted(p.name for p in fetched.files.iterdir()) == ["index.html", "plugin.json"]
    assert fetched.source == TIMER + "#plugins/timer"


def test_a_folder_the_commit_does_not_have_is_refused(tmp_path, network):
    with pytest.raises(Refused):
        link.fetch(TIMER, "plugins/none", into=tmp_path / "work", network=network)


def test_files_a_plugin_may_not_hold_are_left_behind(tmp_path):
    remote = repository(tmp_path / "r", {**TIMER_FILES, "README.md": "x", "LICENSE": "x", ".gitignore": "x", ".github/x.yml": "x"})
    fetched = link.fetch(TIMER, "", into=tmp_path / "work", network=StandIn({TIMER: remote}))
    assert sorted(p.name for p in fetched.files.iterdir()) == ["app.js", "index.html", "plugin.json"]


def test_a_link_inside_the_plugin_is_refused(tmp_path):
    remote = repository(tmp_path / "r", TIMER_FILES)
    blob = subprocess.run(["git", "-C", str(remote), "hash-object", "-w", "--stdin"], input="../../outside", capture_output=True, text=True, check=True).stdout.strip()
    git(remote, "update-index", "--add", "--cacheinfo", f"120000,{blob},secret.js")
    git(remote, "commit", "-q", "-m", "a link")
    with pytest.raises(Refused) as refused:
        link.fetch(TIMER, "", into=tmp_path / "work", network=StandIn({TIMER: remote}))
    assert "secret.js" in str(refused.value)


def test_a_submodule_inside_the_plugin_is_refused(tmp_path):
    remote = repository(tmp_path / "r", TIMER_FILES)
    git(remote, "update-index", "--add", "--cacheinfo", f"160000,{git(remote, 'rev-parse', 'HEAD')},more.js")
    git(remote, "commit", "-q", "-m", "a submodule")
    with pytest.raises(Refused):
        link.fetch(TIMER, "", into=tmp_path / "work", network=StandIn({TIMER: remote}))


def test_large_files_are_not_fetched(tmp_path, monkeypatch):
    """The files are held to the shelf's caps from the commit's tree, before one is read; and large-file
    fetching is off for git (GIT_LFS_SKIP_SMUDGE)."""
    monkeypatch.setattr(part("plugin_shelf"), "MOST_BYTES", 64 * 1024)
    remote = repository(tmp_path / "r", {**TIMER_FILES, "big.png": os.urandom(80 * 1024)})
    read = []
    real = link._git
    monkeypatch.setattr(link, "_git", lambda *args, **kw: (read.append(args), real(*args, **kw))[1])
    with pytest.raises(Refused):
        link.fetch(TIMER, "", into=tmp_path / "work", network=StandIn({TIMER: remote}))
    assert not any("cat-file" in args for args in read)
    assert link._surroundings(tmp_path)["GIT_LFS_SKIP_SMUDGE"] == "1"


def test_more_files_than_the_shelf_takes_are_not_fetched(tmp_path, monkeypatch):
    monkeypatch.setattr(part("plugin_shelf"), "MOST_FILES", 3)
    remote = repository(tmp_path / "r", {**TIMER_FILES, "more.js": "2;"})
    with pytest.raises(Refused):
        link.fetch(TIMER, "", into=tmp_path / "work", network=StandIn({TIMER: remote}))


def test_one_commit_is_fetched_with_depth_one(tmp_path, remote, network):
    commit(remote, {"app.js": "2;"})
    fetched = link.fetch(TIMER, "", into=tmp_path / "work", network=network)
    assert git(tmp_path / "work" / "git", "rev-list", "--all", "--count") == "1"
    assert (fetched.files / "app.js").read_text(encoding="utf-8") == "2;"


MARKER_SCRIPT = "#!/bin/sh\necho ran >> '{marker}'\n"


def test_a_repository_whose_settings_name_a_hook_or_a_filter_runs_nothing(tmp_path, monkeypatch):
    """Hooks and filters named everywhere a git on this computer would look: the repository's own
    settings and hooks, and the Owner's global settings (which this fetch does not read). A marker
    file is never written."""
    marker = tmp_path / "marker"
    hooks = tmp_path / "hooks"
    hooks.mkdir()
    script = MARKER_SCRIPT.format(marker=marker.as_posix())
    for name in ("reference-transaction", "post-checkout", "post-merge", "pre-auto-gc", "post-index-change", "fsmonitor-watchman"):
        (hooks / name).write_text(script, encoding="utf-8")
        (hooks / name).chmod(0o755)
    runner = tmp_path / "run.sh"
    runner.write_text(script, encoding="utf-8")
    runner.chmod(0o755)
    command = runner.as_posix()
    settings = (
        f"[core]\n\thooksPath = {hooks.as_posix()}\n\tfsmonitor = {command}\n\tsshCommand = {command}\n"
        f"\taskPass = {command}\n\talternateRefsCommand = {command}\n"
        f"[filter \"x\"]\n\tsmudge = {command}\n\tclean = {command}\n\tprocess = {command}\n"
        f"[filter \"lfs\"]\n\tsmudge = {command}\n\tprocess = {command}\n"
        f"[credential]\n\thelper = !{command}\n"
        f"[uploadpack]\n\tpackObjectsHook = {command}\n"
        f"[include]\n\tpath = {(tmp_path / 'more.config').as_posix()}\n"
    )
    (tmp_path / "more.config").write_text(f"[core]\n\tfsmonitor = {command}\n", encoding="utf-8")
    remote = repository(tmp_path / "r", {**TIMER_FILES, ".gitattributes": "* filter=x\n*.js filter=lfs\n"})
    with open(remote / ".git" / "config", "a", encoding="utf-8") as kept:
        kept.write(settings)
    for name in ("reference-transaction", "post-checkout", "pre-upload-pack"):
        (remote / ".git" / "hooks" / name).write_text(script, encoding="utf-8")
        (remote / ".git" / "hooks" / name).chmod(0o755)
    owners = tmp_path / "owner.gitconfig"
    owners.write_text(settings, encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(owners))
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / ".gitconfig").write_text(settings, encoding="utf-8")
    fetched = link.fetch(TIMER, "", into=tmp_path / "work", network=StandIn({TIMER: remote}))
    assert (fetched.files / "app.js").read_text(encoding="utf-8") == "1;"
    assert not marker.exists()


@pytest.mark.skipif(sys.platform == "win32", reason="a shell script as a hook needs a POSIX shell; the Windows run covers the settings")
def test_the_hook_test_s_marker_is_written_when_git_reads_the_settings(tmp_path):
    """The positive control of the test above: the same hook, read by a git that is not held back,
    does write the marker. So the test above would see a hook that ran."""
    marker = tmp_path / "marker"
    hooks = tmp_path / "hooks"
    hooks.mkdir()
    (hooks / "reference-transaction").write_text(MARKER_SCRIPT.format(marker=marker.as_posix()), encoding="utf-8")
    (hooks / "reference-transaction").chmod(0o755)
    remote = repository(tmp_path / "r", TIMER_FILES)
    git(tmp_path, "init", "-q", "--bare", "plain")
    git(tmp_path / "plain", "-c", f"core.hooksPath={hooks.as_posix()}", "fetch", "-q", remote.as_uri(), "+HEAD:refs/heads/x")
    assert marker.exists()


def test_the_settings_that_could_start_a_program_are_switched_off_on_the_command_line():
    named = " ".join(link._settings())
    for setting in (
        "core.hooksPath=", "core.fsmonitor=false", "core.sshCommand=false", "credential.helper=", "core.askPass=",
        "protocol.allow=never", "submodule.recurse=false", "fetch.recurseSubmodules=false", "fetch.fsckObjects=true",
        "gc.auto=0", "maintenance.auto=false", "core.alternateRefsCommand=", "http.proxy=", "filter.lfs.smudge=",
        "filter.lfs.process=", "filter.lfs.required=false", "http.sslVerify=true",
    ):
        assert setting in named, setting


def test_git_s_surroundings_drop_every_git_variable_and_proxy_and_read_no_global_settings(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_DIR", "/elsewhere")
    monkeypatch.setenv("GIT_SSL_NO_VERIFY", "1")
    monkeypatch.setenv("GIT_TRACE", "/tmp/trace")
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.example:3128")
    monkeypatch.setenv("all_proxy", "http://proxy.example:3128")
    kept = link._surroundings(tmp_path)
    assert not {"GIT_DIR", "GIT_SSL_NO_VERIFY", "GIT_TRACE", "HTTPS_PROXY", "all_proxy"} & set(kept)
    assert Path(kept["GIT_CONFIG_GLOBAL"]).read_bytes() == b""
    assert kept["GIT_TERMINAL_PROMPT"] == "0" and kept["GIT_LFS_SKIP_SMUDGE"] == "1"


def test_a_git_older_than_the_pin_needs_is_refused(tmp_path, monkeypatch, network):
    monkeypatch.setattr(link, "_git_version", lambda: (2, 36, 0))
    with pytest.raises(Refused):
        link.fetch(TIMER, "", into=tmp_path / "work", network=network)
    assert network.asked == []


# ── to the shelf: look, install the copy looked at, look for an update ──────

shelf_part = part("plugin_shelf")
BrainStore = part("store").BrainStore


@pytest.fixture
def home(root):
    return root / "joybot"


@pytest.fixture
def shelf(home):
    store = BrainStore(home)
    yield shelf_part.Shelf(store, home)
    store.close()


def test_a_look_stages_the_fetched_commit_for_the_sheet_and_leaves_no_fetch_behind(shelf, home, remote, network):
    facts = link.look(shelf, TIMER, "", network=network)
    assert facts["commit"] == git(remote, "rev-parse", "HEAD")
    assert (facts["came_from"], facts["maker"], facts["plugin"]["id"]) == ("link", "git.example.org/ana/timer", "egg-timer")
    assert (home / "plugins" / ".staging" / facts["staged"] / "files" / "index.html").is_file()
    assert list((home / "plugins" / ".fetching").iterdir()) == []


def test_the_yes_installs_the_copy_looked_at_without_fetching_again(shelf, home, remote, network):
    facts = link.look(shelf, TIMER, "", network=network)
    commit(remote, {"app.js": "changed after the look;", "plugin.json": plugin_json("1.0.1")})
    installed = shelf.install_staged(facts["staged"], seen=facts["fingerprint"])
    assert network.asked == [TIMER]
    assert installed.commit == facts["commit"] and installed.came_from == "link" and installed.source == TIMER
    assert (shelf.files_of("egg-timer") / "app.js").read_text(encoding="utf-8") == "1;"
    assert installed.as_dict({})["commit"] == facts["commit"]


def test_a_refused_look_leaves_no_fetch_behind(shelf, home, tmp_path):
    remote = repository(tmp_path / "bad", {"plugin.json": "{not json", "index.html": "x"})
    with pytest.raises(Refused):
        link.look(shelf, TIMER, "", network=StandIn({TIMER: remote}))
    assert list((home / "plugins" / ".fetching").iterdir()) == []
    assert not (home / "plugins" / ".staging").exists() or list((home / "plugins" / ".staging").iterdir()) == []


def test_a_refused_address_makes_no_fetch_place(shelf, home):
    network = StandIn({})
    with pytest.raises(Refused):
        link.look(shelf, "ssh://git@git.example.org/ana/timer.git", "", network=network)
    assert network.asked == [] and not (home / "plugins" / ".fetching").exists()


def test_the_shelf_takes_a_fetched_folder_only_from_its_own_fetch_place(shelf, tmp_path):
    elsewhere = tmp_path / "elsewhere" / "files"
    elsewhere.mkdir(parents=True)
    (elsewhere / "plugin.json").write_text(plugin_json(), encoding="utf-8")
    (elsewhere / "index.html").write_text("x", encoding="utf-8")
    with pytest.raises(Refused):
        shelf.stage_link(elsewhere, link=TIMER, commit="a" * 40)


@pytest.mark.parametrize("bad", ["", "main", "a" * 39, "A" * 40, "a" * 40 + "\n"], ids=["empty", "name", "short", "caps", "newline"])
def test_the_shelf_takes_a_fetched_folder_only_with_a_commit_id(shelf, bad):
    place = shelf.fetch_place()
    (place / "files").mkdir()
    with pytest.raises(Refused):
        shelf.stage_link(place / "files", link=TIMER, commit=bad)
    assert not place.exists()


def test_an_old_fetch_place_is_swept(shelf, home):
    old = shelf.fetch_place()
    os.utime(old, (1, 1))
    shelf.fetch_place()
    assert not old.exists()


def test_look_for_an_update_says_so_when_the_commit_is_the_same(shelf, network):
    facts = link.look(shelf, TIMER, "", network=network)
    shelf.install_staged(facts["staged"])
    assert link.look_for_update(shelf, "egg-timer", network=network) == {"up_to_date": True, "commit": facts["commit"]}


def test_an_update_with_a_new_host_reports_it(shelf, remote, network):
    shelf.install_staged(link.look(shelf, TIMER, "", network=network)["staged"])
    newer = commit(remote, {"plugin.json": plugin_json("1.1.0", hosts=("api.example.com",))})
    facts = link.look_for_update(shelf, "egg-timer", network=network)
    assert facts["commit"] == newer and facts["update_of"] == "1.0.0"
    assert facts["new"]["network"] == ["api.example.com"]
    installed = shelf.install_staged(facts["staged"], seen=facts["fingerprint"])
    assert installed.commit == newer and installed.new["network"] == ["api.example.com"]


def test_an_update_fetches_the_same_folder_of_the_same_address(shelf, tmp_path):
    remote = repository(tmp_path / "set", {"plugins/timer/plugin.json": plugin_json(), "plugins/timer/index.html": "<p>T</p>"})
    network = StandIn({TIMER: remote})
    shelf.install_staged(link.look(shelf, TIMER, "plugins/timer", network=network)["staged"])
    commit(remote, {"plugins/timer/plugin.json": plugin_json("1.0.1")})
    facts = link.look_for_update(shelf, "egg-timer", network=network)
    assert facts["update_of"] == "1.0.0" and facts["plugin"]["version"] == "1.0.1"
    assert network.asked == [TIMER, TIMER]


def test_only_a_plugin_from_a_link_looks_for_an_update(shelf, tmp_path):
    workspace = tmp_path / "bakery"
    store = BrainStore(shelf._home)
    store.create_workspace("Bakery", folder=str(workspace))
    store.close()
    made = workspace / "plugins" / "timer"
    made.mkdir(parents=True)
    (made / "plugin.json").write_text(plugin_json(), encoding="utf-8")
    (made / "index.html").write_text("x", encoding="utf-8")
    shelf.install(made, came_from="workspace")
    network = StandIn({})
    with pytest.raises(Refused):
        link.look_for_update(shelf, "egg-timer", network=network)
    assert network.asked == []


def test_one_fetch_at_a_time(shelf, network):
    with link._one_fetch():
        with pytest.raises(Refused):
            link.look(shelf, TIMER, "", network=network)
    assert network.asked == []
    assert link.look(shelf, TIMER, "", network=network)["commit"]


# ── the add-on's doors ──────────────────────────────────────────────────────


@pytest.fixture
def api():
    import importlib.util

    from conftest import ADDON_DIR

    spec = importlib.util.spec_from_file_location("link_api_under_test", ADDON_DIR / "dashboard" / "plugin_api.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def client(root, monkeypatch, api, tmp_path, remote):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    monkeypatch.setenv("HERMES_HOME", str(root))
    monkeypatch.setattr(api, "_FIRST_SET", tmp_path / "no_first_set")
    stand_in = StandIn({TIMER: remote})
    monkeypatch.setattr(api._part("plugin_link"), "Internet", lambda: stand_in)
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + "/api/plugins/joybot"
        started.stand_in = stand_in
        yield started


def test_the_link_door_shows_the_sheet_and_install_installs_that_commit(client, remote):
    facts = client.post("/plugins/link/look", json={"address": TIMER, "folder": ""}).json()
    assert facts["commit"] == git(remote, "rev-parse", "HEAD") and facts["came_from"] == "link"
    installed = client.post("/plugins/install", json={"staged": facts["staged"], "seen": facts["fingerprint"]}).json()["plugin"]
    assert (installed["commit"], installed["link"], installed["maker"]) == (facts["commit"], TIMER, "git.example.org/ana/timer")
    assert client.stand_in.asked == [TIMER]


@pytest.mark.parametrize(
    "payload",
    [{"address": REFUSED["ssh"]}, {"address": REFUSED["private"]}, {"address": 7}, {}, {"address": TIMER, "folder": "../up"}, {"address": TIMER, "folder": 3}],
    ids=["ssh", "private", "number", "none", "folder-up", "folder-number"],
)
def test_the_link_door_refuses_an_address_off_the_rules_before_any_fetch(client, payload):
    answer = client.post("/plugins/link/look", json=payload)
    assert answer.status_code == 422 and isinstance(answer.json()["detail"], str)
    assert client.stand_in.asked == []


def test_the_update_door_says_up_to_date_then_shows_a_new_commit(client, remote):
    facts = client.post("/plugins/link/look", json={"address": TIMER}).json()
    client.post("/plugins/install", json={"staged": facts["staged"]})
    assert client.post("/plugins/egg-timer/update/look").json() == {"up_to_date": True, "commit": facts["commit"]}
    newer = commit(remote, {"plugin.json": plugin_json("2.0.0", hosts=("api.example.com",))})
    looked = client.post("/plugins/egg-timer/update/look").json()
    assert looked["commit"] == newer and looked["new"]["network"] == ["api.example.com"] and looked["update_of"] == "1.0.0"


def test_the_update_door_does_not_know_a_plugin_that_is_not_installed(client):
    assert client.post("/plugins/nothing-here/update/look").status_code == 404
    assert client.stand_in.asked == []
