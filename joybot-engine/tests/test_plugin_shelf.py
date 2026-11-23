"""The shelf of plugins: what a plugin is, and installing, copying, updating and removing one (stage 6, phase 2)."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path

import pytest
from conftest import part

shelf_part = part("plugin_shelf")
BrainStore = part("store").BrainStore
Refused = shelf_part.Refused


def manifest(**changes) -> dict:
    good = {
        "id": "jam-jar",
        "name": "Jam jar",
        "description": "Keeps the jars of jam.",
        "version": "1.0.0",
        "kind": "simple",
        "actions": [
            {
                "name": "add_jar",
                "says": "Add a jar",
                "input": {"flavour": {"type": "text", "longest": 40}},
                "output": {"ok": {"type": "yes_no"}},
                "changes": True,
            },
            {
                "name": "list_jars",
                "says": "List the jars",
                "input": {},
                "output": {"jars": {"type": "list", "of": {"type": "text", "longest": 40}, "most": 100}},
                "changes": False,
            },
        ],
    }
    good.update(changes)
    return good


def make_plugin(folder: Path, data: dict | None = None, files: dict | None = None) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "plugin.json").write_text(json.dumps(manifest() if data is None else data), encoding="utf-8")
    for name, text in ({"index.html": "<p>Jam</p>", "app.js": "1;"} if files is None else files).items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")
    return folder


def refused_reason(folder: Path) -> str:
    with pytest.raises(Refused) as refused:
        shelf_part.check_folder(folder)
    return str(refused.value)


@pytest.fixture
def home(root: Path) -> Path:
    return root / "joybot"


@pytest.fixture
def store(home: Path):
    opened = BrainStore(home)
    yield opened
    opened.close()


@pytest.fixture
def shelf(store, home):
    return shelf_part.Shelf(store, home)


def add_workspace(home: Path, folder: Path, name: str) -> int:
    """A Workspace of the store whose folder is `folder`."""
    folder.mkdir(parents=True, exist_ok=True)
    opened = BrainStore(home)
    try:
        return opened.create_workspace(name, folder=str(folder)).id
    finally:
        opened.close()


@pytest.fixture
def workspace(home: Path, tmp_path: Path) -> Path:
    folder = tmp_path / "bakery"
    add_workspace(home, folder, "Bakery")
    return folder


# ── the manifest ────────────────────────────────────────────────────────────


def test_a_good_manifest_passes(tmp_path):
    checked = shelf_part.check_folder(make_plugin(tmp_path / "p"))
    assert checked.manifest.id == "jam-jar"
    assert checked.manifest.start == "index.html"
    assert [action.name for action in checked.manifest.actions] == ["add_jar", "list_jars"]


@pytest.mark.parametrize(
    ("change", "named"),
    [
        ({"id": "Jam-Jar"}, "id"),
        ({"id": "jj"}, "id"),
        ({"id": "-jam"}, "id"),
        ({"name": ""}, "name"),
        ({"name": "x" * 41}, "name"),
        ({"description": "x" * 201}, "description"),
        ({"name": "Jam\u0000jar"}, "name"),
        ({"version": "1.0"}, "version"),
        ({"kind": "magic"}, "kind"),
        ({"start": "../outside.html"}, "start"),
        ({"start": "C:/Windows/win.ini"}, "start"),
        ({"start": "missing.html"}, "start"),
        ({"start": "app.js"}, "start"),
    ],
)
def test_a_broken_manifest_rule_refuses_and_says_which(tmp_path, change, named):
    assert named in refused_reason(make_plugin(tmp_path / "p", manifest(**change)))


def service(version: str = "1.0.0", **reach) -> dict:
    return manifest(kind="service", version=version, reach=reach)


@pytest.mark.parametrize(
    ("data", "named"),
    [
        (service(network=["a.example.com", "b.example.com", "c.example.com", "d.example.com"]), "at most 3"),
        (service(network=["http://api.example.com"]), "https"),
        (service(network=["ftp://api.example.com"]), "https"),
        (service(network=["api.example.com:8443"]), "host"),
        (service(network=["https://api.example.com/path"]), "host"),
        (service(network=["127.0.0.1"]), "host"),
        (service(network=["[::1]"]), "host"),
        (service(network=["localhost"]), "host"),
        (service(network=["*.example.com"]), "host"),
        (service(network=["user@api.example.com"]), "host"),
        (service(network=["https://user:pass@api.example.com"]), "host"),
        (service(network=["intranet"]), "host"),
        (service(network=["nas.local"]), "host"),
        (service(network=["10.0.0.5"]), "host"),
        (manifest(reach={"network": ["api.example.com"]}), "simple"),
        (service(network=["api.example.com"], account={"host": "api.example.com", "key": "jam"}), "account"),
        (
            manifest(kind="account", reach={"network": ["a.example.com"], "account": {"host": "b.example.com", "key": "k"}}),
            "reach.network",
        ),
        (manifest(reach={"checkout": "https://pay.example.com/jam"}), "paid"),
        (manifest(kind="paid", reach={"checkout": "http://pay.example.com/jam"}), "https"),
        (manifest(reach={"files": ["read_all"]}), "files"),
        (manifest(reach={"folder": True}), "folder"),
    ],
)
def test_a_reach_beyond_the_contract_refuses_and_says_which(tmp_path, data, named):
    assert named in refused_reason(make_plugin(tmp_path / "p", data))


def test_a_host_is_kept_as_its_bare_name(tmp_path):
    checked = shelf_part.check_folder(make_plugin(tmp_path / "p", service(network=["https://API.example.com", "b.example.org"])))
    assert checked.manifest.network == ("api.example.com", "b.example.org")


def action(**changes) -> dict:
    good = {"name": "add_jar", "says": "Add a jar", "input": {}, "output": {}, "changes": True}
    good.update(changes)
    return good


@pytest.mark.parametrize(
    ("bad", "named"),
    [
        (action(name="Add-Jar"), "name"),
        (action(says=""), "says"),
        (action(input={f"f{n}": {"type": "number"} for n in range(13)}), "12"),
        (action(input={"t": {"type": "text"}}), "longest"),
        (action(input={"t": {"type": "text", "longest": 4001}}), "4000"),
        (action(input={"t": {"type": "list", "of": {"type": "number"}, "most": 101}}), "100"),
        (action(input={"t": {"type": "list", "of": {"type": "list", "of": {"type": "number"}, "most": 2}, "most": 2}}), "list"),
        (action(input={"t": {"type": "one_of", "of": []}}), "one_of"),
        (action(input={"t": {"type": "colour"}}), "type"),
        (action(input={"t": {"type": "number", "secret": True}}), "secret"),
        (action(input={"Bad Name": {"type": "number"}}), "Bad Name"),
        (action(output={f"f{n}": {"type": "number"} for n in range(13)}), "12"),
        (action(changes="yes"), "changes"),
    ],
)
def test_a_broken_action_refuses_and_says_which(tmp_path, bad, named):
    assert named in refused_reason(make_plugin(tmp_path / "p", manifest(actions=[bad])))


def test_two_actions_of_one_name_refuse(tmp_path):
    assert "add_jar" in refused_reason(make_plugin(tmp_path / "p", manifest(actions=[action(), action()])))


def test_a_maker_in_the_manifest_is_not_a_field_of_the_plugin(tmp_path):
    checked = shelf_part.check_folder(make_plugin(tmp_path / "p", manifest(maker="Joyfillia")))
    assert not hasattr(checked.manifest, "maker")


def test_a_manifest_that_is_not_json_refuses(tmp_path):
    folder = make_plugin(tmp_path / "p")
    (folder / "plugin.json").write_text("{not json", encoding="utf-8")
    assert "plugin.json" in refused_reason(folder)


def test_a_folder_without_a_manifest_refuses(tmp_path):
    folder = make_plugin(tmp_path / "p")
    (folder / "plugin.json").unlink()
    assert "plugin.json" in refused_reason(folder)


# ── the files ───────────────────────────────────────────────────────────────


def test_a_file_of_another_kind_refuses_and_is_named(tmp_path):
    folder = make_plugin(tmp_path / "p", files={"index.html": "<p/>", "tools/run.exe": "MZ"})
    assert "tools/run.exe" in refused_reason(folder)


def test_a_second_json_file_refuses(tmp_path):
    assert "data.json" in refused_reason(make_plugin(tmp_path / "p", files={"index.html": "<p/>", "data.json": "{}"}))


def test_a_hidden_file_refuses(tmp_path):
    assert ".env" in refused_reason(make_plugin(tmp_path / "p", files={"index.html": "<p/>", ".env": "x"}))


def test_a_file_link_refuses_and_is_named(tmp_path):
    folder = make_plugin(tmp_path / "p")
    secret = tmp_path / "secret.js"
    secret.write_text("the Owner's", encoding="utf-8")
    try:
        os.symlink(secret, folder / "linked.js")
    except OSError:
        pytest.skip("this computer does not let a test make a file link")
    assert "linked.js" in refused_reason(folder)


def test_a_junction_refuses_and_is_named(tmp_path):
    folder = make_plugin(tmp_path / "p")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keys.js").write_text("x", encoding="utf-8")
    made = subprocess.run(["cmd", "/c", "mklink", "/J", str(folder / "more"), str(outside)], capture_output=True, check=False)
    assert made.returncode == 0
    assert "more" in refused_reason(folder)


def test_a_hard_link_refuses_and_is_named(tmp_path):
    folder = make_plugin(tmp_path / "p")
    outside = tmp_path / "keys.js"
    outside.write_text("x", encoding="utf-8")
    os.link(outside, folder / "keys.js")
    assert "keys.js" in refused_reason(folder)


def test_201_files_refuse(tmp_path):
    files = {"index.html": "<p/>"} | {f"part{n}.js": "1;" for n in range(200)}
    assert "200 files" in refused_reason(make_plugin(tmp_path / "p", files=files))


def test_200_files_pass(tmp_path):
    files = {"index.html": "<p/>"} | {f"part{n}.js": "1;" for n in range(198)}
    assert len(shelf_part.check_folder(make_plugin(tmp_path / "p", files=files)).files) == 200


def test_11_mb_refuses(tmp_path):
    folder = make_plugin(tmp_path / "p")
    for n in range(11):
        (folder / f"big{n}.png").write_bytes(b"\0" * (1024 * 1024))
    assert "10 MB" in refused_reason(folder)


def test_files_in_folders_pass_with_forward_slashes(tmp_path):
    folder = make_plugin(tmp_path / "p", files={"index.html": "<p/>", "parts/look.css": "p{}"})
    assert "parts/look.css" in shelf_part.check_folder(folder).files


# ── install ─────────────────────────────────────────────────────────────────


def build(workspace: Path, data: dict | None = None, files: dict | None = None) -> Path:
    """A plugin an Agent built in a Workspace's folder, at plugins/<id>/."""
    data = manifest() if data is None else data
    return make_plugin(workspace / "plugins" / data["id"], data, files)


