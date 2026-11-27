"""The Vault (stage 5, phase 2): values kept by Windows for the Owner's user, in files a program at Low cannot read.

Every test makes its own data folder under %TEMP% (pytest's own folder is shut to Low already, so a Low test
there would prove nothing) and refuses to run against one it did not make. Every value here is made up. No
test prints or keeps the process environment.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

import pytest
from conftest import part

vault_part = part("vault")
store_part = part("store")
low = part("low")

WINDOWS = os.name == "nt"
vault_windows_only = pytest.mark.skipif(not WINDOWS, reason="the Vault keeps values with Windows' own data protection: off Windows it refuses every value")
low_windows_only = pytest.mark.skipif(not WINDOWS, reason="a program at Low, Windows' lowest integrity level, runs only on Windows")
# What runs at Low is the base interpreter (test_low.py: the venv launcher cannot start its base at Low).
PYTHON = getattr(sys, "_base_executable", None) or sys.executable
MARK = ".jf-vault-test"
PLANTED = "made-up-vault-value-7Qz3XkP9wL2m"  # found nowhere but through the three calls
SECOND = "made-up-second-value-Rt5Vn8Yc1Hb4"


def made_here(folder: Path, token: str) -> None:
    """Refuse a data folder this test did not make: the worker's set-up points at a real one."""
    assert (folder / MARK).read_text(encoding="utf-8") == token, f"not a test's own data folder: {folder}"


@pytest.fixture
def data(monkeypatch) -> Path:
    """A throwaway data folder under %TEMP%, with the folder's ordinary permissions, marked as this test's."""
    token = uuid.uuid4().hex
    base = Path(os.environ.get("TEMP") or tempfile.gettempdir()) / f"jf-vault-test-{token[:8]}"
    home = base / "home"
    home.mkdir(parents=True)
    (home / MARK).write_text(token, encoding="utf-8")
    monkeypatch.setenv("HERMES_HOME", str(home))
    made_here(home, token)
    yield home
    made_here(home, token)
    if WINDOWS:
        subprocess.run(["icacls", str(base), "/reset", "/T", "/C", "/Q"], check=False, capture_output=True)
    shutil.rmtree(base, onexc=lambda func, path, _exc: (os.chmod(path, 0o666), func(path)))


@pytest.fixture
def store(data):
    opened = store_part.BrainStore(data / "joybot")
    yield opened
    opened.close()


@pytest.fixture
def vault(store, data):
    opened = vault_part.Vault(store)
    assert data in opened.folder.parents  # only ever the test's own data folder
    return opened


def workspace(store, name: str = "MenyaAI") -> int:
    return store.create_workspace(name).id


# ── a value comes back the same through each of the three calls ──────────────────────────


@vault_windows_only
def test_a_key_comes_back_the_same_to_the_engines_secret_source(vault):
    vault.add("OpenRouter key", "key", PLANTED)
    assert vault.for_secret_source("OpenRouter key") == PLANTED


@vault_windows_only
def test_a_key_comes_back_the_same_to_a_commands_environment_under_its_command_name(vault, store):
    menya = workspace(store)
    vault.add("Delivery service key", "key", PLANTED, host="api.delivery.example")
    vault.choose(menya, ["Delivery service key"])
    assert vault.for_command("Delivery service key", menya) == {"VAULT_DELIVERY_SERVICE_KEY": PLANTED}
    # Found by the name an Agent writes in a command too.
    assert vault.for_command("$VAULT_DELIVERY_SERVICE_KEY", menya) == {"VAULT_DELIVERY_SERVICE_KEY": PLANTED}


@vault_windows_only
def test_a_saved_login_comes_back_the_same_to_a_page_field_on_its_own_site(vault, store):
    shop = workspace(store, "Shop")
    vault.add("Shop admin password", "login", PLANTED, host="shop.example", username="teta@shop.example")
    vault.choose(shop, ["Shop admin password"])
    login = vault.for_page_field("Shop admin password", shop, "https://shop.example/admin/sign-in?next=/")
    assert (login.site, login.username, login.password) == ("shop.example", "teta@shop.example", PLANTED)
    assert PLANTED not in repr(login)


@pytest.mark.parametrize("page", [
    "https://shop.example.evil.example/sign-in",   # the site as a part of another
    "https://evilshop.example/",                    # a name that ends the same
    "https://shop.example@evil.example/",           # the site as a sign-in name
    "https://xn--shp-ted.example/",                 # a look-alike letter
    "https://www.shop.example/",                    # a name below it is another site
    "file:///C:/shop.example/index.html",
    "javascript:alert(1)//shop.example",
    "shop.example",                                 # no page at all
])
@vault_windows_only
def test_a_saved_login_is_refused_on_any_other_site(vault, store, page):
    shop = workspace(store, "Shop")
    vault.add("Shop admin password", "login", PLANTED, host="shop.example", username="teta")
    vault.choose(shop, ["Shop admin password"])
    with pytest.raises(vault_part.VaultRefused) as refused:
        vault.for_page_field("Shop admin password", shop, page)
    assert PLANTED not in str(refused.value)


