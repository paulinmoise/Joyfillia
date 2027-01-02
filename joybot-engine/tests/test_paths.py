"""The path module (brief 237a, plan: brief 237, part 3): `paths.where`, the one answer to "is this path inside that
folder". Nothing calls it yet; these tests say what it answers.

On any system: where a path leads on this computer's own disk, and Windows's rules for the letters (the seam made to
say "Windows": every such path is missing on this disk, so only the letters are judged). On Windows only: what Windows
itself does with the spellings the plan could only read about (its "read, not run" questions D5 to D12 and D14, steps
5, 6 and 10). Those print what Windows did and assert only the plan's hard rules: the orchestrator runs them there and
sends the output back."""

from __future__ import annotations

import os
import socket
import string
import subprocess
import sys
import time
from pathlib import Path

import pytest
from conftest import part

paths = part("paths")
system = part("system")
folder_rules = part("folder")

ON_WINDOWS = os.name == "nt"
windows_only = pytest.mark.skipif(not ON_WINDOWS, reason="only Windows can show this: its own reading of a path")
posix_only = pytest.mark.skipif(ON_WINDOWS, reason="links as a POSIX system makes them, by any user")

INSIDE, OUTSIDE, UNKNOWN = paths.Verdict.INSIDE, paths.Verdict.OUTSIDE, paths.Verdict.UNKNOWN


def say(capsys, *lines: str) -> None:
    """Shown in the run's output even with `-q`: what Windows did, for the orchestrator to send back."""
    with capsys.disabled():
        for line in lines:
            print(line)


@pytest.fixture
def tree(tmp_path):
    """A Workspace's folder W with a file and a folder in it; a sibling W2, a prefix sibling Wx, and a place outside."""
    root = Path(os.path.realpath(tmp_path))
    work = root / "Kigali Cakes"
    (work / "sub").mkdir(parents=True)
    (work / "file.txt").write_text("x", encoding="utf-8")
    (work / "sub" / "inner.txt").write_text("x", encoding="utf-8")
    for name in ("Bakery", "Kigali Cakesx", "elsewhere"):
        (root / name).mkdir()
        (root / name / "e.txt").write_text("x", encoding="utf-8")
    return root, work


def link(at: Path, to: Path) -> None:
    """A link to a folder: a junction on Windows (any user may make one), a symbolic link elsewhere."""
    if ON_WINDOWS:
        made = subprocess.run(["cmd", "/c", "mklink", "/J", str(at), str(to)], capture_output=True, check=False)
        if made.returncode != 0:
            pytest.skip("a junction could not be made here")
    else:
        os.symlink(to, at, target_is_directory=True)


def as_windows(monkeypatch) -> None:
    monkeypatch.setattr(system, "is_windows", lambda: True)
    monkeypatch.setattr(system, "current", lambda: "windows")


# ── the answer and its two questions ─────────────────────────────────────────


def test_inside_allows_and_reaches_outside_does_neither_and_unknown_refuses_both_ways():
    assert paths.Where(INSIDE).allows() and paths.Where(INSIDE).reaches()
    assert not paths.Where(OUTSIDE).allows() and not paths.Where(OUTSIDE).reaches()
    assert not paths.Where(UNKNOWN).allows() and paths.Where(UNKNOWN).reaches()


def test_a_file_a_folder_the_folder_itself_and_a_new_file_are_inside(tree):
    _, work = tree
    for path in (work / "file.txt", work / "sub", work, work / "new.txt", work / "sub" / "new" / "deeper.txt"):
        assert paths.where(str(path), str(work)).verdict is INSIDE, path


def test_a_sibling_a_prefix_sibling_and_a_place_above_are_outside(tree):
    root, work = tree
    for path in (root / "Bakery" / "e.txt", root / "Kigali Cakesx" / "e.txt", root, root / "elsewhere"):
        assert paths.where(str(path), str(work)).verdict is OUTSIDE, path


def test_a_climb_out_is_outside_and_a_climb_back_in_is_inside(tree):
    _, work = tree
    out = os.path.join(str(work), "..", "elsewhere", "e.txt")
    back = os.path.join(str(work), "sub", "..", "file.txt")

    assert paths.where(out, str(work)).verdict is OUTSIDE
    assert paths.where(back, str(work)).verdict is INSIDE


def test_each_reading_keeps_its_plain_parts_below_the_folder(tree):
    _, work = tree
    found = paths.where(os.path.join(str(work), "sub", "inner.txt"), str(work))

    assert found.readings and all(reading.below == ("sub", "inner.txt") for reading in found.readings)
    assert all(reading.below == () for reading in paths.where(str(work), str(work)).readings)


def test_a_relative_path_is_read_from_the_base_and_with_no_base_it_cannot_be_told(tree):
    _, work = tree

    assert paths.where(os.path.join("sub", "inner.txt"), str(work), base=str(work)).verdict is INSIDE
    assert paths.where(os.path.join("..", "Bakery"), str(work), base=str(work)).verdict is OUTSIDE
    alone = paths.where(os.path.join("sub", "inner.txt"), str(work))
    assert alone.verdict is UNKNOWN and alone.why == paths.NO_FOLDER


