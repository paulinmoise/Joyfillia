from pathlib import Path

from conftest import part

attach = part("attach")


def copy_of(home: Path) -> Path:
    return home / "plugins" / "gwizabot"


def test_brain_root_of_a_named_agent_is_the_data_folder():
    assert attach.brain_root(Path("X") / "profiles" / "keza") == Path("X")
    assert attach.brain_root("X") == Path("X")


def test_a_folder_that_only_happens_to_be_called_profiles_is_not_mistaken_for_one():
    assert attach.brain_root(Path("profiles")) == Path("profiles")


def agent_folder(root, name):
    """A folder Hermes would count as an Agent: a valid id and one of its own files inside."""
    home = root / "profiles" / name
    home.mkdir(parents=True)
    (home / "config.yaml").write_text("")
    return home


def test_every_agent_is_listed_and_hermess_own_folders_are_not(root):
    agent_folder(root, "keza")
    (root / "profiles" / ".deleted").mkdir()
    (root / "profiles" / "notes.txt").write_text("not an Agent")

    assert attach.agent_homes(root) == {"default": root, "keza": root / "profiles" / "keza"}


def test_every_agent_gets_a_copy_and_the_setting(root, source):
    agent_folder(root, "keza")
    (root / "profiles" / ".deleted").mkdir()
    asked = []

    report = attach.attach_all(root, source, write_setting=lambda home: asked.append(home) or True)

    assert (copy_of(root / "profiles" / "keza") / "VERSION").read_text() == (source / "VERSION").read_text()
    assert (copy_of(root) / "__init__.py").is_file()
    assert sorted(report.attached) == ["default", "keza"]
    assert report.unchanged == [] and report.failed == []
    assert root / "profiles" / ".deleted" not in asked


def test_a_second_run_changes_nothing(root, source):
    agent_folder(root, "keza")
    attach.attach_all(root, source, write_setting=lambda home: True)

    report = attach.attach_all(root, source, write_setting=lambda home: False)

    assert report.attached == [] and sorted(report.unchanged) == ["default", "keza"]


def test_a_copy_that_differs_is_replaced_even_when_its_version_matches(root, source):
    attach.attach_all(root, source, write_setting=lambda home: False)
    (copy_of(root) / "__init__.py").write_text("# an older build")
    (copy_of(root) / "left_over.py").write_text("# a file the add-on no longer has")

    report = attach.attach_all(root, source, write_setting=lambda home: False)

    assert report.attached == ["default"]
    assert (copy_of(root) / "__init__.py").read_text() == (source / "__init__.py").read_text()
    assert not (copy_of(root) / "left_over.py").exists()


def test_compiled_leftovers_do_not_count_as_a_difference(root, source):
    attach.attach_all(root, source, write_setting=lambda home: False)
    (copy_of(root) / "__pycache__").mkdir()
    (copy_of(root) / "__pycache__" / "store.cpython-314.pyc").write_bytes(b"\0")

    assert attach.attach_all(root, source, write_setting=lambda home: False).attached == []


def test_the_installed_copy_is_never_copied_onto_itself(root, source):
    attach.attach_all(root, source, write_setting=lambda home: False)
    installed = copy_of(root)

    report = attach.attach_all(root, installed, write_setting=lambda home: False)

    assert report.unchanged == ["default"] and (installed / "__init__.py").is_file()


def test_one_agent_failing_does_not_stop_the_others(root, source):
    agent_folder(root, "keza")

    def write(home):
        if home.name == "keza":
            raise OSError("config.yaml is read-only")
        return True

    report = attach.attach_all(root, source, write_setting=write)

    assert report.attached == ["default"]
    assert report.failed == [{"agent": "keza", "reason": "OSError"}]