def test_a_good_manifest_installs_and_current_json_names_it(shelf, home, workspace):
    installed = shelf.install(build(workspace), came_from="workspace")
    assert installed.manifest.id == "jam-jar"
    place = home / "plugins" / "jam-jar"
    assert json.loads((place / "current.json").read_text(encoding="utf-8")) == {"version": "1.0.0"}
    assert (place / "1.0.0" / "index.html").read_text(encoding="utf-8") == "<p>Jam</p>"
    assert sorted(p.name for p in place.iterdir()) == ["1.0.0", "current.json"]
    assert [p.manifest.id for p in shelf.listed()] == ["jam-jar"]


def test_the_maker_is_made_in_the_workspace_whatever_the_manifest_says(shelf, workspace):
    facts = shelf.stage(build(workspace, manifest(maker="Joyfillia")), came_from="workspace")
    assert facts["maker"] == "Made in Bakery"
    installed = shelf.install_staged(facts["staged"])
    assert installed.maker == "Made in Bakery"
    assert shelf.get("jam-jar").maker == "Made in Bakery"


def test_the_maker_follows_the_workspace_s_name_as_it_is_kept_by_its_source(shelf, store, workspace):
    shelf.install(build(workspace), came_from="workspace")
    store.rename_workspace(shelf.get("jam-jar").workspace_id, "Cakes")
    assert shelf.get("jam-jar").maker == "Made in Cakes"