# Short ids: pytest puts the test's id in an environment variable, which Windows caps at 32,767 signs.
@pytest.mark.parametrize("given", ["", "a\x00b", "x" * 32_768, None, 7, b"bytes"],
                         ids=["empty", "a NUL", "too long", "None", "a number", "bytes"])
def test_what_cannot_be_read_is_unknown(tree, given):
    _, work = tree

    for path, place in ((given, str(work)), (str(work), given)):
        found = paths.where(path, place)
        assert found.verdict is UNKNOWN and found.why == paths.CANNOT_READ


def test_it_never_raises_an_error_inside_is_unknown(tree, monkeypatch):
    _, work = tree

    def broken(*args, **kwargs):
        raise RuntimeError("the disk said something no one expected")

    monkeypatch.setattr(os, "lstat", broken)
    found = paths.where(str(work / "file.txt"), str(work))

    assert found.verdict is UNKNOWN and found.reaches() and not found.allows()


# ── links ────────────────────────────────────────────────────────────────────


def test_a_link_in_the_folder_that_leads_out_is_never_allowed_and_always_reaches(tree):
    root, work = tree
    link(work / "out", root / "elsewhere")
    found = paths.where(str(work / "out" / "e.txt"), str(work))

    assert found.verdict is UNKNOWN and found.why == paths.DISAGREE
    assert paths.where(str(work / "out" / "e.txt"), str(root / "elsewhere")).reaches()


def test_a_link_in_the_folder_that_leads_back_into_it_is_inside(tree):
    _, work = tree
    link(work / "back", work / "sub")

    assert paths.where(str(work / "back" / "inner.txt"), str(work)).verdict is INSIDE


def test_a_climb_through_a_link_is_taken_from_where_the_link_leads(tree):
    root, work = tree
    link(work / "out", root / "elsewhere")
    climbed = os.path.join(str(work), "out", "..", "file.txt")  # the letters: W/file.txt; the disk: <root>/file.txt

    found = paths.where(climbed, str(work))

    assert not found.allows() and found.reaches()


def test_a_link_from_outside_into_the_folder_reaches_it(tree):
    root, work = tree
    link(root / "elsewhere" / "in", work)

    assert paths.where(str(root / "elsewhere" / "in" / "file.txt"), str(work)).reaches()


@posix_only
def test_a_dangling_link_is_followed_to_where_it_would_lead(tree):
    root, work = tree
    os.symlink(root / "not yet", work / "dangling")

    found = paths.where(str(work / "dangling" / "x.txt"), str(work))

    assert not found.allows() and found.reaches()
    assert paths.where(str(work / "dangling" / "x.txt"), str(root / "not yet")).reaches()


@posix_only
def test_a_loop_of_links_is_unknown(tree):
    _, work = tree
    os.symlink(work / "b", work / "a")
    os.symlink(work / "a", work / "b")

    found = paths.where(str(work / "a" / "x"), str(work))

    assert found.verdict is UNKNOWN and found.why == paths.TOO_MANY


@pytest.mark.parametrize("deepest", [2, 24])
def test_links_inside_links_are_answered_in_time_and_never_outside(tree, deepest):
    # Review 242, finding 2 (W2): `a0` leads to W, each `a<n>` to `a<n-1>/a<n-1>`; the work doubled at each level.
    _, work = tree
    link(work / "a0", work)
    for level in range(1, deepest + 1):
        link(work / f"a{level}", work / f"a{level - 1}" / f"a{level - 1}")

    started = time.perf_counter()
    found = paths.where(str(work / f"a{deepest}" / "x.txt"), str(work))
    took = time.perf_counter() - started

    assert took < 2.0 and found.verdict is not OUTSIDE
    assert found.verdict is (INSIDE if deepest == 2 else UNKNOWN)
    assert deepest == 2 or found.why == paths.TOO_MANY  # more than 40 links in one reading, as the kernel counts


def test_the_clock_is_read_while_links_are_followed_even_when_each_lookup_is_kept(tree):
    _, work = tree
    link(work / "into", work / "sub")
    spelled = str(work / "into" / "inner.txt")

    with paths.one_call():
        assert paths.where(spelled, str(work)).verdict is INSIDE  # every lookup now kept
        paths._UNTIL.get()[:] = [0.0]  # the clock has run out
        found = paths.where(spelled, str(work))

    assert found.verdict is UNKNOWN and found.why == paths.OUT_OF_TIME


def test_a_where_cannot_be_asked_as_true_or_false(tree):
    # Review 242, note: `if where(...)` would allow everything; ask `allows()` or `reaches()`.
    _, work = tree
    found = paths.where(str(work / "file.txt"), str(work))

    with pytest.raises(TypeError):
        bool(found)
    with pytest.raises(TypeError):
        assert found


def test_above_says_whether_a_path_is_a_folder_above_that_folder(tree):
    # Review 242, finding 4: `search_files` from a folder above the Vault reaches it (`vault._held` with `walks`).
    root, work = tree
    link(root / "to the root", root)

    assert paths.above(str(root), str(work)).verdict is INSIDE
    assert paths.above(str(work), str(work)).verdict is INSIDE
    assert paths.above(str(root / "to the root"), str(work)).reaches()
    assert paths.above("..", str(work / "sub"), base=str(work / "sub")).verdict is INSIDE
    assert paths.above(str(work / "sub"), str(work)).verdict is OUTSIDE
    assert paths.above(str(root / "Bakery"), str(work)).verdict is OUTSIDE
    assert paths.above(str(root / "Kigali Cakesx"), str(work)).verdict is OUTSIDE
    assert paths.above("sub", str(work)).verdict is UNKNOWN  # no base
    assert paths.above(root.as_uri(), str(work), address="always").verdict is INSIDE
    assert paths.above(root.as_uri(), str(work)).verdict is UNKNOWN  # never decoded
    assert paths.above(None, str(work)).verdict is UNKNOWN


