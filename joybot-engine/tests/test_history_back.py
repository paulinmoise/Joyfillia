"""What decides whether saved files may go back into a folder (`history_back.py`): the differences git prints, what
of an Undo all still differs, and every reason to refuse before a byte is written. No git is started here."""

from __future__ import annotations

import os

import pytest
from conftest import part

back = part("history_back")

A, B, C = "a" * 40, "b" * 40, "c" * 40
NONE = "0" * 40
FILE, LINK, OWN, GONE = "100644", "120000", "160000", "000000"


def change(path: str, held: str | None = A, to: str | None = B, *, mode: str = FILE, to_mode: str = FILE):
    return back.Change(path, mode if held else GONE, held or NONE, to_mode if to else GONE, to or NONE)


def write(folder, *names: str) -> None:
    for name in names:
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text("x", encoding="utf-8")


# ── what git prints ──────────────────────────────────────────────────────────


def test_each_difference_is_read_under_the_save_it_belongs_to():
    printed = (f"{C}\0:{FILE} {GONE} {A} {NONE} D\0old name.md\0:{GONE} {FILE} {NONE} {B} A\0new\nline.md\0"
               f"{B}\0:{FILE} {LINK} {A} {B} T\0x\0").encode()
    assert back.differences(printed) == {
        C: [change("old name.md", A, None), change("new\nline.md", None, B)],
        B: [change("x", to_mode=LINK)],
    }
    assert back.differences(b"") == {}


# ── what of an Undo all still differs from the folder ────────────────────────


def test_only_what_undo_all_took_away_is_changed_and_what_was_saved_since_is_counted():
    took = [change("a", A, B), change("b", A, B), change("c", None, B), change("same", A, B)]
    # From the last save to the save Undo all went back to: `b` was saved again, `same` as it was undone, `d` is new.
    since = [change("b", C, A), change("same", B, A), change("d", C, None)]
    changing, again = back.on_top(took, since)
    assert changing == [change("a", A, B), change("b", C, B), change("c", None, B)]
    assert again == 1


def test_a_folder_with_its_own_history_is_left_out_with_all_under_it():
    given = [change("a"), change("app", A, B, mode=OWN, to_mode=OWN), change("lib", A, None, mode=OWN),
             change("lib/x", None, B), change("library", None, B)]
    assert back.without_own(given) == ([change("a"), change("library", None, B)], ["app", "lib"])


# ── names ────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("name", ["../x", "a/../x", "/x", "a//b", "./a", "", ".git/config", "a/.GIT/hooks/x"])
def test_a_name_that_is_not_a_plain_one_in_the_folder_is_refused_everywhere(name):
    for windows in (False, True):
        with pytest.raises(ValueError, match="nothing was changed"):
            back.refuse_names([change(name)], windows=windows)


@pytest.mark.parametrize("name", ["aux.md", "a/NUL", "com1", "what?.md", "a:b", "C:x", "a\\b", "ends.", "ends ", "a /b", 'q"', "a\tb"])
def test_a_name_windows_cannot_write_is_refused_there_and_named(name):
    with pytest.raises(ValueError, match="Windows"):
        back.refuse_names([change(name)], windows=True)
    back.refuse_names([change(name)], windows=False)
    back.refuse_names([change(name, A, None)], windows=True)  # only taken away: nothing is written


def test_an_everyday_name_is_taken():
    back.refuse_names([change(name) for name in ("notes.md", "a b/Prix d'été.md", ".env", "console.log", "-rf", "*.md"[1:])],
                      windows=True)


# ── links ────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(("link", "leads"), [
    ("out", "/etc"), ("out", ".."), ("out", "../x"), ("a/out", "../../x"), ("out", "a/../../x"), ("a/b/out", "c/../x"),
    ("out", "C:\\x"), ("out", "C:x"), ("out", "\\\\server\\share"), ("out", "..\\x"), ("out", ""), ("out", "x\0y"),
    ("out", ".git/hooks"), ("a/out", "../.GIT"),
])
def test_a_link_that_leads_out_or_cannot_be_told_is_refused_and_named(link, leads):
    with pytest.raises(ValueError, match=link):
        back.refuse_links([change(link, None, B, to_mode=LINK)], {B: leads.encode()})


@pytest.mark.parametrize(("link", "leads"), [("in", "a/b.md"), ("a/in", "../b.md"), ("a/b/in", "../../c"), ("a/in", ".."), ("in", ".")])
def test_a_link_that_stays_inside_is_taken(link, leads):
    back.refuse_links([change(link, None, B, to_mode=LINK)], {B: leads.encode()})