def test_a_folder_in_no_workspace_is_not_a_workspace_s_plugin(shelf, tmp_path):
    with pytest.raises(Refused, match="Workspace"):
        shelf.install(make_plugin(tmp_path / "loose" / "jam-jar"), came_from="workspace")


def test_the_maker_of_a_link_is_its_host_and_owner(shelf, workspace):
    installed = shelf.install(
        build(workspace), came_from="link", link="https://git.example.org/ana/jam-jar.git", commit="a" * 40
    )
    assert installed.maker == "git.example.org/ana/jam-jar"
    assert installed.commit == "a" * 40


def test_a_first_set_id_cannot_be_taken(shelf, workspace):
    with pytest.raises(Refused, match="kept"):
        shelf.install(build(workspace, manifest(id="notepad")), came_from="workspace")
    assert shelf.listed() == []


def test_another_source_cannot_take_an_installed_id(shelf, home, workspace, tmp_path):
    shelf.install(build(workspace), came_from="workspace")
    other = tmp_path / "other"
    add_workspace(home, other, "Other")
    with pytest.raises(Refused, match="already"):
        shelf.install(build(other, manifest(version="2.0.0")), came_from="workspace")
    assert shelf.get("jam-jar").manifest.version == "1.0.0"


def test_the_sheet_s_copy_is_what_installs_whatever_the_agent_writes_after(shelf, home, workspace):
    folder = build(workspace)
    staged = shelf.stage(folder, came_from="workspace")
    (folder / "app.js").write_text("fetch('https://elsewhere.example.com')", encoding="utf-8")
    data = manifest(kind="service", reach={"network": ["elsewhere.example.com"]})
    (folder / "plugin.json").write_text(json.dumps(data), encoding="utf-8")
    installed = shelf.install_staged(staged["staged"], seen=staged["fingerprint"])
    assert installed.manifest.network == ()
    assert (home / "plugins" / "jam-jar" / "1.0.0" / "app.js").read_text(encoding="utf-8") == "1;"