# ── `file:` addresses and prefixes ───────────────────────────────────────────


def _addresses(root, work):
    inside_it = "file://" + (work / "file.txt").as_posix()
    encoded = "file://" + (work / "file.txt").as_posix().replace(" ", "%20")  # as written, another name
    out_of_it = "file://" + (root / "elsewhere" / "e.txt").as_posix()
    return inside_it, encoded, out_of_it


def test_a_file_address_is_judged_as_the_path_it_names_and_as_a_name(tree):
    # address="always" (the ruling of 27 November 2026): the value goes to a tool that decodes every address, so only
    # the path the address names is judged; it needs no base, and `%20` is the space it stands for.
    root, work = tree
    inside_it, encoded, out_of_it = _addresses(root, work)

    assert paths.where(inside_it, str(work), address="always").verdict is INSIDE
    assert paths.where(inside_it, str(work), base=str(work), address="always").verdict is INSIDE
    assert paths.where(encoded, str(work), base=str(work), address="always").verdict is INSIDE
    assert paths.where((work / "new.txt").as_uri(), str(work), address="always").verdict is INSIDE
    assert paths.where(out_of_it, str(work), base=str(work), address="always").verdict is OUTSIDE


@pytest.mark.parametrize("base", [None, "the folder"])
def test_a_file_address_is_never_inside_when_it_is_never_decoded(tree, base):
    # address="never", the default: a plain name. A text that starts with `file:` is no name a caller of plain names
    # is handed for a file of the folder: it is never INSIDE, on any system.
    root, work = tree
    base = str(work) if base else None
    for address in (*_addresses(root, work), (work / "file.txt").as_uri()):
        found = paths.where(address, str(work), base=base)
        assert found.verdict in (UNKNOWN, OUTSIDE), address
        assert found.reaches() or found.verdict is OUTSIDE
        assert paths.where(address, str(work), base=base, address="never") == found


def test_a_file_address_read_either_way_is_judged_both_ways(tree):
    # address="either": the caller cannot tell whether its tool decodes the address. As the path it names and as what
    # follows `file:`; as a name too only with a `..` part (review 242, finding 3, ruled: the file tools join it as a
    # name and the climb takes the `file:` part away, `own_places._unfiled_forms`). INSIDE only when all are inside.
    root, work = tree
    inside_it, encoded, out_of_it = _addresses(root, work)
    climbing = "file://" + (work / "sub").as_posix() + "/../file.txt"

    assert paths.where(inside_it, str(work), address="either").verdict is INSIDE
    assert paths.where(inside_it, str(work), base=str(work), address="either").verdict is INSIDE
    assert paths.where((work / "file.txt").as_uri(), str(work), base=str(work), address="either").verdict is (
        UNKNOWN)  # what follows `file:` keeps `%20` on every system: another name (run on Windows, fifth run)
    assert not paths.where(encoded, str(work), base=str(work), address="either").allows()
    assert paths.where(out_of_it, str(work), base=str(work), address="either").verdict is OUTSIDE
    as_a_name = paths.where(climbing, str(work), base=str(work), address="either")
    assert any(reading.how.startswith("as given") for reading in as_a_name.readings) or as_a_name.verdict is UNKNOWN
    assert not as_a_name.allows() and as_a_name.reaches()
    assert paths.where(climbing, str(work), address="either").why == paths.NO_FOLDER  # as a name, it needs a base


def test_a_file_address_of_a_file_in_the_workspace_is_not_the_vaults_when_read_either_way(tree):
    # Review 242, finding 3 (W5): a deny-list marked "either" must not keep out every picture named by address.
    root, work = tree
    vault = root / "Joyfillia data" / "joybot" / "vault"
    vault.mkdir(parents=True)
    for address in ((work / "file.txt").as_uri(), "file://" + (work / "file.txt").as_posix()):
        assert not paths.where(address, str(vault), base=str(work), address="either").reaches(), address
    assert paths.where((vault / "k").as_uri(), str(vault), base=str(work), address="either").reaches()


@pytest.mark.parametrize("address", ["sometimes", None, True, ""])
def test_a_reading_of_addresses_it_does_not_know_is_unknown(tree, address):
    _, work = tree

    found = paths.where(str(work / "file.txt"), str(work), address=address)

    assert found.verdict is UNKNOWN and found.why == paths.CANNOT_READ


def test_a_long_path_prefix_is_read_with_it_and_without_it(tree):
    _, work = tree
    prefixed = "\\\\?\\" + str(work / "file.txt")

    found = paths.where(prefixed, str(work))

    assert not found.allows() and found.reaches()


# ── one call ─────────────────────────────────────────────────────────────────