# ── what stands in the way ───────────────────────────────────────────────────


def test_a_file_that_is_not_among_the_changes_is_in_the_way(tmp_path):
    write(tmp_path, "keys.txt")
    with pytest.raises(ValueError, match=r"in the way.*keys\.txt"):
        back.refuse_in_the_way(str(tmp_path), [change("keys.txt", None, B)])


def test_a_file_where_a_folder_must_go_is_in_the_way_unless_it_is_taken_away(tmp_path):
    write(tmp_path, "a")
    with pytest.raises(ValueError, match="in the way.*: a"):
        back.refuse_in_the_way(str(tmp_path), [change("a/x", None, B)])
    back.refuse_in_the_way(str(tmp_path), [change("a", A, None), change("a/x", None, B)])


def test_a_folder_where_a_file_must_go_is_in_the_way_unless_all_in_it_is_taken_away(tmp_path):
    write(tmp_path, "a/x", "a/b/mine.env")
    going = [change("a/x", A, None), change("a", None, B)]
    with pytest.raises(ValueError, match="a/b/mine.env"):
        back.refuse_in_the_way(str(tmp_path), going)
    (tmp_path / "a" / "b" / "mine.env").unlink()
    back.refuse_in_the_way(str(tmp_path), going)


def test_a_link_in_a_folder_that_must_become_a_file_is_in_the_way(tmp_path):
    write(tmp_path, "a/x", "b/y")
    try:
        os.symlink(tmp_path / "b", tmp_path / "a" / "link", target_is_directory=True)
    except OSError:
        pytest.skip("this account may not make links")
    with pytest.raises(ValueError, match="a/link"):
        back.refuse_in_the_way(str(tmp_path), [change("a/x", A, None), change("a", None, B)])


# ── content and room ─────────────────────────────────────────────────────────


def test_a_file_whose_content_is_not_in_the_history_any_more_is_refused_and_named():
    with pytest.raises(ValueError, match="lost.md"):
        back.refuse_contents([change("a", None, A), change("lost.md", None, B)], {A: 5}, free=10**12)


def test_what_does_not_fit_on_the_disk_is_refused_before_a_file_is_written():
    given = [change("a", None, A), change("b", None, A)]
    with pytest.raises(ValueError, match="room"):
        back.refuse_contents(given, {A: 600 * 1024**2}, free=1000 * 1024**2)
    back.refuse_contents(given, {A: 600 * 1024**2}, free=2000 * 1024**2)


def test_sixteen_megabytes_stay_free_on_the_disk():
    needed = 3 * 1024**2 + 4096  # the file, and the block it takes at the least
    back.refuse_contents([change("a", None, A)], {A: 3 * 1024**2}, free=needed + 16 * 1024**2)
    with pytest.raises(ValueError, match="room"):
        back.refuse_contents([change("a", None, A)], {A: 3 * 1024**2}, free=needed + 16 * 1024**2 - 1)


# ── the hidden saves of Undo all ─────────────────────────────────────────────


def test_a_hidden_save_has_one_parent_and_keeps_every_name_it_is_listed_under():
    found = back.all_undone([(A, "u/3"), (B, "u/2"), (A, "u/1"), (C, "u/0")],
                            f"{A} 2027-01-01T10:00:00+09:00 {C}\n{B} 2027-01-01T09:00:00+09:00 {A} {C}\n{C} 2027-01-01T08:00:00+09:00 \n")
    assert found == {A: back.Undone(A, C, "2027-01-01T10:00:00+09:00", ("u/3", "u/1"))}


# ── after the write ──────────────────────────────────────────────────────────


def test_what_came_back_is_told_by_every_file(tmp_path):
    def same(path, mode, to):
        with open(path, encoding="utf-8") as opened:
            return opened.read() == to[0]

    given = [change("a", None, A), change("b", C, B), change("gone", A, None)]
    write(tmp_path, "gone")
    (tmp_path / "b").write_text("c", encoding="utf-8")
    assert back.came_back(str(tmp_path), given, same) == (False, False)
    (tmp_path / "a").write_text("a", encoding="utf-8")
    assert back.came_back(str(tmp_path), given, same) == (True, False)
    (tmp_path / "b").write_text("b", encoding="utf-8")
    assert back.came_back(str(tmp_path), given, same) == (True, False)
    (tmp_path / "gone").unlink()
    assert back.came_back(str(tmp_path), given, same) == (True, True)
