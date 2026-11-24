"""Earlier versions of a Workspace's files, and stars."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from conftest import part

versions = part("versions")
T0 = datetime(2026, 11, 20, 9, 0, tzinfo=UTC)


@pytest.fixture
def cakes(tmp_path):
    made = tmp_path / "Kigali Cakes"
    (made / "site").mkdir(parents=True)
    (made / "site" / "index.html").write_text("one", encoding="utf-8")
    return made


@pytest.fixture
def root(tmp_path):
    return tmp_path / "data" / "joybot"


def keep(root, cakes, minutes=0, name="site/index.html"):
    return versions.keep(root, 4, str(cakes), str(cakes / name), now=T0 + timedelta(minutes=minutes))


def test_what_a_file_held_is_kept_before_it_changes_and_listed_newest_first(root, cakes):
    assert keep(root, cakes) is True
    (cakes / "site" / "index.html").write_text("two", encoding="utf-8")
    assert keep(root, cakes, 5) is True

    listed = versions.listed(root, 4, "site/index.html")

    assert [found["at"] for found in listed] == ["2026-11-20T09:05:00Z", "2026-11-20T09:00:00Z"]
    assert versions.read(root, 4, "site/index.html", listed[1]["id"])["text"] == "one"
    assert versions.read(root, 4, "site/index.html", listed[0]["id"])["text"] == "two"


def test_the_same_content_is_not_kept_twice_and_versions_are_not_in_the_workspaces_folder(root, cakes):
    keep(root, cakes)

    assert keep(root, cakes, 1) is False
    assert len(versions.listed(root, 4, "site/index.html")) == 1
    assert sorted(path.name for path in cakes.rglob("*")) == ["index.html", "site"]


def test_only_the_last_few_versions_are_kept(root, cakes, monkeypatch):
    monkeypatch.setattr(versions, "MOST_VERSIONS", 3)
    for minute in range(5):
        (cakes / "site" / "index.html").write_text(f"v{minute}", encoding="utf-8")
        keep(root, cakes, minute)

    listed = versions.listed(root, 4, "site/index.html")

    assert len(listed) == 3
    assert versions.read(root, 4, "site/index.html", listed[-1]["id"])["text"] == "v2"


def test_nothing_is_kept_for_a_new_file_a_file_outside_a_large_one_or_one_that_is_not_text(root, cakes, tmp_path, monkeypatch):
    (tmp_path / "outside.txt").write_text("x", encoding="utf-8")
    (cakes / "logo.png").write_bytes(b"\xff\xfe\x00\x80")

    assert keep(root, cakes, name="site/new.html") is False
    assert versions.keep(root, 4, str(cakes), str(tmp_path / "outside.txt")) is False
    assert keep(root, cakes, name="logo.png") is False
    monkeypatch.setattr(versions, "MOST_BYTES", 2)
    assert keep(root, cakes) is False


def test_each_workspace_and_each_file_has_versions_of_its_own(root, cakes):
    (cakes / "notes.md").write_text("n", encoding="utf-8")
    keep(root, cakes)
    keep(root, cakes, name="notes.md")

    assert len(versions.listed(root, 4, "site/index.html")) == 1
    assert versions.listed(root, 5, "site/index.html") == []
    assert versions.listed(root, 4, "other.txt") == []


@pytest.mark.parametrize("version", ["../../brain", "20261120T090000000000Z/../x", "", None, 7])
def test_a_version_is_asked_for_by_its_own_id_and_nothing_else(root, cakes, version):
    keep(root, cakes)

    with pytest.raises(ValueError):
        versions.read(root, 4, "site/index.html", version)


def test_a_version_that_is_gone_says_so(root, cakes):
    with pytest.raises(LookupError):
        versions.read(root, 4, "site/index.html", "20261120T090000000000Z")


def test_stars_are_added_and_taken_away_and_read_back_from_what_the_store_keeps():
    now = versions.starred([], "notes/Price list.md", True)
    now = versions.starred(now, "site\\index.html", True)

    assert now == ["notes/Price list.md", "site/index.html"]
    assert versions.starred(now, "site/index.html", False) == ["notes/Price list.md"]
    assert versions.starred(now, "site/index.html", True) == now
    assert versions.stars('["a.txt", 7]') == ["a.txt"]
    assert versions.stars(None) == [] and versions.stars("not a list") == [] and versions.stars('{"a": 1}') == []


@pytest.mark.parametrize(("path", "on"), [("../x.txt", True), ("/etc/x", True), ("", True), (None, True), ("a.txt", "yes")])
def test_a_star_is_for_a_file_of_the_folder_and_is_on_or_off(path, on):
    with pytest.raises(ValueError):
        versions.starred([], path, on)


# ── the wall: every unsaved text file kept before a command (ledger, 23 November 2026, brief 085) ──


def git(folder, *args):
    import subprocess

    subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                   check=True, capture_output=True, stdin=subprocess.DEVNULL)


@pytest.fixture
def saved(cakes):
    """Kigali Cakes with a history whose last save holds `site/index.html`, plus files never saved."""
    (cakes / ".gitignore").write_text("*.log\nbuild/\n", encoding="utf-8")
    git(cakes, "init", "-q")
    git(cakes, "add", "-A")
    git(cakes, "commit", "-q", "-m", "first")
    (cakes / "draft.txt").write_text("never saved", encoding="utf-8")
    (cakes / "site" / "new.html").write_text("new page", encoding="utf-8")
    (cakes / "today.log").write_text("ignored, never saved", encoding="utf-8")
    (cakes / "build").mkdir()
    (cakes / "build" / "out.js").write_text("built", encoding="utf-8")
    (cakes / "photo.png").write_bytes(b"\x89PNG\r\n\x1a\n\xff\xfe")
    return cakes


def shelf(root, path):
    found = versions.listed(root, 4, path)
    return versions.read(root, 4, path, found[0]["id"])["text"] if found else None


def test_the_wall_keeps_every_text_file_not_in_the_last_save(root, saved):
    done = versions.keep_unsaved(root, 4, str(saved))

    assert shelf(root, "draft.txt") == "never saved"
    assert shelf(root, "site/new.html") == "new page"
    assert shelf(root, "today.log") == "ignored, never saved"
    assert done.ended_early is False


def test_the_wall_keeps_a_file_changed_since_the_last_save(root, saved):
    # Changed by the ruling of 24 November 2026: a folder whose history git keeps gets a hidden save
    # (`history.keep_unsaved`); this walk no longer asks git which files changed, so it keeps them all.
    (saved / "site" / "index.html").write_text("changed", encoding="utf-8")
    versions.keep_unsaved(root, 4, str(saved))

    assert shelf(root, "site/index.html") == "changed"


def test_the_wall_keeps_no_ignored_folder_no_file_that_is_not_text_and_nothing_of_the_history(root, saved):
    versions.keep_unsaved(root, 4, str(saved))

    assert shelf(root, "build/out.js") is None
    assert versions.listed(root, 4, "photo.png") == []
    assert not any("/.git/" in str(path).replace("\\", "/") for path in (root / "versions").rglob("*"))


def test_the_wall_keeps_nothing_twice_when_the_files_hold_what_their_newest_version_holds(root, saved):
    versions.keep_unsaved(root, 4, str(saved))
    again = versions.keep_unsaved(root, 4, str(saved))

    assert again.kept == 0
    assert len(versions.listed(root, 4, "draft.txt")) == 1


def test_without_a_history_the_wall_keeps_every_text_file(root, cakes):
    (cakes / "draft.txt").write_text("never saved", encoding="utf-8")

    versions.keep_unsaved(root, 4, str(cakes))

    assert shelf(root, "draft.txt") == "never saved"
    assert shelf(root, "site/index.html") == "one"


def test_the_wall_never_keeps_a_workers_copy(root, cakes):
    copy = cakes / ".worktrees" / "teta"
    copy.mkdir(parents=True)
    (copy / "work.txt").write_text("the worker's", encoding="utf-8")

    versions.keep_unsaved(root, 4, str(cakes))

    assert versions.listed(root, 4, ".worktrees/teta/work.txt") == []


def test_the_wall_stops_at_its_budget_of_files_and_says_so(root, cakes, monkeypatch):
    for n in range(10):
        (cakes / f"d{n}.txt").write_text(str(n), encoding="utf-8")
    monkeypatch.setattr(versions, "MOST_FILES_LOOKED", 3)

    done = versions.keep_unsaved(root, 4, str(cakes))

    assert done.ended_early is True and done.looked == 3


def test_the_wall_stops_at_its_budget_of_cpu_time_and_says_so(root, cakes, monkeypatch):
    for n in range(10):
        (cakes / f"d{n}.txt").write_text(str(n), encoding="utf-8")
    monkeypatch.setattr(versions, "MOST_CPU_SECONDS", 0.0)

    assert versions.keep_unsaved(root, 4, str(cakes)).ended_early is True


def test_129_a_budget_of_no_time_is_spent_at_once_however_coarse_the_clock(monkeypatch):
    """On Windows the clock moves in steps of about 16 ms: read twice within one step it has not moved. Review 144: the
    test above passes with `>` whenever ten files cost a step of the clock, so this one holds the clock still."""
    monkeypatch.setattr(versions.time, "process_time", lambda: 100.0)
    monkeypatch.setattr(versions, "MOST_CPU_SECONDS", 0.0)

    assert versions.Budget().spent()


def test_the_wall_looks_at_files_near_the_top_before_a_deep_tree_never_saved(root, saved, monkeypatch):
    deep = saved / "node_modules" / "a" / "b"
    deep.mkdir(parents=True)
    for n in range(5):
        (deep / f"p{n}.js").write_text(str(n), encoding="utf-8")
    (saved / "zeta.txt").write_text("the owner's", encoding="utf-8")
    monkeypatch.setattr(versions, "MOST_FILES_LOOKED", 3)

    versions.keep_unsaved(root, 4, str(saved))

    assert shelf(root, "zeta.txt") == "the owner's"


# ── the wall leaves out the files that hold secrets (brief 085, the orchestrator's answer 3) ──


_SECRETS = [".env", ".env.local", "server.pem", "server.key", "cert.pfx", "cert.p12", "id_rsa", "id_rsa.pub",
            "id_ed25519", "vault.kdbx"]


def test_the_wall_keeps_no_ignored_file_that_holds_secrets_and_counts_them(root, saved):
    (saved / ".gitignore").write_text("*.log\nbuild/\n" + "\n".join(_SECRETS) + "\n", encoding="utf-8")
    for name in _SECRETS:
        (saved / name).write_text("a secret", encoding="utf-8")

    done = versions.keep_unsaved(root, 4, str(saved))

    assert [name for name in _SECRETS if versions.listed(root, 4, name)] == []
    assert done.left_out == len(_SECRETS)
    assert shelf(root, "today.log") == "ignored, never saved"


def test_a_secrets_name_that_git_does_not_ignore_is_left_out_too(root, saved):
    # Changed by send back 1 of brief 085 (review 093, finding 1): a secrets name is left out whether or
    # not git ignores it. It said: kept like any text.
    (saved / "notes.key").write_text("a note the owner keeps", encoding="utf-8")

    done = versions.keep_unsaved(root, 4, str(saved))

    assert versions.listed(root, 4, "notes.key") == [] and done.left_out == 1


def test_without_a_history_a_secrets_name_is_left_out_too(root, cakes):
    (cakes / ".env").write_text("KEY=x", encoding="utf-8")

    done = versions.keep_unsaved(root, 4, str(cakes))

    assert versions.listed(root, 4, ".env") == [] and done.left_out == 1


def test_what_a_file_tool_keeps_of_one_file_is_unchanged(root, cakes):
    (cakes / ".env").write_text("KEY=x", encoding="utf-8")

    assert versions.keep(root, 4, str(cakes), str(cakes / ".env")) is True


# ── send back 1 (review 093): secrets anywhere, folders git prints as one line, the budget ──


def test_send_back_1_secrets_never_reach_the_shelf_at_any_depth_ignored_or_not(root, saved):
    names = [".env", "sub/.env.local", "creds.pem", "id_rsa", "id_ecdsa", "a/b/.npmrc", ".netrc", ".envrc",
             "putty.ppk", "credentials.json", "deep/er/server.key"]
    for name in names:
        (saved / name).parent.mkdir(parents=True, exist_ok=True)
        (saved / name).write_text("a secret", encoding="utf-8")

    done = versions.keep_unsaved(root, 4, str(saved))

    assert [name for name in names if versions.listed(root, 4, name)] == []
    assert done.left_out == len(names)
    assert shelf(root, "draft.txt") == "never saved"


def test_send_back_1_a_link_to_a_file_that_holds_secrets_is_left_out(root, saved):
    import os

    (saved / ".gitignore").write_text("*.log\nbuild/\n.env\n", encoding="utf-8")
    (saved / ".env").write_text("KEY=x", encoding="utf-8")
    os.symlink(".env", saved / "notes.txt")

    done = versions.keep_unsaved(root, 4, str(saved))

    assert versions.listed(root, 4, "notes.txt") == [] and done.left_out == 2


@pytest.mark.parametrize("rule", ["drafts/", "*/"], ids=["ignored-folder", "every-folder"])
def test_send_back_1_a_folder_git_prints_as_one_line_is_walked(root, saved, rule):
    (saved / ".gitignore").write_text(rule + "\n", encoding="utf-8")
    (saved / "drafts").mkdir()
    (saved / "drafts" / "a.txt").write_text("a draft", encoding="utf-8")

    versions.keep_unsaved(root, 4, str(saved))

    assert shelf(root, "drafts/a.txt") == "a draft"


def test_send_back_1_a_repository_inside_the_folder_is_walked_but_not_its_history(root, saved):
    (saved / "proj").mkdir()
    git(saved / "proj", "init", "-q")
    (saved / "proj" / "a.txt").write_text("in a nested history", encoding="utf-8")

    versions.keep_unsaved(root, 4, str(saved))

    assert shelf(root, "proj/a.txt") == "in a nested history"
    assert versions.listed(root, 4, "proj/.git/HEAD") == []


def test_send_back_1_dependency_folders_are_left_out_by_name_and_counted(root, saved):
    for name in versions.DEPENDENCIES:
        if name == ".git":
            continue
        (saved / "sub" / name).mkdir(parents=True, exist_ok=True)
        (saved / "sub" / name / "x.js").write_text("a package", encoding="utf-8")

    done = versions.keep_unsaved(root, 4, str(saved))

    assert [name for name in versions.DEPENDENCIES if versions.listed(root, 4, f"sub/{name}/x.js")] == []
    assert done.folders_left_out >= len(versions.DEPENDENCIES) - 1
    assert set(versions.DEPENDENCIES) >= {"node_modules", ".venv", "venv", "__pycache__", ".git", "dist", "build",
                                         "target", ".next", ".cache"}


def test_send_back_1_sixty_thousand_package_files_do_not_starve_the_owners_file(root, cakes, monkeypatch):
    """At a tenth of the size (brief 129, send back 2): 6 000 package files against a list and a count of files
    looked at cut to a tenth, so the packages are three times the list, as 60 000 are three times 20 000. The CPU
    budget is held wide: the outcome must not depend on how busy this computer is. What fails when the packages
    are read is the list cut short."""
    monkeypatch.setattr(versions, "MOST_LISTED", 2_000)
    monkeypatch.setattr(versions, "MOST_FILES_LOOKED", 200)
    monkeypatch.setattr(versions, "MOST_CPU_SECONDS", 600)
    git(cakes, "init", "-q")
    git(cakes, "add", "-A")
    git(cakes, "commit", "-q", "-m", "first")  # no .gitignore, as `history.ensure_history` leaves it
    packages = cakes / "node_modules"
    for n in range(60):
        folder = packages / f"p{n}"
        folder.mkdir(parents=True)
        for m in range(100):
            (folder / f"f{m}.js").write_bytes(b"x")
    (cakes / "src" / "a" / "b").mkdir(parents=True)
    (cakes / "src" / "a" / "b" / "mine.ts").write_text("the owner's", encoding="utf-8")

    done = versions.keep_unsaved(root, 4, str(cakes))

    assert shelf(root, "src/a/b/mine.ts") == "the owner's"
    assert not done.ended_early


def test_send_back_1_the_budget_goes_to_the_newest_change_and_reaches_every_file_in_turn(root, cakes, monkeypatch):
    import os

    for n in range(10):
        (cakes / f"d{n}.txt").write_text(str(n), encoding="utf-8")
        os.utime(cakes / f"d{n}.txt", (1_000_000 + n, 1_000_000 + n))
    os.utime(cakes / "site" / "index.html", (500_000, 500_000))
    monkeypatch.setattr(versions, "MOST_FILES_LOOKED", 3)

    versions.keep_unsaved(root, 4, str(cakes))
    assert [n for n in range(10) if versions.listed(root, 4, f"d{n}.txt")] == [7, 8, 9]

    for _ in range(4):
        versions.keep_unsaved(root, 4, str(cakes))

    assert [n for n in range(10) if not versions.listed(root, 4, f"d{n}.txt")] == []


def test_send_back_1_walls_in_one_step_share_one_budget(root, tmp_path, monkeypatch):
    first, second = tmp_path / "one", tmp_path / "two"
    for place in (first, second):
        place.mkdir()
        for n in range(3):
            (place / f"d{n}.txt").write_text(str(n), encoding="utf-8")
    monkeypatch.setattr(versions, "MOST_FILES_LOOKED", 4)
    budget = versions.Budget()

    one = versions.keep_unsaved(root, 1, str(first), budget=budget)
    two = versions.keep_unsaved(root, 2, str(second), budget=budget)

    assert one.looked + two.looked == 4 and two.ended_early


def test_send_back_2_the_one_list_of_secrets_leaves_out_creds_and_service_accounts(root, cakes):
    """Review 093, re-check, notes: `creds.json`, `service-account.json` and `.git-credentials` were copied."""
    names = ("creds.json", "creds-prod.json", "service-account.json", "service-account-shop.json", ".git-credentials")
    for name in names:
        (cakes / name).write_text("secret", encoding="utf-8")

    done = versions.keep_unsaved(root, 4, str(cakes))

    assert [name for name in names if versions.listed(root, 4, name)] == []
    assert done.left_out == len(names)
    assert versions.SECRETS is part("history").SECRETS


def test_108d_a_secret_known_by_its_folder_is_left_out_of_a_folder_with_no_history(root, cakes):
    """`.kube/config` and `.docker/config.json` are on the secrets list by their path, not their name alone."""
    for name in (".kube/config", ".docker/config.json"):
        (cakes / name).parent.mkdir(parents=True, exist_ok=True)
        (cakes / name).write_text("a secret", encoding="utf-8")

    done = versions.keep_unsaved(root, 4, str(cakes))

    assert done.left_out == 2
    assert versions.listed(root, 4, ".kube/config") == [] and versions.listed(root, 4, ".docker/config.json") == []