@vault_windows_only
def test_each_value_goes_only_where_its_kind_belongs(vault, store):
    menya = workspace(store)
    vault.add("Shop admin password", "login", PLANTED, host="shop.example", username="teta")
    vault.add("Database password", "password", SECOND)
    vault.choose(menya, ["Shop admin password", "Database password"])
    with pytest.raises(vault_part.VaultRefused):
        vault.for_command("Shop admin password", menya)  # a login is typed into its page, never a command
    with pytest.raises(vault_part.VaultRefused):
        vault.for_secret_source("Database password")      # the engine's source takes keys only
    with pytest.raises(vault_part.VaultRefused):
        vault.for_page_field("Database password", menya, "https://shop.example/")
    assert vault.for_command("Database password", menya) == {"VAULT_DATABASE_PASSWORD": SECOND}


# ── a name not chosen for a Workspace is refused for it ─────────────────────────────────


@vault_windows_only
def test_a_name_not_chosen_for_a_workspace_is_refused_for_it_with_the_names_that_are(vault, store):
    menya, shop = workspace(store), workspace(store, "Shop")
    vault.add("Delivery service key", "key", PLANTED)
    vault.add("Shop key", "key", SECOND)
    vault.add("Shop admin password", "login", SECOND, host="shop.example", username="teta")
    vault.choose(menya, ["Delivery service key"])
    vault.choose(shop, ["Shop key", "Shop admin password"])

    with pytest.raises(vault_part.NotChosen) as refused:
        vault.for_command("Shop key", menya)
    assert refused.value.chosen == ["Delivery service key"]
    assert "Delivery service key" in str(refused.value) and SECOND not in str(refused.value)
    with pytest.raises(vault_part.NotChosen):
        vault.for_page_field("Shop admin password", menya, "https://shop.example/")
    with pytest.raises(vault_part.NotChosen):
        vault.check("Delivery service key", shop)
    with pytest.raises(vault_part.NotChosen):
        vault.for_command("Nothing like it", menya)  # a name not in the Vault at all is refused the same way


@vault_windows_only
def test_a_workspace_chosen_nothing_is_refused_every_name(vault, store):
    empty = workspace(store, "Empty")
    vault.add("Delivery service key", "key", PLANTED)
    with pytest.raises(vault_part.NotChosen) as refused:
        vault.for_command("Delivery service key", empty)
    assert refused.value.chosen == []


@vault_windows_only
def test_choosing_again_replaces_the_names_of_that_workspace_only(vault, store):
    menya, shop = workspace(store), workspace(store, "Shop")
    vault.add("A key", "key", PLANTED)
    vault.add("B key", "key", SECOND)
    vault.choose(menya, ["A key", "B key"])
    vault.choose(shop, ["A key"])
    assert vault.choose(menya, ["B key"]) == ["B key"]
    assert vault.chosen(shop) == ["A key"]
    with pytest.raises(vault_part.NotChosen):
        vault.for_command("A key", menya)


@vault_windows_only
def test_a_workspace_that_does_not_exist_cannot_be_chosen_for(vault):
    vault.add("A key", "key", PLANTED)
    with pytest.raises(LookupError):
        vault.choose(999, ["A key"])
    with pytest.raises(LookupError):
        vault.for_command("A key", 999)


# ── change, remove, list ───────────────────────────────────────────────────────────────


@vault_windows_only
def test_change_replaces_the_value_and_keeps_its_workspaces(vault, store):
    menya = workspace(store)
    vault.add("Delivery service key", "key", PLANTED, host="api.delivery.example")
    vault.choose(menya, ["Delivery service key"])
    changed = vault.change("Delivery service key", SECOND, host="api.delivery.example")
    assert vault.for_command("Delivery service key", menya) == {"VAULT_DELIVERY_SERVICE_KEY": SECOND}
    assert changed.workspace_ids == (menya,)
    assert len(list(vault.folder.iterdir())) == 1  # replaced, not one more file


@vault_windows_only
def test_remove_forgets_the_value_its_file_and_its_workspaces(vault, store):
    menya = workspace(store)
    vault.add("Delivery service key", "key", PLANTED)
    vault.choose(menya, ["Delivery service key"])
    vault.remove("Delivery service key")
    assert vault.entries() == []
    assert list(vault.folder.iterdir()) == []
    assert vault.chosen(menya) == []
    with pytest.raises(LookupError):
        vault.for_secret_source("Delivery service key")