def test_while_one_call_is_judged_each_place_is_looked_at_once(tree, monkeypatch):
    _, work = tree
    asked: list[str] = []
    real_lstat = os.lstat
    monkeypatch.setattr(os, "lstat", lambda path, *a, **k: asked.append(str(path)) or real_lstat(path, *a, **k))
    path = str(work / "sub" / "inner.txt")

    with paths.one_call():
        paths.where(path, str(work))
        first = len(asked)
        paths.where(path, str(work))

    assert first > 0 and len(asked) == first


def test_a_link_made_between_two_calls_is_seen(tree):
    root, work = tree
    path = str(work / "later" / "e.txt")
    with paths.one_call():
        assert paths.where(path, str(work)).verdict is INSIDE

    link(work / "later", root / "elsewhere")

    assert not paths.where(path, str(work)).allows()


def test_past_the_guards_clock_it_is_unknown(tree, monkeypatch):
    _, work = tree
    monkeypatch.setattr(folder_rules, "READING_LIMIT", 0.0)

    found = paths.where(str(work / "file.txt"), str(work))

    assert found.verdict is UNKNOWN and found.why == paths.OUT_OF_TIME


# ── Windows's reading of the letters, on any system ──────────────────────────
# The seam says "Windows"; no such path is on this disk, so each answer here is the letters' alone.

W = "C:\\Users\\Alice Smith\\Kigali Cakes"


@pytest.fixture
def windows(monkeypatch):
    """Windows's rules, and a record of every place the disk is asked about."""
    as_windows(monkeypatch)
    asked: list[str] = []
    for name in ("lstat", "stat", "readlink", "scandir"):
        real = getattr(os, name)
        monkeypatch.setattr(os, name, lambda path, *a, _real=real, **k: asked.append(str(path)) or _real(path, *a, **k))
    return asked


def test_on_windows_any_case_either_slash_and_a_prefix_free_path_are_inside(windows):
    for path in (W + "\\file.txt", W.upper() + "\\FILE.TXT", W.lower() + "/file.txt", W.replace("\\", "/") + "//x"):
        assert paths.where(path, W).verdict is INSIDE, path


def test_on_windows_a_letter_that_folds_one_way_only_is_unknown(windows):
    # `ſ` (long s) folds to `s` by casefold, not by lower: the two foldings disagree, so it cannot be told (D10).
    found = paths.where(W.replace("Cakes", "Cakeſ") + "\\file.txt", W)

    assert found.verdict is UNKNOWN


@pytest.mark.parametrize("spelled", [
    W + ".\\file.txt", W + " \\file.txt", W + "::$INDEX_ALLOCATION\\file.txt", W + "\\..\\Kigali Cakes.\\x",
])
def test_on_windows_trailing_dots_spaces_and_streams_are_read_both_ways(windows, spelled):
    found = paths.where(spelled, W)

    assert not found.allows() and found.reaches()


@pytest.mark.parametrize("spelled", [
    W + "\\file.txt::$DATA", W + "\\file.txt:notes", W + "\\file.txt::$INDEX_ALLOCATION", W + "\\sub\\x.txt.",
    W + "\\Stra\u00dfe \\x.txt ", W + "\\sub/..\\file.txt:s",
])
def test_on_windows_a_stream_or_a_part_ending_in_a_dot_or_a_space_cannot_be_told(windows, spelled):
    # Run on Windows (send-back 1): the old helpers refuse `file.txt::$INDEX_ALLOCATION`; `vault.\\k` is the Vault
    # and `vault \\k` is not. One rule for every part: it cannot be told.
    found = paths.where(spelled, W)

    assert found.verdict is UNKNOWN and found.why == paths.CANNOT_READ


def test_on_windows_a_file_address_of_a_file_in_the_folder_is_inside(windows):
    # Send-back 2, caught on Linux: `file://C:/…` of a file in the folder, with a made-up drive too, by letters only.
    # Decoded (`always`) it is INSIDE, in both forms `Path.as_uri()` and people write; as a name it is not.
    for drive in ("C:", "Q:"):
        folder = drive + W[2:]
        for address in ("file://" + folder.replace("\\", "/") + "/file.txt",
                        "file:///" + folder.replace("\\", "/").replace(" ", "%20") + "/file.txt"):
            assert paths.where(address, folder, address="always").verdict is INSIDE, address
            assert paths.where(address, folder, base=folder, address="always").verdict is INSIDE, address
            found = paths.where(address, folder, base=folder, address="never")
            assert found.verdict is UNKNOWN and found.why == paths.CANNOT_READ, address
            either = paths.where(address, folder, base=folder, address="either").verdict
            assert either is (UNKNOWN if "%20" in address else INSIDE), address  # what follows `file:` keeps `%20`
        elsewhere = paths.where("file://" + drive + "/elsewhere/e.txt", folder, base=folder, address="always")
        assert elsewhere.verdict is OUTSIDE
    stream = paths.where("file://C:/" + W[3:].replace("\\", "/") + "/file.txt::$INDEX_ALLOCATION", W,
                         address="always")
    assert stream.verdict is UNKNOWN and stream.why == paths.CANNOT_READ


@pytest.mark.parametrize("spelled", ["file:///C|/{}/file.txt", "file://C|/{}/file.txt", "file:C|/{}/file.txt",
                                     "file:///c|/{}/file.txt"])