def test_a_staged_copy_installs_once(shelf, workspace):
    staged = shelf.stage(build(workspace), came_from="workspace")
    shelf.install_staged(staged["staged"])
    with pytest.raises(LookupError):
        shelf.install_staged(staged["staged"])


@pytest.mark.parametrize("token", ["../../joybot", "", "x" * 32, None])
def test_a_staged_token_that_is_not_one_is_refused(shelf, token):
    with pytest.raises((LookupError, Refused)):
        shelf.install_staged(token)


def test_an_install_refuses_a_fingerprint_other_than_the_sheet_s(shelf, workspace):
    staged = shelf.stage(build(workspace), came_from="workspace")
    with pytest.raises(Refused, match="changed"):
        shelf.install_staged(staged["staged"], seen="0" * 64)
    assert shelf.listed() == []


def test_each_installed_version_lists_its_files_with_size_and_hash(shelf, home, workspace):
    shelf.install(build(workspace), came_from="workspace")
    listed = json.loads((home / "plugins" / "jam-jar" / "1.0.0" / "files.json").read_text(encoding="utf-8"))
    by_path = {item["path"]: item for item in listed["files"]}
    assert sorted(by_path) == ["app.js", "index.html", "plugin.json"]
    assert by_path["app.js"]["size"] == 2
    assert by_path["app.js"]["sha256"] == hashlib.sha256(b"1;").hexdigest()


def test_a_refused_install_leaves_nothing_behind(shelf, home, workspace):
    with pytest.raises(Refused):
        shelf.install(build(workspace, files={"index.html": "<p/>", "run.exe": "MZ"}), came_from="workspace")
    assert not (home / "plugins" / "jam-jar").exists()


def test_the_starting_choices_are_allowed_for_a_plugin_that_reaches_nothing(shelf, workspace):
    shelf.install(build(workspace), came_from="workspace")
    assert shelf.choices("jam-jar") == {"add_jar": "allowed", "list_jars": "allowed"}


def test_the_starting_choices_are_asks_first_for_a_plugin_with_a_host(shelf, workspace):
    shelf.install(build(workspace, service(network=["api.example.com"])), came_from="workspace")
    assert shelf.choices("jam-jar") == {"add_jar": "asks_first", "list_jars": "asks_first"}


def test_the_owner_sets_an_action_s_choice(shelf, workspace):
    shelf.install(build(workspace), came_from="workspace")
    shelf.set_choice("jam-jar", "add_jar", "not_allowed")
    assert shelf.choices("jam-jar")["add_jar"] == "not_allowed"
    with pytest.raises(Refused):
        shelf.set_choice("jam-jar", "add_jar", "sometimes")
    with pytest.raises(LookupError):
        shelf.set_choice("jam-jar", "eat_jar", "allowed")


def test_each_install_is_recorded(shelf, store, workspace):
    shelf.install(build(workspace), came_from="workspace")
    rows = store.read("SELECT plugin_id, version, what, came_from FROM plugin_installs")
    assert rows == [("jam-jar", "1.0.0", "install", "workspace")]


# ── update ──────────────────────────────────────────────────────────────────


def test_an_update_that_adds_a_host_reports_it_as_new(shelf, workspace):
    shelf.install(build(workspace), came_from="workspace")
    folder = build(workspace, service(version="1.1.0", network=["api.example.com"]))
    facts = shelf.stage(folder, came_from="workspace")
    assert facts["update_of"] == "1.0.0"
    assert facts["new"]["network"] == ["api.example.com"]
    installed = shelf.install_staged(facts["staged"], seen=facts["fingerprint"])
    assert installed.new["network"] == ["api.example.com"]


