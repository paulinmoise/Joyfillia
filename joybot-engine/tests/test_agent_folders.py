"""Brief 275, slice 3, step 3 (the orchestrator's go of 30 November 2026): an Agent's own chat works in a folder of its
own, `<home>/Joyfillia/Agents/<agent id>`, made by the add-on, labelled for Low as a Workspace's folder is, and listed
for main in `/summary`. The folder's name is the id, or `<id> (Agent)` when the id is a name Windows keeps; the same
rule on every system, so a data folder moved between computers finds its folders. Scratch folders only."""
import os
from pathlib import Path

import pytest
from conftest import part

folders = part("agent_folders")

# The names Windows keeps for its devices, as the orchestrator listed them, tested by name and case-blind.
KEPT = [
    "CON", "PRN", "AUX", "NUL", *(f"COM{n}" for n in range(10)), *(f"LPT{n}" for n in range(10)),
    "COM¹", "COM²", "COM³", "LPT¹", "LPT²", "LPT³", "CONIN$", "CONOUT$",
]


@pytest.fixture
def home(tmp_path, monkeypatch):
    place = tmp_path / "home"
    place.mkdir()
    monkeypatch.setattr(folders.low, "agents_place", lambda: place / "Joyfillia" / "Agents")
    return place


@pytest.fixture
def data(tmp_path):
    place = tmp_path / "data"
    place.mkdir()
    return place


def agents_of(home: Path) -> Path:
    return home / "Joyfillia" / "Agents"


def test_a_name_windows_keeps_gets_its_folder_named_after_it_with_agent_on_every_system():
    for name in KEPT:
        for spelled in (name, name.lower(), name.title()):
            assert folders.spelled(spelled) == f"{spelled} (Agent)", spelled

    assert folders.spelled("frank") == "frank"
    assert folders.spelled("console") == "console"
    assert folders.spelled("com10") == "com10"
    assert folders.spelled("nul-agent") == "nul-agent"


def test_a_name_that_ends_in_a_dot_or_a_space_gets_the_same(tmp_path):
    # No agent id can (`hermes_cli/profiles.py` `_PROFILE_ID_RE`), but a folder name could: Windows would drop the end.
    assert folders.spelled("frank.") == "frank. (Agent)"
    assert folders.spelled("frank ") == "frank  (Agent)"


def test_each_kept_name_s_folder_is_made_for_real(tmp_path):
    """The orchestrator runs this on Windows: every such folder can be made, and is the one named."""
    agents = tmp_path / "Agents"
    agents.mkdir()

    for name in KEPT:
        made = agents / folders.spelled(name)
        made.mkdir()
        assert made.is_dir(), name
        assert folders.spelled(name) in os.listdir(agents), name


def test_an_agent_id_is_the_engine_s_profile_name_and_nothing_else():
    assert folders.folder_name("frank") == "frank"
    assert folders.folder_name("chief-of-staff_2") == "chief-of-staff_2"
    assert folders.folder_name("default") == "default"
    assert folders.folder_name("con") == "con (Agent)"
    assert folders.folder_name("com1") == "com1 (Agent)"

    for hostile in ["", ".", "..", "../x", "a/b", "a\\b", "C:x", "\\\\server\\x", "x.", " x", "x ", "Frank", "frankÉ",
                    "a" * 65, "-x", "_x", "COM1", "con\x00", "x\ny", None, 7, ["frank"]]:
        assert folders.folder_name(hostile) is None, repr(hostile)


def labels(monkeypatch, answer=lambda folder: True) -> list[tuple[Path, tuple[int, int]]]:
    """The labels put, as on Windows: the folder and the identity it was put on; `answer` says whether each held."""
    put: list[tuple[Path, tuple[int, int]]] = []
    monkeypatch.setattr(folders, "_LABELS", True)
    monkeypatch.setattr(folders, "label_low_held",
                        lambda folder, *, data_folder, identity: put.append((Path(folder), identity)) or answer(Path(folder)))
    return put


def identity_of(folder: Path) -> tuple[int, int]:
    found = os.stat(folder)
    return (found.st_dev, found.st_ino)