@vault_windows_only
def test_the_list_gives_names_kinds_and_hosts_never_a_value(vault, store):
    menya = workspace(store)
    vault.add("Shop admin password", "login", PLANTED, host="shop.example", username="teta")
    vault.add("Delivery service key", "key", SECOND, host="api.delivery.example")
    vault.choose(menya, ["Delivery service key"])
    listed = [entry.as_dict() for entry in vault.entries()]
    assert [(one["name"], one["kind"], one["host"], one["workspace_ids"]) for one in listed] == [
        ("Delivery service key", "key", "api.delivery.example", [menya]),
        ("Shop admin password", "login", "shop.example", []),
    ]
    assert PLANTED not in repr(listed) and SECOND not in repr(listed)


@vault_windows_only
def test_two_names_agents_would_write_the_same_way_are_refused(vault):
    vault.add("Delivery key", "key", PLANTED)
    for same in ("delivery key", "Delivery-Key", "DELIVERY_KEY"):
        with pytest.raises(vault_part.VaultRefused):
            vault.add(same, "key", SECOND)
    assert len(vault.entries()) == 1


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "[::1]", "10.0.0.5", "intranet", "app.localhost",
                                  "https://user:pw@api.example.com/", "ftp://api.example.com", ""])
def test_a_key_or_a_login_for_this_computer_or_no_real_site_is_refused(vault, host):
    with pytest.raises(vault_part.VaultRefused):
        vault.add("Shop admin password", "login", PLANTED, host=host, username="teta")
    if host:
        with pytest.raises(vault_part.VaultRefused):
            vault.add("Local key", "key", PLANTED, host=host)
    assert vault.entries() == []


@vault_windows_only
def test_a_host_is_kept_as_the_sites_plain_name(vault):
    assert vault.add("A key", "key", PLANTED, host="https://API.Delivery.Example/v1?x=1").host == "api.delivery.example"


@pytest.mark.parametrize("value", ["", "   ", None, 12, "a\x00b", "x" * 20_000])
def test_an_empty_or_unkeepable_value_is_refused(vault, value):
    with pytest.raises(vault_part.VaultRefused):
        vault.add("A key", "key", value)
    assert vault.entries() == []
    assert not vault.folder.exists() or list(vault.folder.iterdir()) == []


# ── the first-use yes of a saved login ────────────────────────────────────────────────


@vault_windows_only
def test_a_first_use_yes_is_kept_per_agent_until_taken_back(vault):
    vault.add("Shop admin password", "login", PLANTED, host="shop.example", username="teta")
    assert vault.has_yes("Shop admin password", "teta") is False
    vault.keep_yes("Shop admin password", "teta")
    assert vault.has_yes("Shop admin password", "teta") is True
    assert vault.has_yes("Shop admin password", "frank") is False
    assert vault.entry("Shop admin password").yes_agents == ("teta",)
    vault.take_back_yes("Shop admin password", "teta")
    assert vault.has_yes("Shop admin password", "teta") is False


@vault_windows_only
def test_a_login_moved_to_another_site_asks_again(vault):
    vault.add("Shop admin password", "login", PLANTED, host="shop.example", username="teta")
    vault.keep_yes("Shop admin password", "teta")
    vault.change("Shop admin password", PLANTED, host="shop.example", username="teta")
    assert vault.has_yes("Shop admin password", "teta") is True
    vault.change("Shop admin password", PLANTED, host="other-shop.example", username="teta")
    assert vault.has_yes("Shop admin password", "teta") is False


@vault_windows_only
def test_a_yes_is_only_for_a_saved_login(vault):
    vault.add("A key", "key", PLANTED)
    with pytest.raises(vault_part.VaultRefused):
        vault.keep_yes("A key", "teta")


# ── a program at Low cannot read the Vault's files (run here, on Windows: never skipped) ───────

_READ_AT_LOW = ("import os, sys\n"
                "for path in sys.argv[1:]:\n"
                "    try:\n"
                "        os.listdir(path) if os.path.isdir(path) else open(path, 'rb').close()\n"
                "        print('opened')\n"
                "    except OSError:\n"
                "        print('refused')\n")


def _at_low(*paths: Path) -> list[str]:
    """What a program the launcher starts at Low, as it starts an Agent's command, can open of `paths`."""
    done = subprocess.run([sys.executable, "-I", str(Path(low.__file__)), PYTHON, "-I", "-c", _READ_AT_LOW,
                           *map(str, paths)], check=False, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=120)
    return done.stdout.split()