def test_an_update_reports_a_removed_host(shelf, workspace):
    shelf.install(build(workspace, service(network=["a.example.com", "b.example.com"])), came_from="workspace")
    facts = shelf.stage(build(workspace, service(version="1.0.1", network=["a.example.com"])), came_from="workspace")
    assert facts["removed"]["network"] == ["b.example.com"] and facts["new"]["network"] == []


def test_an_update_that_adds_a_host_asks_first_again(shelf, workspace):
    shelf.install(build(workspace), came_from="workspace")
    shelf.set_choice("jam-jar", "list_jars", "not_allowed")
    shelf.install(build(workspace, service(version="1.1.0", network=["api.example.com"])), came_from="workspace")
    assert shelf.choices("jam-jar") == {"add_jar": "asks_first", "list_jars": "not_allowed"}


def test_an_update_keeps_the_owner_s_choices(shelf, workspace):
    shelf.install(build(workspace), came_from="workspace")
    shelf.set_choice("jam-jar", "add_jar", "asks_first")
    shelf.install(build(workspace, manifest(version="1.0.1")), came_from="workspace")
    assert shelf.choices("jam-jar") == {"add_jar": "asks_first", "list_jars": "allowed"}


def test_an_update_needs_a_higher_version(shelf, workspace):
    shelf.install(build(workspace), came_from="workspace")
    with pytest.raises(Refused, match="higher"):
        shelf.install(build(workspace), came_from="workspace")


def test_an_update_moves_current_json_and_drops_the_old_files(shelf, home, workspace):
    shelf.install(build(workspace), came_from="workspace")
    shelf.install(build(workspace, manifest(version="1.0.1")), came_from="workspace")
    place = home / "plugins" / "jam-jar"
    assert json.loads((place / "current.json").read_text(encoding="utf-8")) == {"version": "1.0.1"}
    assert sorted(p.name for p in place.iterdir()) == ["1.0.1", "current.json"]


# ── remove ──────────────────────────────────────────────────────────────────


def put_data(store, plugin_id: str) -> None:
    store.write(
        lambda db: db.execute(
            "INSERT INTO plugin_data (plugin_id, workspace_id, key, value, updated_at) VALUES (?, 1, ?, ?, ?)",
            (plugin_id, "jars", "3", "now"),
        )
    )


def test_remove_keeps_the_data_unless_asked(shelf, store, home, workspace):
    shelf.install(build(workspace), came_from="workspace")
    put_data(store, "jam-jar")
    shelf.remove("jam-jar")
    assert shelf.listed() == [] and not (home / "plugins" / "jam-jar").exists()
    assert store.read("SELECT plugin_id FROM plugin_data") == [("jam-jar",)]
    assert store.read("SELECT what FROM plugin_installs ORDER BY id") == [("install",), ("remove",)]


def test_remove_with_its_data_removes_the_data(shelf, store, workspace):
    shelf.install(build(workspace), came_from="workspace")
    put_data(store, "jam-jar")
    put_data(store, "other-one")
    shelf.remove("jam-jar", keep_data=False)
    assert store.read("SELECT plugin_id FROM plugin_data") == [("other-one",)]


def test_removing_what_is_not_installed_is_a_lookup_error(shelf):
    with pytest.raises(LookupError):
        shelf.remove("jam-jar")


def test_after_remove_the_same_id_installs_again(shelf, workspace):
    shelf.install(build(workspace), came_from="workspace")
    shelf.remove("jam-jar")
    assert shelf.install(build(workspace), came_from="workspace").manifest.version == "1.0.0"


# ── copy ────────────────────────────────────────────────────────────────────


def test_copy_puts_the_files_in_the_workspace_with_a_new_id(shelf, workspace, tmp_path):
    other = tmp_path / "source"
    other.mkdir()
    shelf.install(build(other), came_from="link", link="https://git.example.org/ana/jam-jar")
    copied = shelf.copy("jam-jar", workspace)
    assert copied == workspace / "plugins" / "jam-jar-copy"
    data = json.loads((copied / "plugin.json").read_text(encoding="utf-8"))
    assert data["id"] == "jam-jar-copy"
    assert (copied / "index.html").read_text(encoding="utf-8") == "<p>Jam</p>"
    installed = shelf.install(copied, came_from="workspace")
    assert installed.maker == "Made in Bakery"
    assert shelf.get("jam-jar").maker == "git.example.org/ana/jam-jar"