def test_the_folder_is_made_in_agents_and_labelled_for_low_once_per_run(home, data, monkeypatch):
    put = labels(monkeypatch)

    made = folders.ensure("frank", data_folder=data)

    assert made == (agents_of(home) / "frank").resolve()
    assert made.is_dir()
    assert put == [(made, identity_of(made))], "on the very folder made, by its identity"
    assert folders.ensure("frank", data_folder=data) == made
    assert len(put) == 1, "a folder this run labelled is not labelled again"


def test_a_folder_already_there_is_labelled_once_per_run_too(home, data, monkeypatch):
    """Review 295, finding 3: a folder made by hand, restored from a backup, or left unlabelled by a run that could not
    label it, gets its label at the run's first listing."""
    (agents_of(home) / "frank").mkdir(parents=True)
    put = labels(monkeypatch)

    assert folders.ensure("frank", data_folder=data) == (agents_of(home) / "frank").resolve()
    assert len(put) == 1


def test_a_label_that_fails_leaves_the_folder_not_ready_until_that_agent_s_chat_asks(home, data, monkeypatch):
    """Review 295, finding 3: the label's answer counts. A folder there but not labelled is listed without a folder; the
    poll never labels again; the chat's own read (`again`) does."""
    held = {"on": False}
    put = labels(monkeypatch, lambda folder: held["on"])
    monkeypatch.setattr(folders, "_tried", set())
    folder = str((agents_of(home) / "default").resolve())

    assert folders.listed(data) == [{"id": "default", "folder": None}]
    assert (agents_of(home) / "default").is_dir(), "made, but not ready"
    held["on"] = True
    assert folders.listed(data) == [{"id": "default", "folder": None}], "the poll"
    assert len(put) == 1
    assert folders.listed(data, again="default") == [{"id": "default", "folder": folder}]
    assert len(put) == 2
    assert folders.listed(data) == [{"id": "default", "folder": folder}], "ready now, without another label"
    assert len(put) == 2


def test_a_folder_deleted_or_replaced_while_the_app_runs_is_made_and_labelled_again_only_on_that_agent_s_chat(home, data, tmp_path, monkeypatch):
    """The orchestrator's point 4, after review 295: like a folder that could not be made. Each folder is moved out of
    its place, not deleted: a disk may give a deleted folder's number to the next one made (Linux does at once)."""
    put = labels(monkeypatch)
    monkeypatch.setattr(folders, "_tried", set())
    folder = (agents_of(home) / "default")
    ready = [{"id": "default", "folder": str(folder.resolve())}]

    assert folders.listed(data) == ready
    folder.rename(tmp_path / "gone-1")
    assert folders.listed(data) == [{"id": "default", "folder": None}], "the poll never makes it again"
    assert not folder.exists()
    assert folders.listed(data, again="default") == ready
    assert len(put) == 2, "the new folder is labelled"

    # Another folder put in its place (a new identity) is not the folder labelled: not ready until the chat asks.
    folder.rename(tmp_path / "gone-2")
    folder.mkdir()
    assert folders.listed(data) == [{"id": "default", "folder": None}]
    assert folders.listed(data, again="default") == ready
    assert len(put) == 3


def test_the_place_of_each_agent_s_folder_is_told_also_while_the_folder_is_not_there(home, data, monkeypatch):
    """Brief 275, step 4, part A: main finds the Agent of a conversation whose folder was deleted by its place, so the
    add-on tells where each Agent's folder goes, by its real path, whether or not the folder is there or ready."""
    labels(monkeypatch)
    real_agents = Path(os.path.realpath(home)) / "Joyfillia" / "Agents"

    assert folders.place("frank") == real_agents / "frank"
    assert folders.place("con") == real_agents / "con (Agent)"
    assert not (real_agents / "frank").exists(), "telling the place makes nothing"
    for hostile in ("../frank", "", None, 7, "Frank", "a/b"):
        assert folders.place(hostile) is None, hostile
    assert folders.ensure("frank", data_folder=data) == folders.place("frank"), "the place is where it is made"


def test_the_place_is_told_by_its_real_path_when_the_home_folder_is_reached_through_a_link(tmp_path, monkeypatch):
    """Main compares the place with the real path it judged: a home folder reached through a link is told as it really is."""
    real_home = tmp_path / "real-home"
    real_home.mkdir()
    linked = tmp_path / "linked-home"
    linked.symlink_to(real_home, target_is_directory=True)
    monkeypatch.setattr(folders.low, "agents_place", lambda: linked / "Joyfillia" / "Agents")

    assert folders.place("frank") == Path(os.path.realpath(real_home)) / "Joyfillia" / "Agents" / "frank"