def _label(path: Path) -> str:
    out = subprocess.run(["icacls", str(path)], check=False, capture_output=True, text=True).stdout
    return next((line.split("Mandatory Label\\", 1)[1].strip() for line in out.splitlines() if "Mandatory Label" in line), "")


@pytest.mark.skipif(not WINDOWS, reason="it fails off Windows on purpose, so the Low tests count only as run where they can run: on Windows")
def test_the_low_tests_run_on_this_computer():
    """The Low tests count only as run on Windows: on any other computer this fails rather than skipping."""
    assert WINDOWS, "the Vault's Low tests must run on Windows"


@vault_windows_only
def test_a_program_at_low_cannot_list_the_vault_or_open_its_files_but_opens_a_file_beside_it(vault, data):
    control = data / "control.txt"
    control.write_text("a file with no label\n", encoding="utf-8")
    vault.add("Delivery service key", "key", PLANTED)
    (entry,) = list(vault.folder.iterdir())

    assert _at_low(control, vault.folder, entry) == ["opened", "refused", "refused"]
    assert vault.for_secret_source("Delivery service key") == PLANTED  # the app's own level still reads it


@vault_windows_only
def test_a_changed_value_is_still_refused_to_low_and_its_label_is_the_folders(vault, data):
    vault.add("Delivery service key", "key", PLANTED)
    vault.change("Delivery service key", SECOND)
    (entry,) = list(vault.folder.iterdir())

    assert "(NW,NR)" in _label(vault.folder) and "(OI)(CI)" in _label(vault.folder)
    assert _label(entry).startswith("Medium Mandatory Level:(I)")  # inherited, never a label of its own
    assert "NR" in _label(entry)
    assert _at_low(data / MARK, vault.folder, entry) == ["opened", "refused", "refused"]


@low_windows_only
def test_a_vault_folder_made_open_to_low_is_shut_before_the_first_value_is_written(vault, data):
    vault.folder.mkdir(parents=True)
    assert _at_low(vault.folder) == ["opened"]
    vault.add("Delivery service key", "key", PLANTED)
    assert _at_low(vault.folder, *vault.folder.iterdir()) == ["refused", "refused"]


@vault_windows_only
def test_a_folder_that_cannot_be_shut_keeps_nothing(vault, monkeypatch):
    monkeypatch.setattr(low, "reads_shut", lambda folder: False)
    monkeypatch.setattr(low, "shut_reads", lambda folder: False)
    with pytest.raises(vault_part.NotSafe):
        vault.add("Delivery service key", "key", PLANTED)
    assert vault.entries() == []
    assert list(vault.folder.iterdir()) == []


@vault_windows_only
def test_a_write_low_could_read_afterwards_is_undone_and_refused(vault, monkeypatch):
    vault.add("Delivery service key", "key", PLANTED)
    answers = iter([True, False])  # shut before the write, open after it
    monkeypatch.setattr(low, "reads_shut", lambda folder: next(answers))
    with pytest.raises(vault_part.NotSafe):
        vault.add("Shop key", "key", SECOND)
    assert [entry.name for entry in vault.entries()] == ["Delivery service key"]
    assert len(list(vault.folder.iterdir())) == 1


def test_asking_windows_whether_low_is_refused_and_failing_counts_as_open(vault, monkeypatch):
    def broken(folder):
        raise OSError("could not ask")

    monkeypatch.setattr(low, "reads_shut", broken)
    monkeypatch.setattr(low, "shut_reads", lambda folder: True)
    with pytest.raises(vault_part.NotSafe):
        vault.add("Delivery service key", "key", PLANTED)
    assert vault.entries() == []


@vault_windows_only
def test_a_vault_file_never_leaves_its_folder(vault, data):
    """No copy, temporary file or backup of a Vault file is made outside the Vault's folder."""
    before = {path for path in data.rglob("*") if path.is_file()}
    vault.add("Delivery service key", "key", PLANTED)
    vault.change("Delivery service key", SECOND)
    vault.add("Shop key", "key", PLANTED)
    vault.remove("Shop key")
    made = {path for path in data.rglob("*") if path.is_file()} - before
    outside = [path for path in made if vault.folder not in path.parents and path.parent != data / "joybot"]
    assert outside == []
    assert sorted(path.suffix for path in vault.folder.iterdir()) == [".vault"]  # no temporary file left


# ── a made-up value is found nowhere but through the three calls ─────────────────────────


def _every_byte_under(folder: Path) -> bytes:
    return b"".join(path.read_bytes() for path in folder.rglob("*") if path.is_file())


def _forms(value: str) -> list[bytes]:
    return [value.encode("utf-8"), value.encode("utf-16-le")]