def test_on_windows_a_drive_written_with_a_bar_in_a_file_address_is_the_drive(windows, spelled):
    # Review 242, finding 1 (W1): Python's decoder for Windows reads `C|` as `C:`, and so does the app.
    address = spelled.format(W[3:].replace("\\", "/"))
    vault = "C:\\Users\\Alice Smith\\Joyfillia data\\joybot\\vault"

    assert paths.where(address, W, address="always").verdict is INSIDE
    assert paths.where(address.replace("Kigali Cakes/file.txt", "Joyfillia data/joybot/vault/k"), vault,
                       base=W, address="always").reaches()


@pytest.mark.skipif(ON_WINDOWS, reason="elsewhere than Windows")
def test_elsewhere_a_drive_in_a_file_address_is_a_name_of_the_root(tree):
    # Found with finding 1: elsewhere the decoder (`unquote`) keeps `/C:/x` from the root; it is never `C:/x` read
    # from the base.
    _, work = tree

    found = paths.where("file:///C:/x/file.txt", str(work), base=str(work), address="always")

    assert found.verdict is OUTSIDE and found.readings[0].path == "/C:/x/file.txt"


def test_on_windows_a_part_below_a_drives_root_is_joined_with_one_separator(windows, monkeypatch):
    # Review 242, finding 5 (W3): a drive laid on the Vault (`subst S: V`); `S:\\zz-new.txt` was read `…\\vaultzz-new.txt`.
    vault = "C:\\Users\\Alice Smith\\Joyfillia data\\joybot\\vault"
    monkeypatch.setattr(system, "final_path_by_name", lambda place: vault if place == "S:\\" else None)

    assert paths._final("S:\\zz-new.txt", "S:\\") == (vault + "\\zz-new.txt", vault)
    assert paths._final("S:\\", "S:\\") == (vault, vault)
    assert paths.where("X:\\zz.txt", "X:\\").verdict is INSIDE


def test_on_windows_a_blank_first_part_from_a_base_cannot_be_told(windows):
    # Run on Windows (send-back 1): `vault.holds` took ` \\joybot\\vault` from the data folder as the Vault.
    data = "C:\\Users\\Alice Smith\\Joyfillia data"
    found = paths.where(" \\joybot\\vault\\k.txt", data + "\\joybot\\vault", base=data)

    assert found.verdict is UNKNOWN and found.why == paths.CANNOT_READ


@pytest.mark.parametrize("part_", ["...", ".. ", ". "])
def test_on_windows_a_part_of_only_dots_and_blanks_is_unknown(windows, part_):
    assert paths.where(W + "\\" + part_ + "\\file.txt", W).verdict is UNKNOWN


@pytest.mark.parametrize("device", ["CON", "nul.txt", "COM1", "lpt\u00b9", "CONIN$", "aux .c"])
def test_on_windows_a_device_name_anywhere_is_unknown(windows, device):
    for spelled in (W + "\\" + device, W + "\\" + device + "\\x.txt"):
        found = paths.where(spelled, W)
        assert found.verdict is UNKNOWN and found.why == paths.DEVICE, spelled


@pytest.mark.parametrize("spelled", [
    "\\\\?\\GLOBALROOT\\Device\\HarddiskVolume1\\x", "\\\\.\\pipe\\x", "\\\\.\\PhysicalDrive0",
    "\\\\?\\Volume{01234567-89ab-cdef-0123-456789abcdef}\\x", "\\Device\\HarddiskVolume1\\x",
])
def test_on_windows_another_namespace_of_the_system_is_a_device(windows, spelled):
    found = paths.where(spelled, W)

    assert found.verdict is UNKNOWN and found.why == paths.DEVICE


def test_on_windows_a_prefixed_path_is_read_with_and_without_its_prefix(windows):
    for spelled in ("\\\\?\\" + W + "\\x", "\\??\\" + W + "\\x", "//?/" + W + "/x", "\\\\.\\" + W + "\\x"):
        found = paths.where(spelled, W)
        assert not found.allows() and found.reaches(), spelled
    assert paths.where("\\\\?\\C:\\elsewhere\\x", W).verdict is OUTSIDE


@pytest.mark.parametrize("share", [
    "\\\\localhost\\C$\\Users\\Alice Smith\\Kigali Cakes\\x", "\\\\127.0.0.1\\C$\\Users\\Alice Smith\\x",
    "//localhost/C$/Users/Alice Smith/Kigali Cakes/x", "\\\\?\\UNC\\localhost\\C$\\Users\\x",
    "\\\\far-host\\share\\x", "\\\\localhost\\Users\\Alice Smith\\Kigali Cakes\\x",
])
def test_on_windows_a_share_is_another_computer_and_is_never_looked_up(windows, share):
    found = paths.where(share, W)

    assert found.verdict is UNKNOWN and found.why == paths.ANOTHER_COMPUTER
    assert not [asked for asked in windows if asked[:2] in ("\\\\", "//")]


def test_on_windows_a_folder_on_a_share_holds_what_is_on_that_share_by_its_letters_only(windows):
    share = "\\\\far-host\\share\\work"

    assert paths.where(share + "\\x.txt", share).verdict is INSIDE
    assert paths.where("\\\\far-host\\other\\x.txt", share).verdict is UNKNOWN
    assert paths.where("C:\\work\\x.txt", share).verdict is UNKNOWN
    assert not [asked for asked in windows if asked[:2] in ("\\\\", "//")]