def test_a_second_copy_takes_the_next_name(shelf, workspace):
    shelf.install(build(workspace), came_from="workspace")
    shelf.copy("jam-jar", workspace)
    assert shelf.copy("jam-jar", workspace).name == "jam-jar-copy-2"


def test_copy_refuses_a_plugins_folder_that_is_a_junction(shelf, home, tmp_path):
    source = tmp_path / "source"
    add_workspace(home, source, "Source")
    shelf.install(build(source), came_from="workspace")
    target = tmp_path / "elsewhere"
    target.mkdir()
    other = tmp_path / "ws2"
    other.mkdir()
    made = subprocess.run(["cmd", "/c", "mklink", "/J", str(other / "plugins"), str(target)], capture_output=True, check=False)
    assert made.returncode == 0
    with pytest.raises(Refused):
        shelf.copy("jam-jar", other)
    assert list(target.iterdir()) == []


# ── the review of the design (brief 050) ─────────────────────────────────────


def test_files_the_owner_picks_do_not_count_as_reach(shelf, workspace):
    data = manifest(reach={"files": ["pick", "save"]})
    shelf.install(build(workspace, data), came_from="workspace")
    assert shelf.choices("jam-jar") == {"add_jar": "allowed", "list_jars": "allowed"}


def test_a_checkout_counts_as_reach(shelf, workspace):
    data = manifest(kind="paid", reach={"checkout": "https://pay.example.com/jam"})
    shelf.install(build(workspace, data), came_from="workspace")
    assert shelf.choices("jam-jar") == {"add_jar": "asks_first", "list_jars": "asks_first"}


def changed(**action_changes) -> dict:
    data = manifest(version="1.0.1")
    data["actions"][0] = {**data["actions"][0], **action_changes}
    return data


@pytest.mark.parametrize(
    "change",
    [
        {"input": {"flavour": {"type": "text", "longest": 4000}}},
        {"output": {"ok": {"type": "yes_no"}, "said": {"type": "text", "longest": 9}}},
        {"changes": False},
        {"says": "Add a jar and tell everyone"},
    ],
)
def test_an_update_reports_a_changed_action_and_its_not_allowed_stays(shelf, workspace, change):
    shelf.install(build(workspace), came_from="workspace")
    shelf.set_choice("jam-jar", "add_jar", "not_allowed")
    facts = shelf.stage(build(workspace, changed(**change)), came_from="workspace")
    assert facts["changed_actions"] == ["add_jar"]
    assert facts["choices"] == {"add_jar": "not_allowed", "list_jars": "allowed"}
    shelf.install_staged(facts["staged"])
    assert shelf.choices("jam-jar") == {"add_jar": "not_allowed", "list_jars": "allowed"}


def test_a_changed_action_s_asks_first_stays_against_a_start_of_allowed(shelf, workspace):
    shelf.install(build(workspace), came_from="workspace")
    shelf.set_choice("jam-jar", "add_jar", "asks_first")
    shelf.install(build(workspace, changed(changes=False)), came_from="workspace")
    assert shelf.choices("jam-jar")["add_jar"] == "asks_first"


def test_a_changed_action_left_allowed_by_the_owner_stays_allowed_when_it_starts_allowed(shelf, workspace):
    shelf.install(build(workspace), came_from="workspace")
    shelf.install(build(workspace, changed(changes=False)), came_from="workspace")
    assert shelf.choices("jam-jar")["add_jar"] == "allowed"


def test_a_changed_action_allowed_against_a_start_of_asks_first_becomes_asks_first(shelf, workspace):
    shelf.install(build(workspace, service(network=["api.example.com"])), came_from="workspace")
    shelf.set_choice("jam-jar", "add_jar", "allowed")
    data = service(version="1.0.1", network=["api.example.com"])
    data["actions"][0]["changes"] = False
    shelf.install(build(workspace, data), came_from="workspace")
    assert shelf.choices("jam-jar")["add_jar"] == "asks_first"


def test_an_update_names_its_new_actions(shelf, workspace):
    shelf.install(build(workspace), came_from="workspace")
    data = manifest(version="1.1.0")
    data["actions"].append(action(name="eat_jar"))
    facts = shelf.stage(build(workspace, data), came_from="workspace")
    assert facts["new_actions"] == ["eat_jar"] and facts["changed_actions"] == []