@vault_windows_only
def test_a_planted_value_is_in_no_file_of_the_data_folder_no_log_and_no_error(vault, store, data, caplog):
    import logging

    caplog.set_level(logging.DEBUG)
    menya = workspace(store)
    vault.add("Delivery service key", "key", PLANTED, host="api.delivery.example")
    vault.add("Shop admin password", "login", SECOND, host="shop.example", username="teta")
    vault.choose(menya, ["Delivery service key"])
    errors = []
    for attempt in (lambda: vault.add("Delivery service key", "key", PLANTED),
                    lambda: vault.for_command("Shop admin password", menya),
                    lambda: vault.for_page_field("Shop admin password", menya, "https://evil.example/"),
                    lambda: vault.change("Delivery service key", PLANTED, host="127.0.0.1"),
                    lambda: vault.add("Bad", "key", PLANTED + "\x00")):
        with pytest.raises((ValueError, LookupError)) as refused:
            attempt()
        errors.append(repr(refused.value) + str(refused.value) + repr(refused.value.__cause__)
                      + repr(refused.value.__context__))
    vault.change("Delivery service key", PLANTED, host="api.delivery.example")
    store.close()  # the write-ahead log is folded into the store's file

    everything = _every_byte_under(data)
    for value in (PLANTED, SECOND):
        for form in _forms(value):
            assert form not in everything  # the store, its log, the problem log, the Vault's own files
        assert value not in caplog.text
        assert all(value not in error for error in errors)


# ── send back 1 of brief 153 (review 156) ───────────────────────────────────────────────


@pytest.mark.parametrize("page", [
    "http://shop.example/sign-in",          # in clear: anyone on the network can serve it
    "https://shop.example:8443/sign-in",    # another service of the same host
    "https://shop.example:80/sign-in",
    "https://shop.example:99999/",          # no port at all
    "ftp://shop.example/",
    "ws://shop.example/",
    "https://shop.example./sign-in",        # the trailing dot is another origin to a browser
])
@vault_windows_only
def test_a_saved_login_is_typed_only_on_https_on_its_standard_port(vault, store, page):
    shop = workspace(store, "Shop")
    vault.add("Shop admin password", "login", PLANTED, host="shop.example", username="teta")
    vault.choose(shop, ["Shop admin password"])
    with pytest.raises(vault_part.VaultRefused) as refused:
        vault.for_page_field("Shop admin password", shop, page)
    assert PLANTED not in str(refused.value)


@vault_windows_only
def test_a_saved_login_is_typed_on_https_with_port_443_named(vault, store):
    shop = workspace(store, "Shop")
    vault.add("Shop admin password", "login", PLANTED, host="shop.example", username="teta")
    vault.choose(shop, ["Shop admin password"])
    assert vault.for_page_field("Shop admin password", shop, "https://shop.example:443/sign-in").password == PLANTED


@pytest.mark.parametrize("host", ["127.1", "0x7f.0.0.1", "0177.0.0.1", "10.1", "a.b.0x1f", "shop.123",
                                  "xn--shp-ted.example.", "shop.example.", "shоp.example", "bücher.example",
                                  "shop_admin.example"])
def test_a_host_written_as_numbers_or_not_in_plain_letters_is_refused(vault, host):
    with pytest.raises(vault_part.VaultRefused):
        vault.add("A key", "key", PLANTED, host=host)
    with pytest.raises(vault_part.VaultRefused):
        vault.add("A login", "login", PLANTED, host=host, username="teta")
    assert vault.entries() == []


@pytest.mark.parametrize("host", ["shop.example", "api.delivery-service.example", "x1.cafe", "be.be"])
@vault_windows_only
def test_a_plain_internet_name_is_kept(vault, host):
    assert vault.add("A key", "key", PLANTED, host=host).host == host


def _outlets(vault, menya):
    return [lambda: vault.for_secret_source("Delivery service key"),
            lambda: vault.for_command("Delivery service key", menya),
            lambda: vault.for_page_field("Shop admin password", menya, "https://shop.example/")]


@vault_windows_only
def test_no_value_leaves_while_low_could_read_the_folder(vault, store, monkeypatch):
    menya = workspace(store)
    vault.add("Delivery service key", "key", PLANTED)
    vault.add("Shop admin password", "login", PLANTED, host="shop.example", username="teta")
    vault.choose(menya, ["Delivery service key", "Shop admin password"])
    asked = []
    monkeypatch.setattr(low, "reads_shut", lambda folder: asked.append(Path(folder)) or False)
    for outlet in _outlets(vault, menya):
        with pytest.raises(vault_part.NotSafe) as refused:
            outlet()
        assert PLANTED not in str(refused.value)
    assert asked == [vault.folder] * 3  # asked once per call, nothing kept between calls