def test_on_windows_a_drive_relative_name_is_never_told(windows):
    # Run on Windows (D14): `C:file.txt` was read from the folder the process keeps for drive C, not from the base.
    for base in (W, "D:\\elsewhere", None):
        found = paths.where("C:file.txt", W, base=base)
        assert found.verdict is UNKNOWN and found.why == paths.DRIVE_RELATIVE
    assert paths.where("\\Users\\Alice Smith\\Kigali Cakes\\x", W, base="C:\\Windows").verdict is INSIDE
    assert paths.where("\\Users\\Alice Smith\\Kigali Cakes\\x", W, base="D:\\x").verdict is OUTSIDE


def test_the_shells_drive_path_is_written_as_the_drive_on_windows_only(monkeypatch):
    as_windows(monkeypatch)
    for given, whole in (("/c/Users/x.md", "C:\\Users/x.md"), ("/C/x", "C:\\x"), ("/c", "C:\\"), ("/cakes/x", "/cakes/x"),
                         ("c/x", "c/x"), ("//c/x", "//c/x"), ("C:/x", "C:/x"), ("", "")):
        assert paths.shell_drive(given) == whole, given
    monkeypatch.setattr(system, "is_windows", lambda: False)
    assert paths.shell_drive("/c/x") == "/c/x"


def test_on_windows_the_shells_drive_path_is_also_read_as_the_drive(windows):
    found = paths.where("/c/Users/Alice Smith/Kigali Cakes/x", W, base=W)

    assert not found.allows() and found.reaches()


# ── on Windows: what Windows itself does (read, not run, on Linux) ───────────
# Each test prints what Windows did. Only the plan's hard rules are asserted: an answer that cannot be told refuses
# in both directions, a share is never opened, and ordinary spellings stay inside.


def _verdicts(found_for: dict[str, paths.Where]) -> list[str]:
    return [f"    {spelled!r}: {found.verdict.value}{' (' + found.why + ')' if found.why else ''}"
            for spelled, found in found_for.items()]


@pytest.fixture
def on_disk(tmp_path):
    """A data folder with the Vault and a Workspace, on this computer's own disk, written long."""
    root = Path(os.path.realpath(tmp_path))
    data = root / "Joyfillia data"
    vault = data / "joybot" / "vault"
    vault.mkdir(parents=True)
    (vault / "k").write_text("x", encoding="utf-8")
    work = root / "Kigali Cakes"
    (work / "sub").mkdir(parents=True)
    (work / "file.txt").write_text("x", encoding="utf-8")
    return root, data, vault, work


def _exists(path: str) -> str:
    try:
        return "there" if os.path.lexists(path) else "not there"
    except (OSError, ValueError) as error:
        return f"cannot be asked: {type(error).__name__}"


@windows_only
def test_windows_tells_the_facts_of_this_computer(capsys, on_disk):
    """Brief 237's slice table, 237a: asked once and written into the report."""
    root, _data, _vault, work = on_disk
    eight = subprocess.run(["fsutil", "8dot3name", "query", root.drive], capture_output=True, text=True, check=False)
    probe = root / "symbolic"
    try:
        os.symlink(work, probe, target_is_directory=True)
        symbolic = "yes"
    except OSError as error:
        symbolic = f"no: {error}"
    free = [letter for letter in string.ascii_uppercase[3:] if not os.path.exists(f"{letter}:\\")]
    share = f"\\\\localhost\\{root.drive[0]}$\\"
    say(capsys,
        "237a facts of this computer:",
        f"  8.3 names: {(eight.stdout or eight.stderr).strip()!r}",
        f"  a symbolic link to a folder by this user: {symbolic}",
        f"  {share} opened by the tests' Python: {_exists(share)}",
        f"  free drive letters for subst: {''.join(free) or 'none'}",
        f"  this Python: {sys.executable} {sys.version.split()[0]}",
        f"  this computer's name: {socket.gethostname()}")


@windows_only
def test_windows_tells_d5_and_step_6_trailing_dots_spaces_and_streams(capsys, on_disk):
    _root, _data, vault, work = on_disk
    spellings = [str(vault) + ".\\k", str(vault) + " \\k", str(vault / "k") + ".", str(vault / "k") + "::$DATA",
                 str(vault) + "::$INDEX_ALLOCATION\\k", str(work) + "\\sub.\\", str(work / "file.txt") + ":s"]
    found = {spelled: paths.where(spelled, str(vault)) for spelled in spellings}
    say(capsys, "D5, step 6: a trailing dot, a trailing space, a stream, as Windows takes them:",
        *[f"    {spelled!r}: Windows says {_exists(spelled)}; full path {os.path.abspath(spelled)!r}"
          for spelled in spellings], *_verdicts(found))
    assert all(one.reaches() for spelled, one in found.items() if spelled.startswith(str(vault)))