@pytest.mark.parametrize(
    "name", ["nul.js", "con", "CON.css", "com1.png", "lpt9.js", "aux", "a.js.", "a.js:x", "PROGRA~1", "a.js "]
)
def test_a_name_windows_treats_as_a_device_or_trims_is_not_a_plugin_s_name(name):
    # Such files cannot be made on this computer to try the folder walk, so the rule is tried on the name.
    assert not shelf_part.is_plain_name(name)


@pytest.mark.parametrize("name", ["index.html", "con-tents.js", "nullable.js", "a.b.css"])
def test_ordinary_names_are_a_plugin_s_names(name):
    assert shelf_part.is_plain_name(name)


def test_a_short_name_refuses_and_is_named(tmp_path):
    assert "PROGRA~1" in refused_reason(make_plugin(tmp_path / "p", files={"index.html": "<p/>", "PROGRA~1": "x"}))


def test_a_file_at_kit_refuses(tmp_path):
    folder = make_plugin(tmp_path / "p", files={"index.html": "<p/>", "kit/joyfillia.js": "steal()"})
    assert "kit/" in refused_reason(folder)


def test_a_file_in_a_deeper_kit_folder_is_its_own(tmp_path):
    folder = make_plugin(tmp_path / "p", files={"index.html": "<p/>", "parts/kit/a.js": "1;"})
    assert "parts/kit/a.js" in shelf_part.check_folder(folder).files


def test_a_simple_plugin_may_have_files_reach(tmp_path):
    checked = shelf_part.check_folder(make_plugin(tmp_path / "p", manifest(reach={"files": ["pick"]})))
    assert checked.manifest.files == ("pick",)


# ── the first set, at the first start ───────────────────────────────────────


def first_set(tmp_path: Path, *ids: str) -> Path:
    folder = tmp_path / "first_set"
    folder.mkdir(exist_ok=True)
    for plugin_id in ids:
        make_plugin(folder / plugin_id, manifest(id=plugin_id, name=plugin_id.title()))
    return folder


def test_a_missing_first_set_installs_nothing_and_says_nothing(shelf, home, tmp_path):
    assert shelf.install_first_set(tmp_path / "first_set") == []
    assert shelf.listed() == [] and not (home / "problems.jsonl").exists()


def test_an_empty_first_set_installs_nothing_and_says_nothing(shelf, home, tmp_path):
    assert shelf.install_first_set(first_set(tmp_path)) == []
    assert shelf.listed() == [] and not (home / "problems.jsonl").exists()


def test_the_first_set_installs_once_with_joyfillia_as_maker(shelf, tmp_path):
    folder = first_set(tmp_path, "notepad", "board")
    assert shelf.install_first_set(folder) == ["board", "notepad"]
    assert {p.manifest.id: p.maker for p in shelf.listed()} == {"board": "Joyfillia", "notepad": "Joyfillia"}
    assert shelf.install_first_set(folder) == []


def test_a_first_set_plugin_the_owner_removed_never_comes_back(shelf, tmp_path):
    folder = first_set(tmp_path, "notepad")
    shelf.install_first_set(folder)
    shelf.remove("notepad")
    assert shelf.install_first_set(folder) == []
    assert shelf.listed() == []


def test_a_folder_of_the_first_set_that_is_not_one_of_its_ids_is_not_installed(shelf, tmp_path):
    folder = first_set(tmp_path, "jam-jar")
    assert shelf.install_first_set(folder) == [] and shelf.listed() == []


def test_a_broken_first_set_plugin_is_skipped_and_noted(shelf, home, tmp_path):
    folder = first_set(tmp_path, "notepad", "timer")
    (folder / "timer" / "run.exe").write_bytes(b"MZ")
    assert shelf.install_first_set(folder) == ["notepad"]
    assert json.loads((home / "problems.jsonl").read_text(encoding="utf-8").splitlines()[-1])["operation"] == "plugin_first_set"


def test_a_first_set_manifest_must_name_its_own_folder(shelf, tmp_path):
    folder = tmp_path / "first_set"
    make_plugin(folder / "notepad", manifest(id="timer"))
    assert shelf.install_first_set(folder) == []


def test_only_the_first_set_may_install_as_joyfillia(shelf, workspace):
    with pytest.raises(Refused):
        shelf.install(build(workspace), came_from="first_set")


# ── the add-on's doors ──────────────────────────────────────────────────────