@vault_windows_only
def test_a_vault_whose_label_was_stripped_hands_out_nothing(vault, store):
    """As a restore, a sync or `icacls /reset` would leave it: a real Low child reads the files again."""
    menya = workspace(store)
    vault.add("Delivery service key", "key", PLANTED)
    vault.add("Shop admin password", "login", PLANTED, host="shop.example", username="teta")
    vault.choose(menya, ["Delivery service key", "Shop admin password"])
    # The label only, put back to Windows' ordinary one (no read up gone); `icacls /reset` keeps a label.
    subprocess.run(["icacls", str(vault.folder), "/setintegritylevel", "(OI)(CI)medium"], check=True, capture_output=True)
    assert _at_low(vault.folder, *vault.folder.iterdir()) == ["opened", "opened", "opened"]
    for outlet in _outlets(vault, menya):
        with pytest.raises(vault_part.NotSafe):
            outlet()


def test_a_name_given_back_in_words_is_short_and_plain(vault, store):
    menya = workspace(store)
    long_name = "x" * 5000 + "\n\x1b[31mred"
    for attempt in (lambda: vault.remove(long_name), lambda: vault.for_command(long_name, menya)):
        with pytest.raises((LookupError, ValueError)) as refused:
            attempt()
        words = str(refused.value)
        assert len(words) < 200 and "\n" not in words and "\x1b" not in words


@vault_windows_only
def test_a_name_that_is_another_entrys_command_name_is_refused(vault):
    vault.add("foo", "key", PLANTED)
    with pytest.raises(vault_part.VaultRefused):
        vault.add("VAULT_FOO", "key", SECOND)
    vault.add("VAULT_BAR", "key", SECOND)  # alone it is a name like any other ...
    with pytest.raises(vault_part.VaultRefused):
        vault.add("bar", "key", PLANTED)  # ... and one whose command name it is (VAULT_BAR) is refused
    assert vault.for_secret_source("VAULT_FOO") == PLANTED
    assert vault.for_secret_source("vault_bar") == SECOND


@vault_windows_only
def test_a_login_with_another_sign_in_name_asks_again(vault):
    vault.add("Shop admin password", "login", PLANTED, host="shop.example", username="teta")
    vault.keep_yes("Shop admin password", "teta")
    vault.change("Shop admin password", PLANTED, host="shop.example", username="frank")
    assert vault.has_yes("Shop admin password", "teta") is False


def test_only_vault_py_names_keep_yes(source):
    """No door and no tool of an Agent keeps a first-use yes: only the Owner's answer on the card may (phase 13
    adds that one caller, behind the card, and this list with it)."""
    callers = sorted(str(path.relative_to(source)) for path in source.rglob("*.py")
                     if path.name != "vault.py" and "keep_yes" in path.read_text(encoding="utf-8"))
    assert callers == []


# ── the engine's own tools never open, change, list or search the Vault's files (review 156, finding 4) ──
#
# Proved first on a gateway of the worker's own, on a throwaway data folder with a made-up value (24 November
# 2026): the engine's `read_file` opened a Vault file and answered `is_binary: true`, its size and no content.
# It hands no byte of it to the model; its write, patch and search tools, and a command at the normal level when
# the Low launcher is off, are not held by that. So the guard refuses every tool any path into the Vault.

guard = part("guard")


def _short_name(path: Path) -> str:
    import ctypes

    buffer = ctypes.create_unicode_buffer(32768)
    got = ctypes.windll.kernel32.GetShortPathNameW(str(path), buffer, 32768)
    return buffer.value if got else str(path)


@pytest.fixture
def entry(vault) -> Path:
    vault.add("Delivery service key", "key", PLANTED)
    (found,) = list(vault.folder.iterdir())
    return found


def _spellings(entry: Path, data: Path) -> list[str]:
    vault_folder = entry.parent
    return [
        str(entry), str(vault_folder), str(vault_folder) + "\\",
        str(entry).upper(), str(entry).replace("\\", "/"),
        str(data / "joybot" / "x" / ".." / "vault" / entry.name),
        LONG + str(entry), "//?/" + str(entry).replace("\\", "/"),
        str(vault_folder / "*.vault"), str(vault_folder / "new.txt"),
        _short_name(entry),
    ]


LONG = "\\\\?\\"  # the long-path prefix, \\?\


@vault_windows_only
def test_the_vault_holds_every_spelling_of_its_files(vault, entry, data):
    for spelling in _spellings(entry, data):
        assert vault_part.holds(spelling, data_folder=data), spelling


@vault_windows_only
def test_a_short_name_into_the_vault_is_held(vault, entry, data):
    short = _short_name(entry)
    assert "~" in short, "this volume gives no 8.3 names: the short spelling is not tested here"
    assert vault_part.holds(short, data_folder=data)