def test_two_makes_at_once_both_take_the_one_folder(home, data, monkeypatch):
    """Review 295, finding 1: the poll and the chat's own read make the same new folder at once. The one that finds it
    already made takes it, judged like any folder found; neither answers "no folder"."""
    import threading

    gate = threading.Barrier(2)
    real = folders._make

    def together(folder):
        gate.wait(timeout=10)  # both have seen "missing"
        return real(folder)

    monkeypatch.setattr(folders, "_make", together)
    answers: list[object] = []
    runs = [threading.Thread(target=lambda: answers.append(folders.ensure("frank", data_folder=data))) for _ in range(2)]
    for run in runs:
        run.start()
    for run in runs:
        run.join(timeout=20)

    assert answers == [(agents_of(home) / "frank").resolve()] * 2


def test_a_folder_that_is_no_longer_the_one_judged_when_labelled_is_not_ready(home, data, monkeypatch):
    """Review 295, finding 2: the label goes only on the very folder judged (`low.label_low_held` compares its identity
    on the open folder, Windows). When it says no, the folder is not listed."""
    labels(monkeypatch, lambda folder: False)

    assert folders.ensure("frank", data_folder=data) is None


def test_a_hostile_id_makes_nothing_and_nothing_outside_agents(home, data, tmp_path):
    for hostile in ["..", "../x", "a/b", "a\\b", "C:x", "\\\\server\\x", "x.", " x", "", "a" * 65, "Frank", "frankÉ"]:
        assert folders.ensure(hostile, data_folder=data) is None, repr(hostile)

    assert not agents_of(home).exists() or list(agents_of(home).iterdir()) == []
    assert sorted(path.name for path in tmp_path.iterdir()) == ["data", "home"]