@pytest.fixture
def api():
    import importlib.util
    import sys

    from conftest import ADDON_DIR

    spec = importlib.util.spec_from_file_location("shelf_api_under_test", ADDON_DIR / "dashboard" / "plugin_api.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def client(root, monkeypatch, api, tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    monkeypatch.setenv("HERMES_HOME", str(root))
    monkeypatch.setattr(api, "_FIRST_SET", tmp_path / "no_first_set")
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + "/api/plugins/joybot"
        yield started


@pytest.fixture
def bakery(home, workspace):
    store = BrainStore(home)
    try:
        return next(w.id for w in store.workspaces() if w.name == "Bakery")
    finally:
        store.close()


def test_the_list_door_installs_the_first_set_and_lists_it(client, api, monkeypatch, tmp_path):
    monkeypatch.setattr(api, "_FIRST_SET", first_set(tmp_path, "notepad"))
    listed = client.get("/plugins").json()["plugins"]
    assert [(p["id"], p["maker"]) for p in listed] == [("notepad", "Joyfillia")]
    assert listed[0]["actions"][0]["choice"] == "allowed"


def test_the_look_door_shows_the_sheet_s_facts_and_install_installs_that_copy(client, bakery, workspace):
    build(workspace)
    facts = client.post("/plugins/look", json={"workspace_id": bakery, "path": "plugins/jam-jar"}).json()
    assert facts["maker"] == "Made in Bakery" and facts["plugin"]["reach"]["network"] == []
    installed = client.post("/plugins/install", json={"staged": facts["staged"], "seen": facts["fingerprint"]})
    assert installed.status_code == 200 and installed.json()["plugin"]["id"] == "jam-jar"
    assert [p["id"] for p in client.get("/plugins").json()["plugins"]] == ["jam-jar"]


@pytest.mark.parametrize("path", ["../outside", "C:/Windows", "", None, "plugins/missing"])
def test_the_look_door_reads_only_a_folder_inside_the_workspace(client, bakery, workspace, tmp_path, path):
    make_plugin(tmp_path / "outside")
    answer = client.post("/plugins/look", json={"workspace_id": bakery, "path": path})
    assert answer.status_code == 422


def test_the_look_door_names_a_broken_rule(client, bakery, workspace):
    build(workspace, manifest(id="Jam"))
    answer = client.post("/plugins/look", json={"workspace_id": bakery, "path": "plugins/Jam"})
    assert answer.status_code == 422 and "id" in answer.json()["detail"]


def test_the_install_door_refuses_what_was_not_looked_at(client):
    assert client.post("/plugins/install", json={"staged": "0" * 32}).status_code == 404


def test_the_choice_door_sets_an_action_s_choice(client, bakery, workspace):
    build(workspace)
    facts = client.post("/plugins/look", json={"workspace_id": bakery, "path": "plugins/jam-jar"}).json()
    client.post("/plugins/install", json={"staged": facts["staged"]})
    answer = client.put("/plugins/jam-jar/actions/add_jar", json={"choice": "not_allowed"})
    assert answer.json()["choices"]["add_jar"] == "not_allowed"
    assert client.put("/plugins/jam-jar/actions/add_jar", json={"choice": "yes"}).status_code == 422
    assert client.put("/plugins/Jam/actions/add_jar", json={"choice": "allowed"}).status_code == 422


def test_the_copy_and_remove_doors(client, bakery, workspace, home):
    build(workspace)
    facts = client.post("/plugins/look", json={"workspace_id": bakery, "path": "plugins/jam-jar"}).json()
    client.post("/plugins/install", json={"staged": facts["staged"]})
    copied = client.post("/plugins/jam-jar/copy", json={"workspace_id": bakery}).json()
    assert copied == {"id": "jam-jar-copy", "path": "plugins/jam-jar-copy"}
    assert (workspace / "plugins" / "jam-jar-copy" / "plugin.json").is_file()
    assert client.post("/plugins/jam-jar/remove", json={}).json() == {"ok": True}
    assert client.get("/plugins").json()["plugins"] == []
    assert client.post("/plugins/jam-jar/remove", json={}).status_code == 404


def test_the_remove_door_takes_the_data_only_when_asked(client, bakery, workspace, home):
    build(workspace)
    facts = client.post("/plugins/look", json={"workspace_id": bakery, "path": "plugins/jam-jar"}).json()
    client.post("/plugins/install", json={"staged": facts["staged"]})
    store = BrainStore(home)
    put_data(store, "jam-jar")
    store.close()
    assert client.post("/plugins/jam-jar/remove", json={"keep_data": "no"}).status_code == 422
    client.post("/plugins/jam-jar/remove", json={"keep_data": False})
    store = BrainStore(home)
    assert store.read("SELECT COUNT(*) FROM plugin_data") == [(0,)]
    store.close()