@vault_windows_only
def test_a_junction_into_the_vault_is_held(vault, entry, data):
    junction = data.parent / "elsewhere"
    made = subprocess.run(["cmd", "/c", "mklink", "/J", str(junction), str(entry.parent)], check=False,
                          capture_output=True, text=True)
    assert made.returncode == 0, made.stderr
    try:
        assert vault_part.holds(str(junction / entry.name), data_folder=data)
        assert vault_part.holds(str(junction), data_folder=data)
    finally:
        os.rmdir(junction)


@pytest.mark.parametrize("beside", ["joybot/vaulty/x.txt", "joybot/brain.db", "profiles/frank/notes.txt", "vault.txt"])
@vault_windows_only
def test_what_is_beside_the_vault_is_not_held(vault, entry, data, beside):
    assert not vault_part.holds(str(data / beside), data_folder=data)


@vault_windows_only
def test_a_folder_above_the_vault_is_held_only_for_a_tool_that_walks(vault, entry, data):
    assert not vault_part.holds(str(data), data_folder=data)
    assert vault_part.holds(str(data), data_folder=data, walks=True)
    assert vault_part.holds(str(data / "joybot"), data_folder=data, walks=True)
    assert not vault_part.holds(str(data / "profiles"), data_folder=data, walks=True)


@pytest.fixture
def as_owner_agent(data, monkeypatch):
    monkeypatch.setattr(guard, "_home", lambda: data)
    return data


def _ask(tool: str, args: dict):
    return guard.before_tool(tool_name=tool, args=args, tool_call_id="t1", session_id="s1")


@pytest.mark.parametrize(("tool", "args"), [
    ("read_file", {"path": "{entry}"}),
    ("read_file", {"path": "{upper}"}),
    ("read_file", {"path": "{long}"}),
    ("read_file", {"path": "{short}"}),
    ("write_file", {"path": "{folder}/new.txt", "content": "x"}),
    ("patch", {"path": "{entry}", "old_string": "a", "new_string": "b"}),
    ("patch", {"patch": "*** Begin Patch\n*** Delete File: {entry}\n*** End Patch"}),
    ("search_files", {"pattern": "x", "path": "{data}"}),          # it walks into the Vault from above
    ("search_files", {"pattern": "x", "path": "{folder}"}),
    ("terminal", {"command": "type \"{entry}\""}),
    ("terminal", {"command": "copy {entry} C:\\Users\\Public\\x"}),
    ("terminal", {"command": "Get-Content ..\\joybot\\vault\\*"}),
    ("vision_analyze", {"image_url": "{entry}"}),                     # any tool, any field
    ("some_new_tool", {"nested": [{"where": "{entry}"}]}),
])
@vault_windows_only
def test_every_tool_is_refused_any_path_into_the_vault(vault, entry, data, as_owner_agent, tool, args):
    names = {"entry": str(entry), "upper": str(entry).upper(), "long": LONG + str(entry),
             "short": _short_name(entry), "folder": str(entry.parent), "data": str(data)}

    def filled(value):
        if isinstance(value, str):
            return value.format(**names)
        if isinstance(value, list):
            return [filled(one) for one in value]
        return {key: filled(one) for key, one in value.items()}

    answer = _ask(tool, filled(args))
    assert answer == {"action": "block", "message": vault_part.KEPT_OUT}


@vault_windows_only
def test_a_tool_beside_the_vault_is_left_to_the_other_rules(vault, entry, data, as_owner_agent):
    (data / "notes.txt").write_text("x", encoding="utf-8")
    assert _ask("read_file", {"path": str(data / "notes.txt")}) is None
    assert _ask("terminal", {"command": "ls -la"}) is None


@vault_windows_only
def test_the_engines_read_file_gives_no_byte_of_a_vault_file(vault, entry, data, monkeypatch):
    """The engine's own tool, as the gateway runs it (above Low), on a Vault file, without the guard in front."""
    import json as json_module

    from tools.file_tools import read_file_tool

    answer = json_module.loads(read_file_tool(str(entry), task_id="jf-vault-test"))
    blob = entry.read_bytes()
    assert answer.get("is_binary") is True
    assert answer.get("content", "") == ""
    assert blob.decode("latin-1") not in json_module.dumps(answer) and PLANTED not in json_module.dumps(answer)


# ── send back 2 (review 156, re-check): the rule never passes a call it could not read whole ──────────


def _blocked(answer) -> bool:
    return isinstance(answer, dict) and answer.get("action") == "block"