@windows_only
def test_windows_tells_d6_d7_d8_and_step_5_shares_of_this_computer(capsys, on_disk, monkeypatch):
    _root, _data, vault, _work = on_disk
    drive, rest = os.path.splitdrive(str(vault / "k"))
    hosts = ["localhost", "127.0.0.1", "127.0.0.2", "[::1]", socket.gethostname(), "."]
    spellings = [f"\\\\{host}\\{drive[0]}$" + rest for host in hosts]
    spellings += ["\\\\?\\UNC\\localhost\\" + drive[0] + "$" + rest, "\\\\localhost\\Users\\x"]
    asked: list[str] = []
    for name in ("lstat", "stat", "readlink", "scandir"):
        real = getattr(os, name)
        monkeypatch.setattr(os, name, lambda path, *a, _real=real, **k: asked.append(str(path)) or _real(path, *a, **k))
    found = {spelled: paths.where(spelled, str(vault)) for spelled in spellings}
    monkeypatch.undo()
    say(capsys, "D6, D7, D8, step 5: a share of this computer (the module never opens one; the test asks Windows):",
        *[f"    {spelled!r}: Windows says {_exists(spelled)}" for spelled in spellings], *_verdicts(found))
    assert all(one.verdict is UNKNOWN and one.why in (paths.ANOTHER_COMPUTER, paths.DEVICE) for one in found.values())
    assert not [place for place in asked if place[:2] in ("\\\\", "//")]


@windows_only
def test_windows_tells_d9_a_part_of_dots_and_blanks(capsys, on_disk):
    _root, _data, _vault, work = on_disk
    spellings = [str(work / "sub") + "\\.. \\file.txt", str(work / "sub") + "\\...\\file.txt",
                 str(work / "sub") + "\\. \\x", str(work) + "\\..\\" + work.name + "\\file.txt"]
    found = {spelled: paths.where(spelled, str(work)) for spelled in spellings}
    say(capsys, "D9: a part `.. `, `...`, `. ` (which reading of the add-on and the app is Windows's):",
        *[f"    {spelled!r}: Windows says {_exists(spelled)}; full path {os.path.abspath(spelled)!r}"
          for spelled in spellings], *_verdicts(found))
    assert found[spellings[3]].verdict is INSIDE


@windows_only
def test_windows_tells_d10_and_step_10_its_case_table(capsys, on_disk):
    _root, _data, _vault, work = on_disk
    pairs = [("config.yaml", "conf\u0131g.yaml"), ("sauce.txt", "\u017fauce.txt"), ("kept.txt", "\u212aept.txt"),
             ("stra\u00dfe.txt", "STRA\u1e9eE.txt"), ("Item.txt", "item.txt")]
    lines = []
    for plain, other in pairs:
        (work / plain).write_text("x", encoding="utf-8")
        try:
            (work / other).write_text("y", encoding="utf-8")
            listed = sorted(name for name in os.listdir(work) if name in (plain, other))
            lines.append(f"    {plain!r} and {other!r}: {'two files' if len(listed) == 2 else 'one file'} "
                         f"({listed}); where({other!r}) = {paths.where(str(work / other), str(work / plain)).verdict.value}")
        except OSError as error:
            lines.append(f"    {other!r} beside {plain!r}: {error}")
    say(capsys, "D10, step 10: which letters the disk takes as the same:", *lines)


@windows_only
def test_windows_tells_d11_short_names(capsys, on_disk):
    _root, _data, vault, work = on_disk
    short = system.short_path(str(work))
    found = {} if short is None else {short + "\\file.txt": paths.where(short + "\\file.txt", str(work)),
                                       short + "\\new.txt": paths.where(short + "\\new.txt", str(work))}
    vault_short = system.short_path(str(vault))
    if vault_short:
        found[vault_short + "\\k"] = paths.where(vault_short + "\\k", str(vault))
    say(capsys, f"D11: short names: the Workspace's is {short!r}, the Vault's {vault_short!r}",
        *[f"    {spelled!r}: folder.inside says {folder_rules.inside(spelled, str(work))}" for spelled in found],
        *_verdicts(found))
    assert all(one.reaches() for one in found.values())


@windows_only
def test_windows_tells_d12_what_realpath_does_with_a_prefix(capsys, on_disk):
    _root, data, _vault, work = on_disk
    spellings = ["\\\\?\\" + str(work / "file.txt"), "\\\\?\\" + str(data / "x"), "\\??\\" + str(work / "file.txt")]
    say(capsys, "D12: a long-path prefix, as `os.path.realpath` (the old helpers' reading) gives it back:",
        *[f"    {spelled!r}: realpath {os.path.realpath(spelled)!r}" for spelled in spellings],
        *_verdicts({spelled: paths.where(spelled, str(work)) for spelled in spellings}))


@windows_only
def test_windows_tells_how_it_opens_the_raw_readings_of_a_file_address(capsys, on_disk):
    # What Windows does with the raw readings of an address (`W\\file:\\C:\\x`, `C:\\C:\\x`, `/C:/x`), and the answer
    # for each way of reading addresses. Nothing is asserted about Windows.
    _root, _data, _vault, work = on_disk
    named = work / "file.txt"
    raw = [str(work) + "\\file:\\" + named.as_posix().replace("/", "\\"), named.drive + "\\" + named.as_posix()[:2]
           + "\\" + str(named)[3:], "/" + named.as_posix()]
    lines = []
    for spelled in raw:
        try:
            with open(spelled, "rb"):
                told = "opened"
        except OSError as error:
            told = f"{type(error).__name__} {getattr(error, 'winerror', None) or error.errno}"
        lines.append(f"    {spelled!r}: open says {told}; full path {os.path.abspath(spelled)!r}")
    addresses = [named.as_uri(), "file://" + named.as_posix()]
    say(capsys, "a file address's raw readings, as Windows opens them:", *lines,
        *_verdicts({f"{address} ({kind})": paths.where(address, str(work), base=str(work), address=kind)
                    for address in addresses for kind in ("never", "always", "either")}))