def test_a_link_or_a_file_at_the_folder_s_place_is_refused_never_followed(home, data, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    agents = agents_of(home)
    agents.mkdir(parents=True)
    (agents / "frank").symlink_to(elsewhere, target_is_directory=True)
    (agents / "shema").write_text("a file")

    assert folders.ensure("frank", data_folder=data) is None
    assert folders.ensure("shema", data_folder=data) is None
    assert list(elsewhere.iterdir()) == []


def test_joyfillia_itself_led_elsewhere_by_a_link_is_refused(home, data, tmp_path):
    """Review 295, finding 5: nothing is made through a linked `Joyfillia`."""
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (home / "Joyfillia").symlink_to(elsewhere, target_is_directory=True)

    assert folders.ensure("frank", data_folder=data) is None
    assert list(elsewhere.iterdir()) == []


def test_agents_itself_led_elsewhere_by_a_link_is_refused(home, data, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (home / "Joyfillia").mkdir()
    agents_of(home).symlink_to(elsewhere, target_is_directory=True)

    assert folders.ensure("frank", data_folder=data) is None
    assert list(elsewhere.iterdir()) == []


def test_a_folder_inside_or_holding_joyfillia_s_own_files_is_refused(home, tmp_path):
    # A data folder set inside `Agents` (by hand, or by a test): an Agent's folder must never be it, nor hold it.
    data = agents_of(home) / "frank" / "data"
    data.mkdir(parents=True)

    assert folders.ensure("frank", data_folder=data) is None


def test_a_folder_inside_the_data_folder_is_refused_by_its_own_check_too(home, monkeypatch):
    # Two layers: the folder's own check, and own_places.holds_own. With the second off, the first still refuses.
    monkeypatch.setattr(folders.own_places, "holds_own", lambda folder, data_folder: False)

    assert folders.ensure("frank", data_folder=agents_of(home)) is None, "inside the data folder"
    assert folders.ensure("default", data_folder=agents_of(home) / "default") is None, "the data folder itself"


def test_a_folder_that_cannot_be_made_is_none_and_nothing_is_thrown(home, data, monkeypatch):
    def full(*args, **kwargs):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(Path, "mkdir", full)

    assert folders.ensure("frank", data_folder=data) is None


def test_listed_names_every_agent_the_engine_lists_with_its_folder_or_none(home, data, monkeypatch):
    profiles = data / "profiles"

    for name in ("frank", "con"):
        (profiles / name).mkdir(parents=True)
        (profiles / name / "config.yaml").write_text("")
    (profiles / "half-made").mkdir()  # no identity file: not a profile the engine lists
    agents_of(home).mkdir(parents=True)
    (agents_of(home) / "frank").write_text("in the way")

    assert folders.listed(data) == [
        {"id": "default", "folder": str((agents_of(home) / "default").resolve())},
        {"id": "con", "folder": str((agents_of(home) / "con (Agent)").resolve())},
        {"id": "frank", "folder": None},
    ]
    assert not (agents_of(home) / "half-made").exists()


def test_listed_makes_each_agent_s_folder_at_most_once_per_run(home, data, monkeypatch):
    made: list[str] = []
    real = folders._make

    def counted(folder):
        made.append(folder.name)
        if folder.name == "frank":
            raise OSError(28, "No space left on device")
        return real(folder)

    monkeypatch.setattr(folders, "_make", counted)
    monkeypatch.setattr(folders, "_tried", set())
    profiles = data / "profiles"
    (profiles / "frank").mkdir(parents=True)
    (profiles / "frank" / "config.yaml").write_text("")

    first = folders.listed(data)
    assert first == [{"id": "default", "folder": str((agents_of(home) / "default").resolve())}, {"id": "frank", "folder": None}]
    assert folders.listed(data) == first
    assert folders.listed(data) == first
    assert made == ["default", "frank"], "one try each per run, the failed one too; a folder made is found without a write"


def test_a_folder_that_could_not_be_made_is_tried_again_only_when_that_agent_s_chat_asks(home, data, monkeypatch):
    """The orchestrator's ruling of 30 November 2026: the poll never tries again; the chat's own read (a person's click)
    names its Agent, and that one Agent's folder is tried again. A name the engine does not list makes nothing."""
    tries: list[str] = []
    full = {"on": True}
    real = folders._make

    def counted(folder):
        tries.append(folder.name)
        if full["on"]:
            raise OSError(28, "No space left on device")
        return real(folder)

    monkeypatch.setattr(folders, "_make", counted)
    monkeypatch.setattr(folders, "_tried", set())
    (data / "profiles" / "frank").mkdir(parents=True)
    (data / "profiles" / "frank" / "config.yaml").write_text("")

    none = [{"id": "default", "folder": None}, {"id": "frank", "folder": None}]
    assert folders.listed(data) == none
    full["on"] = False  # room again
    assert folders.listed(data) == none, "the poll never tries again"
    assert folders.listed(data, again="stranger") == none
    assert folders.listed(data, again="../frank") == none
    assert tries == ["default", "frank"]
    assert not (agents_of(home) / "stranger").exists()

    assert folders.listed(data, again="frank") == [
        {"id": "default", "folder": None},
        {"id": "frank", "folder": str((agents_of(home) / "frank").resolve())},
    ]
    assert tries == ["default", "frank", "frank"], "that Agent only"


def test_the_add_on_s_start_makes_every_agent_s_folder_and_never_stops_for_it(data, monkeypatch):
    from conftest import load_addon

    addon = load_addon()
    monkeypatch.setattr(addon, "_addon_home", lambda: data / "joybot")
    (data / "profiles" / "frank").mkdir(parents=True)
    (data / "profiles" / "frank" / "config.yaml").write_text("")

    addon._own_agent_folders()

    agents = folders.home() / "Joyfillia" / "Agents"
    assert sorted(path.name for path in agents.iterdir()) == ["default", "frank"]

    def broken(data_folder):
        raise RuntimeError("the profiles folder could not be read")

    monkeypatch.setattr(folders, "listed", broken)
    addon._own_agent_folders()


def test_a_folder_the_disk_gives_no_identity_is_not_ready(home, data, monkeypatch):
    """`system.file_id` is None for a disk that numbers nothing (0): the label could not be tied to the folder judged."""
    monkeypatch.setattr(folders.system, "file_id", lambda path: None)

    assert folders.ensure("frank", data_folder=data) is None