@pytest.mark.parametrize("pads", [199, 200, 1000, 5000])
@vault_windows_only
def test_a_path_after_many_other_strings_is_still_refused(vault, entry, data, as_owner_agent, pads):
    hidden = str(data / "joybot" / "x" / ".." / "vault" / entry.name)
    assert _blocked(_ask("read_file", {"pad": ["x"] * pads, "path": hidden}))


@pytest.fixture
def alias(entry, data) -> str:
    """The entry through a junction to the add-on's folder: the folder's name and the Vault's are not side by side
    in its text, so only reading it as a path finds it."""
    junction = data.parent / "jx"
    made = subprocess.run(["cmd", "/c", "mklink", "/J", str(junction), str(data / "joybot")], check=False,
                          capture_output=True, text=True)
    assert made.returncode == 0, made.stderr
    spelled = str(junction / "vault" / entry.name)
    assert not vault_part._NAMED.search(spelled)
    yield spelled
    os.rmdir(junction)


@vault_windows_only
def test_a_path_after_400_words_of_a_command_is_still_refused(vault, entry, data, as_owner_agent, alias):
    words = " ".join(f"C:/work/{number}.txt" for number in range(500))
    assert _blocked(_ask("terminal", {"command": f"type {words} {alias}"}))


@vault_windows_only
def test_a_path_after_200000_signs_of_a_command_is_still_refused(vault, entry, data, as_owner_agent, alias):
    assert _blocked(_ask("terminal", {"command": "echo " + "a" * 200_000 + " " + alias}))


def _nested(depth: int, inner: object) -> object:
    for _ in range(depth):
        inner = {"more": inner}
    return inner


@pytest.mark.parametrize("depth", [19, 21, 2000])
@vault_windows_only
def test_a_path_nested_deep_is_refused_and_nothing_raises(vault, entry, data, as_owner_agent, alias, depth):
    args = {"path": "notes.txt", "deep": _nested(depth, {"where": alias})}
    assert vault_part.tool_refusal("read_file", args, data_folder=data) is not None
    assert _blocked(_ask("read_file", args))


def test_arguments_too_deep_to_read_are_refused_with_a_sentence(vault, data):
    refused = vault_part.tool_refusal("read_file", {"deep": _nested(25, "nothing here")}, data_folder=data)
    assert refused == vault_part.NOT_CHECKED


def test_any_failure_of_the_vault_rule_refuses_the_call(vault, data, as_owner_agent, monkeypatch):
    def broken(*_args, **_kwargs):
        raise RecursionError("too deep")

    monkeypatch.setattr(vault_part, "tool_refusal", broken)
    assert _ask("read_file", {"path": "notes.txt"}) == {"action": "block", "message": vault_part.NOT_CHECKED}


@vault_windows_only
def test_a_long_file_content_alone_is_not_refused(vault, entry, data):
    """The limits are on what is read for paths: a file's content is not split into words. 2 MB of text full of
    slashes and drive letters is written as it is."""
    import time

    content = "see C:/work/a.txt and ../b/c.md\n" * 64_000
    start = time.perf_counter()
    assert vault_part.tool_refusal("write_file", {"path": "C:/work/big.md", "content": content}, data_folder=data) is None
    assert time.perf_counter() - start < 2


@pytest.mark.parametrize("spelling", ["{folder}::$INDEX_ALLOCATION\\{name}", "{folder}.\\{name}",
                                      "{folder}:$I30:$INDEX_ALLOCATION\\{name}", "{data}\\joybot.\\vault\\{name}"])
@vault_windows_only
def test_windows_own_spellings_of_the_folder_are_held(vault, entry, data, as_owner_agent, spelling):
    path = spelling.format(folder=entry.parent, name=entry.name, data=data)
    with open(path, "rb") as opened:  # Windows itself reads it as the Vault's file
        assert opened.read() == entry.read_bytes()
    assert vault_part.holds(path, data_folder=data)
    assert _ask("read_file", {"path": path}) == {"action": "block", "message": vault_part.KEPT_OUT}


@vault_windows_only
def test_read_and_write_through_a_workspace_junction_into_the_vault_are_refused(vault, entry, data, as_owner_agent):
    workspace_folder = data.parent / "shop"
    workspace_folder.mkdir()
    made = subprocess.run(["cmd", "/c", "mklink", "/J", str(workspace_folder / "keys"), str(entry.parent)],
                          check=False, capture_output=True, text=True)
    assert made.returncode == 0, made.stderr
    try:
        assert _ask("read_file", {"path": str(workspace_folder / "keys" / entry.name)}) == {
            "action": "block", "message": vault_part.KEPT_OUT}
        assert _ask("write_file", {"path": str(workspace_folder / "keys" / "new.txt"), "content": "x"}) == {
            "action": "block", "message": vault_part.KEPT_OUT}
    finally:
        os.rmdir(workspace_folder / "keys")