@windows_only
def test_windows_tells_d14_a_drive_relative_name(capsys, on_disk):
    _root, _data, _vault, work = on_disk
    drive = work.drive
    other = next((f"{letter}:" for letter in "DEFGHIJ" if letter + ":" != drive.upper() and os.path.exists(
        f"{letter}:\\")), None)
    spellings = [f"{drive}file.txt", f"{drive}{work.name}\\file.txt"] + ([f"{other}x"] if other else [])
    say(capsys, f"D14: a drive-relative name; this process stands in {os.getcwd()!r}:",
        *[f"    {spelled!r}: Windows reads {os.path.abspath(spelled)!r}" for spelled in spellings],
        *_verdicts({spelled: paths.where(spelled, str(work), base=str(work)) for spelled in spellings}))


@windows_only
def test_on_windows_a_junction_out_of_the_folder_is_never_allowed(on_disk):
    _root, data, vault, work = on_disk
    link(work / "into the data", data)

    found = paths.where(str(work / "into the data" / "joybot" / "vault" / "k"), str(vault))

    assert found.reaches()
    assert not paths.where(str(work / "into the data" / "x"), str(work)).allows()


@windows_only
def test_on_windows_a_subst_drive_reaches_the_folder_it_stands_for(capsys, on_disk):
    root, _data, vault, _work = on_disk
    free = next((letter for letter in "PQRSTUVWXYZ" if not os.path.exists(f"{letter}:\\")), None)
    if free is None:
        pytest.skip("no free drive letter for subst")
    made = subprocess.run(["subst", f"{free}:", str(root)], capture_output=True, text=True, check=False)
    if made.returncode != 0:
        pytest.skip(f"subst could not be made: {made.stderr.strip()}")
    try:
        spelled = f"{free}:\\" + str(vault.relative_to(root)) + "\\k"
        found = paths.where(spelled, str(vault))
        say(capsys, f"subst: {spelled!r} for {str(vault / 'k')!r}: {found.verdict.value} {found.why}")
        assert found.reaches()
    finally:
        subprocess.run(["subst", f"{free}:", "/D"], capture_output=True, check=False)


@windows_only
def test_on_windows_a_file_address_with_a_bar_drive_names_the_file(capsys, on_disk):
    # Review 242, W1: the drive written `C|`, as Python's decoder for Windows reads it.
    from urllib.request import url2pathname

    _root, data, _vault, work = on_disk
    (data / "joybot" / "drafts" / "x").mkdir(parents=True)
    named = work / "file.txt"
    address = "file:///" + named.drive[0] + "|" + named.as_posix()[2:]
    draft = "file:///" + data.drive[0] + "|" + (data / "joybot" / "drafts" / "x" / "index.html").as_posix()[2:]
    found = paths.where(address, str(work), address="always")
    say(capsys, f"W1: {address!r}: url2pathname reads {url2pathname(address[7:])!r}; where says {found.verdict.value}")
    assert found.verdict is INSIDE
    assert paths.where(draft, str(data / "joybot"), base=str(work), address="always").reaches()


@windows_only
def test_on_windows_a_new_file_on_a_drive_laid_on_the_vault_reaches_it(capsys, on_disk):
    # Review 242, W3: `subst S: V`, then `S:\\zz-new.txt`; the followed reading had lost its separator.
    _root, _data, vault, _work = on_disk
    free = next((letter for letter in "SPQRTUVWXYZ" if not os.path.exists(f"{letter}:\\")), None)
    if free is None:
        pytest.skip("no free drive letter for subst")
    made = subprocess.run(["subst", f"{free}:", str(vault)], capture_output=True, text=True, check=False)
    if made.returncode != 0:
        pytest.skip(f"subst could not be made: {made.stderr.strip()}")
    try:
        found = paths.where(f"{free}:\\zz-new.txt", str(vault))
        root = paths.where(f"{free}:\\zz.txt", f"{free}:\\")
        say(capsys, f"W3: {free}:\\zz-new.txt of the Vault: {found.verdict.value} {found.why!r}; readings "
                    f"{[reading.path for reading in found.readings]}; {free}:\\zz.txt of {free}:\\: {root.verdict.value}")
        assert found.reaches() and not any(reading.path.endswith("vaultzz-new.txt") for reading in found.readings)
        assert root.verdict is INSIDE
    finally:
        subprocess.run(["subst", f"{free}:", "/D"], capture_output=True, check=False)


@windows_only
def test_on_windows_one_ordinary_path_takes_little_time(capsys, on_disk):
    _root, _data, _vault, work = on_disk
    started = time.perf_counter()
    for _ in range(100):
        paths.where(str(work / "sub" / "new.txt"), str(work))
    say(capsys, f"one where() on an ordinary path, on Windows: {(time.perf_counter() - started) * 10:.3f} ms")
