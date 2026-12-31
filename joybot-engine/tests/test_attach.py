from pathlib import Path

import pytest

from conftest import part

attach = part("attach")


def copy_of(home: Path) -> Path:
    return home / "plugins" / "joybot"


def test_brain_root_of_a_named_agent_is_the_data_folder():
    assert attach.brain_root(Path("X") / "profiles" / "frank") == Path("X")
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
    agent_folder(root, "frank")
    (root / "profiles" / ".deleted").mkdir()
    (root / "profiles" / "notes.txt").write_text("not an Agent")

    assert attach.agent_homes(root) == {"default": root, "frank": root / "profiles" / "frank"}


def test_every_agent_gets_a_copy_and_the_setting(root, source):
    agent_folder(root, "frank")
    (root / "profiles" / ".deleted").mkdir()
    asked = []

    report = attach.attach_all(root, source, write_setting=lambda home: asked.append(home) or True)

    assert (copy_of(root / "profiles" / "frank") / "VERSION").read_text() == (source / "VERSION").read_text()
    assert (copy_of(root) / "__init__.py").is_file()
    assert sorted(report.attached) == ["default", "frank"]
    assert report.unchanged == [] and report.failed == []
    assert root / "profiles" / ".deleted" not in asked


def test_a_second_run_changes_nothing(root, source):
    agent_folder(root, "frank")
    attach.attach_all(root, source, write_setting=lambda home: True)

    report = attach.attach_all(root, source, write_setting=lambda home: False)

    assert report.attached == [] and sorted(report.unchanged) == ["default", "frank"]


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
    agent_folder(root, "frank")

    def write(home):
        if home.name == "frank":
            raise OSError("config.yaml is read-only")
        return True

    report = attach.attach_all(root, source, write_setting=write)

    assert report.attached == ["default"]
    assert report.failed == [{"agent": "frank", "reason": "OSError"}]


# ── the settings JoyBot writes for every Agent ─────────────────────────────

RIGHT = {
    "memory": {"provider": "joybot"},
    "approvals": {"timeout": 86400},
    "nous": {"guest": False},
    "wake_word": {"phrase": "hey joybot", "provider": "sherpa"},
    "auth": {"adopt_external_logins": False},
    "telemetry": {"shared_metrics": {"enabled": False, "send": False, "offer_version": 2}},
    "onboarding": {"profile_build": "off"},
    "display": {"busy_input_mode": "queue"},
    "compression": {"in_place": True},
}


def test_a_new_agent_is_given_all_of_joybots_settings():
    settings = {}

    assert attach._agent_settings(settings) is True
    assert settings == RIGHT


def test_an_agent_is_given_a_days_wait_for_approvals_and_approvals_are_never_off():
    settings = {"approvals": {"mode": "off", "timeout": 300, "cron_mode": "deny"}}

    assert attach._agent_settings(settings) is True
    assert settings["approvals"] == {"mode": "manual", "timeout": 86400, "cron_mode": "deny"}


def test_an_approval_mode_the_owner_chose_is_kept_unless_it_is_off():
    for mode in ("smart", "manual"):
        settings = {"approvals": {"mode": mode}}
        attach._agent_settings(settings)
        assert settings["approvals"]["mode"] == mode


def test_the_nous_free_tier_is_switched_off_and_nothing_else_about_nous_is_touched():
    settings = {"nous": {"guest": True, "portal": "https://portal.example"}}

    assert attach._agent_settings(settings) is True
    assert settings["nous"] == {"guest": False, "portal": "https://portal.example"}


def test_hermess_own_wake_phrase_becomes_joybots_on_the_engine_that_listens_for_what_is_written():
    for before in ({}, {"wake_word": {"phrase": "hey hermes", "provider": "auto", "enabled": True}}, {"wake_word": {"phrase": " Hey Hermes "}}):
        settings = dict(before)
        attach._agent_settings(settings)
        assert (settings["wake_word"]["phrase"], settings["wake_word"]["provider"]) == ("hey joybot", "sherpa")
    assert settings["wake_word"] == {"phrase": "hey joybot", "provider": "sherpa"}


def test_a_wake_phrase_the_owner_chose_is_left_alone():
    settings = {**RIGHT, "wake_word": {"phrase": "hey stella", "provider": "openwakeword"}}

    assert attach._agent_settings(settings) is False
    assert settings["wake_word"] == {"phrase": "hey stella", "provider": "openwakeword"}


def test_a_message_typed_while_an_agent_works_waits_its_turn():
    for before in ({}, {"display": {}}, {"display": {"busy_input_mode": "interrupt", "streaming": True}}):
        settings = dict(before)
        attach._agent_settings(settings)
        assert settings["display"]["busy_input_mode"] == "queue"
    # What else is in that section is kept.
    assert settings["display"]["streaming"] is True


def test_adding_to_the_work_under_way_is_kept_if_someone_chose_it():
    settings = {"display": {"busy_input_mode": "steer"}}

    attach._agent_settings(settings)

    assert settings["display"]["busy_input_mode"] == "steer"


def test_settings_already_right_are_not_rewritten():
    settings = {key: dict(value) for key, value in RIGHT.items()}

    assert attach._agent_settings(settings) is False
    assert settings == RIGHT


def test_other_settings_are_kept_as_they_were():
    settings = {"model": {"default": "z-ai/glm-5.3-flash"}, "memory": {"provider": "builtin", "max_notes": 5}}

    attach._agent_settings(settings)

    assert settings["model"] == {"default": "z-ai/glm-5.3-flash"}
    assert settings["memory"] == {"provider": "joybot", "max_notes": 5}


def test_a_section_that_is_not_a_table_is_replaced_not_crashed_on():
    settings = {"approvals": "manual", "nous": None, "wake_word": 7, "memory": []}

    assert attach._agent_settings(settings) is True
    assert settings == RIGHT


def test_attaching_writes_the_settings_through_the_writer_it_is_given(root, source):
    agent_folder(root, "frank")
    written = []

    report = attach.attach_all(root, source, write_setting=lambda home: written.append(home.name) or True)

    assert sorted(written) == sorted([root.name, "frank"])
    assert report.attached == ["default", "frank"]


def test_a_run_nobody_watches_can_never_be_set_to_approve_by_itself():
    settings = {"approvals": {"cron_mode": "approve", "single_query_mode": "approve", "unattended_mode": "approve"}}

    assert attach._agent_settings(settings) is True
    assert settings["approvals"] == {
        "cron_mode": "deny", "single_query_mode": "deny", "unattended_mode": "deny", "timeout": 86400,
    }


def test_unattended_modes_that_already_deny_are_not_written():
    settings = {key: dict(value) for key, value in RIGHT.items()}
    settings["approvals"]["cron_mode"] = "deny"

    assert attach._agent_settings(settings) is False


# ── a compressed conversation keeps its id (brief 360) ────────────────────────


def test_an_agent_set_to_change_a_conversations_id_is_put_right_and_nothing_else_in_its_file_changes(root):
    home = agent_folder(root, "frank")
    attach.write_agent_settings(home)
    right = (home / "config.yaml").read_text(encoding="utf-8")
    assert "  in_place: true\n" in right
    theirs = right.replace("  in_place: true\n", "  in_place: false\n  threshold: 0.4\n") + "model:\n  default: x/y\n"
    (home / "config.yaml").write_text(theirs, encoding="utf-8")

    assert attach.write_agent_settings(home) is True
    assert (home / "config.yaml").read_text(encoding="utf-8") == theirs.replace("in_place: false", "in_place: true")
    assert attach.write_agent_settings(home) is False


def test_a_new_agent_and_the_company_keep_the_setting_in_their_files_and_a_second_attach_changes_nothing(root, source):
    """The engine's writer leaves out a value that equals its own default: the pin is kept all the same, so an engine
    whose default changes changes nothing here."""
    frank = agent_folder(root, "frank")

    first = attach.attach_all(root, source, write_setting=attach.write_agent_settings)
    again = attach.attach_all(root, source, write_setting=attach.write_agent_settings)

    assert first.failed == again.failed == [] and sorted(again.unchanged) == ["default", "frank"]
    for home in (root, frank):
        assert attach.read_settings(home)["compression"] == {"in_place": True}


# ── Plan 4, Task 2: no borrowed sign-ins, no questions from Hermes's own first run ──


def test_borrowed_sign_ins_are_switched_off_for_every_agent():
    settings = {"auth": {"codex_login": "device_code"}}

    assert attach._agent_settings(settings) is True
    assert settings["auth"] == {"codex_login": "device_code", "adopt_external_logins": False}


def test_the_usage_statistics_question_is_answered_no():
    settings = {}
    attach._agent_settings(settings)

    assert settings["telemetry"]["shared_metrics"] == {"enabled": False, "send": False, "offer_version": 2}


def test_an_owner_who_chose_to_share_usage_statistics_keeps_that_choice():
    settings = {"telemetry": {"shared_metrics": {"enabled": True, "send": True, "offer_version": 2}, "other": 1}}
    attach._agent_settings(settings)

    assert settings["telemetry"] == {"shared_metrics": {"enabled": True, "send": True, "offer_version": 2}, "other": 1}


def test_hermes_does_not_offer_to_build_a_profile_of_the_user():
    settings = {"onboarding": {"seen": {"x": True}}}
    attach._agent_settings(settings)

    assert settings["onboarding"] == {"seen": {"x": True}, "profile_build": "off"}


@pytest.mark.parametrize("memory_gb,tasks", [(7.8, 2), (11.9, 2), (15.9, 4), (23.9, 4), (31.9, 8), (64, 8), (0, 2), (-1, 2)])
def test_tasks_at_once_follows_the_pcs_memory(memory_gb, tasks):
    assert attach.tasks_at_once(memory_gb) == tasks


def test_the_company_gets_its_own_first_run_and_a_limit_on_tasks_at_once():
    settings = {}

    assert attach._company_settings(settings, memory_gb=15.9) is True
    assert settings == {"onboarding": {"run": False}, "kanban": {"max_in_progress": 4, "auto_decompose": False}}
    assert attach._company_settings(settings, memory_gb=15.9) is False


def test_a_task_limit_the_owner_set_by_hand_is_left_alone():
    settings = {"kanban": {"max_in_progress": 6, "auto_decompose": True, "failure_limit": 3}}
    attach._company_settings(settings, memory_gb=7.8)

    assert settings["kanban"] == {"max_in_progress": 6, "auto_decompose": True, "failure_limit": 3}


def test_hermess_own_first_run_is_switched_off_even_when_it_was_on():
    settings = {"onboarding": {"run": True, "seen": {}}}
    attach._company_settings(settings, memory_gb=8)

    assert settings["onboarding"] == {"run": False, "seen": {}}


def test_the_company_settings_are_written_to_the_first_agents_folder_only(root, monkeypatch):
    written = []
    monkeypatch.setattr(attach, "_edit_settings", lambda home, edit: written.append(home) or True)

    assert attach.write_company_settings(root, memory_gb=16) is True
    assert written == [root]


def test_a_usage_statistics_question_hermes_left_open_is_answered_no_too():
    settings = {"telemetry": {"shared_metrics": {"enabled": None, "offer_version": 1}}}
    attach._agent_settings(settings)

    assert settings["telemetry"]["shared_metrics"] == {"enabled": False, "send": False, "offer_version": 2}


def test_a_no_that_hermes_keeps_as_just_the_question_s_version_is_not_written_again():
    settings = {**RIGHT, "telemetry": {"shared_metrics": {"offer_version": 2}}}

    assert attach._agent_settings(settings) is False
    assert settings["telemetry"] == {"shared_metrics": {"offer_version": 2}}


# ── an Agent's email ──────────────────────────────────────────────────────────


def test_an_agent_gets_agentmail_as_a_connected_app():
    settings = {}

    assert attach._email_settings(settings, connected=True) is True
    assert settings["mcp_servers"]["agentmail"]["url"] == "https://mcp.agentmail.to/mcp"
    assert attach.email_connected(settings) is True


def test_the_key_is_never_written_into_the_agents_settings():
    settings = {}
    attach._email_settings(settings, connected=True)

    # Only the key's name: Hermes fills in the value from the Agent's own key file when it connects,
    # so the key is in no settings file and never in the Agent's terminal.
    assert settings["mcp_servers"]["agentmail"]["headers"] == {"x-api-key": "${AGENTMAIL_API_KEY}"}
    assert "am_" not in repr(settings)


def test_an_agent_can_read_and_send_email_and_nothing_else():
    settings = {}
    attach._email_settings(settings, connected=True)
    tools = settings["mcp_servers"]["agentmail"]["tools"]["include"]

    assert {"send_message", "reply_to_message", "list_inboxes", "list_messages", "get_message", "get_thread"} <= set(tools)
    # Nothing that deletes, sends later by itself, invites, or signs the inbox up elsewhere.
    for word in ("delete", "draft", "event", "calendar", "app", "organization", "labs", "forward", "upload", "create", "update"):
        assert not any(word in tool for tool in tools), word


def test_connecting_twice_changes_nothing():
    settings = {}
    attach._email_settings(settings, connected=True)
    before = repr(settings)

    assert attach._email_settings(settings, connected=True) is False
    assert repr(settings) == before


def test_taking_the_email_away_leaves_the_owners_other_connected_apps():
    settings = {"mcp_servers": {"notion": {"url": "https://mcp.notion.com/mcp"}}}
    attach._email_settings(settings, connected=True)

    assert attach._email_settings(settings, connected=False) is True
    assert settings["mcp_servers"] == {"notion": {"url": "https://mcp.notion.com/mcp"}}
    assert attach.email_connected(settings) is False


def test_taking_the_email_away_from_an_agent_that_has_none_changes_nothing():
    settings = {"model": {"default": "m"}}

    assert attach._email_settings(settings, connected=False) is False
    assert settings == {"model": {"default": "m"}}


def test_a_connection_the_owner_changed_by_hand_is_put_back_to_read_and_send():
    settings = {"mcp_servers": {"agentmail": {"url": "https://mcp.agentmail.to/mcp", "headers": {"x-api-key": "${AGENTMAIL_API_KEY}"}}}}

    # All 54 tools, deleting included: not what an Agent is meant to have.
    assert attach.email_connected(settings) is False
    assert attach._email_settings(settings, connected=True) is True
    assert "delete_inbox" not in settings["mcp_servers"]["agentmail"]["tools"]["include"]


def test_connected_apps_that_are_not_a_table_are_replaced_not_crashed_on():
    settings = {"mcp_servers": "none"}

    assert attach._email_settings(settings, connected=True) is True
    assert attach.email_connected(settings) is True


# ── light mode (stage 7, phase 6a) ────────────────────────────────────────────


def fake_settings_file(monkeypatch, settings: dict) -> dict:
    """The first Agent's config.yaml as a dict the writers edit in place, as Hermes's reader would hand it."""
    def edit(home, change):
        return bool(change(settings))

    monkeypatch.setattr(attach, "_edit_settings", edit)
    return settings


def light(settings: dict, memory_gb: float, *, on: bool | None = None) -> int:
    """The Tasks limit written for a PC with that much memory, light mode on, off, or left to itself."""
    if on is not None:
        settings.setdefault("joybot", {})["light_mode"] = on
    attach._company_settings(settings, memory_gb=memory_gb)
    return settings["kanban"]["max_in_progress"]


def test_light_mode_on_gives_two_tasks_whatever_the_memory():
    assert light({}, 15.9, on=True) == 2
    assert light({}, 64, on=True) == 2


def test_light_mode_off_gives_the_memorys_own_number():
    assert light({}, 15.9, on=False) == 4
    assert light({}, 64, on=False) == 8
    assert light({}, 7.8, on=False) == 2


@pytest.mark.parametrize("memory_gb,on", [(7.4, True), (7.8, True), (8, True), (8.9, True), (9, False), (11.9, False), (15.9, False), (64, False), (0, True), (-1, True)])
def test_light_mode_is_on_by_itself_at_8_gb_or_less_and_the_pcs_memory_is_what_decides(memory_gb, on):
    assert attach.light_mode_on({}, memory_gb) is on


def test_a_choice_of_the_owner_wins_over_the_memory():
    assert attach.light_mode_on({"joybot": {"light_mode": False}}, 7.8) is False
    assert attach.light_mode_on({"joybot": {"light_mode": True}}, 64) is True


@pytest.mark.parametrize("junk", ["yes", 1, 0, None, [], {}])
def test_a_choice_that_is_not_a_yes_or_a_no_is_ignored(junk):
    assert attach.light_mode_on({"joybot": {"light_mode": junk}}, 64) is False
    assert attach.light_mode_on({"joybot": {"light_mode": junk}}, 7.8) is True


def test_a_section_that_is_not_a_table_is_ignored_by_light_mode():
    assert attach.light_mode_on({"joybot": "on"}, 64) is False


def test_left_to_itself_the_limit_is_what_it_was_before_light_mode_and_no_section_of_ours_is_written():
    settings = {}
    assert light(settings, 15.9) == 4
    assert settings == {"onboarding": {"run": False}, "kanban": {"max_in_progress": 4, "auto_decompose": False}}
    assert light({}, 7.8) == 2


@pytest.mark.parametrize("memory_gb,on", [(15.9, True), (15.9, False), (7.8, True), (64, True)])
def test_a_number_the_owner_set_by_hand_is_kept_with_light_mode_on_or_off(memory_gb, on):
    settings = {"kanban": {"max_in_progress": 6}}
    assert light(settings, memory_gb, on=on) == 6


def test_a_hand_set_number_is_kept_when_light_mode_is_left_to_itself():
    assert light({"kanban": {"max_in_progress": 2}}, 15.9) == 2
    assert light({"kanban": {"max_in_progress": 3}}, 7.8) == 3


def test_switching_light_mode_moves_the_limit_joybot_wrote_and_back():
    settings = {}
    assert light(settings, 15.9) == 4
    assert light(settings, 15.9, on=True) == 2
    assert light(settings, 15.9, on=False) == 4


def test_a_second_run_with_light_mode_chosen_changes_nothing():
    settings = {"joybot": {"light_mode": True}}
    assert attach._company_settings(settings, memory_gb=15.9) is True
    assert attach._company_settings(settings, memory_gb=15.9) is False


def test_the_owners_choice_is_left_in_the_settings_as_it_was():
    settings = {"joybot": {"light_mode": True, "other": 1}}
    attach._company_settings(settings, memory_gb=15.9)
    assert settings["joybot"] == {"light_mode": True, "other": 1}


def test_writing_light_mode_on_lowers_the_limit_and_keeps_the_choice(monkeypatch, root):
    settings = fake_settings_file(monkeypatch, {"kanban": {"max_in_progress": 4}})

    assert attach.write_light_mode(root, True, memory_gb=15.9) is True
    assert settings["kanban"]["max_in_progress"] == 2
    assert settings["joybot"]["light_mode"] is True
    assert attach.write_light_mode(root, True, memory_gb=15.9) is False


def test_writing_light_mode_off_gives_the_memorys_own_number_back(monkeypatch, root):
    settings = fake_settings_file(monkeypatch, {"kanban": {"max_in_progress": 2}, "joybot": {"light_mode": True}})

    attach.write_light_mode(root, False, memory_gb=15.9)

    assert settings["kanban"]["max_in_progress"] == 4
    assert settings["joybot"]["light_mode"] is False


def test_writing_light_mode_never_moves_a_number_the_owner_set_by_hand(monkeypatch, root):
    settings = fake_settings_file(monkeypatch, {"kanban": {"max_in_progress": 6}})

    attach.write_light_mode(root, True, memory_gb=15.9)

    assert settings["kanban"]["max_in_progress"] == 6
    assert settings["joybot"]["light_mode"] is True


def test_light_mode_given_back_to_itself_follows_the_memory_again(monkeypatch, root):
    settings = fake_settings_file(monkeypatch, {"kanban": {"max_in_progress": 2}, "joybot": {"light_mode": True, "other": 1}})

    attach.write_light_mode(root, None, memory_gb=15.9)

    assert settings["joybot"] == {"other": 1}
    assert settings["kanban"]["max_in_progress"] == 4


def test_giving_light_mode_back_to_itself_leaves_no_empty_section(monkeypatch, root):
    settings = fake_settings_file(monkeypatch, {"joybot": {"light_mode": False}})

    attach.write_light_mode(root, None, memory_gb=15.9)

    assert "joybot" not in settings


def test_light_mode_is_written_to_the_first_agents_folder_only(monkeypatch, root):
    written = []
    monkeypatch.setattr(attach, "_edit_settings", lambda home, edit: written.append(home) or True)

    attach.write_light_mode(root, True, memory_gb=16)

    assert written == [root]


@pytest.mark.parametrize("junk", ["on", 1, [], {}])
def test_only_a_yes_a_no_or_nothing_can_be_written_as_the_choice(root, junk):
    with pytest.raises(ValueError):
        attach.write_light_mode(root, junk, memory_gb=16)


def test_reading_light_mode_tells_the_screens_what_they_need(monkeypatch, root):
    fake_settings_file(monkeypatch, {"joybot": {"light_mode": True}})

    assert attach.read_light_mode(root, memory_gb=15.9) == {
        "on": True, "chosen": True, "memory_gb": 15.9, "tasks_at_once": 2, "agents_at_once": 2,
    }


def test_reading_light_mode_left_to_itself_on_a_big_pc(monkeypatch, root):
    fake_settings_file(monkeypatch, {})

    assert attach.read_light_mode(root, memory_gb=31.9) == {
        "on": False, "chosen": None, "memory_gb": 31.9, "tasks_at_once": 8, "agents_at_once": None,
    }


def test_reading_light_mode_never_writes(monkeypatch, root):
    settings = fake_settings_file(monkeypatch, {"joybot": {"light_mode": "junk"}})

    attach.read_light_mode(root, memory_gb=15.9)

    assert settings == {"joybot": {"light_mode": "junk"}}


def test_a_pc_whose_memory_cannot_be_read_is_given_light_mode_and_says_so(monkeypatch, root):
    fake_settings_file(monkeypatch, {})
    monkeypatch.setattr(attach, "installed_memory_gb", lambda: 0.0)

    found = attach.read_light_mode(root)

    assert found["on"] is True and found["tasks_at_once"] == 2 and found["memory_gb"] == 0.0


def test_agents_at_work_counts_each_agent_once_and_ignores_what_is_not_a_name():
    assert attach.agents_at_work(["frank", "teta", "frank", "", None, 3, "  "]) == 2
    assert attach.agents_at_work([]) == 0
    assert attach.agents_at_work(["frank", "default"]) == 2


def test_reading_light_mode_counts_the_agents_at_work_and_how_many_wait(monkeypatch, root):
    fake_settings_file(monkeypatch, {"joybot": {"light_mode": True}})

    found = attach.read_light_mode(root, memory_gb=7.8, working=["boss", "frank", "teta", "frank"])

    assert found["at_work"] == 3
    assert found["waiting"] == 1
    assert found["agents_at_once"] == 2


def test_with_light_mode_off_nobody_waits(monkeypatch, root):
    fake_settings_file(monkeypatch, {"joybot": {"light_mode": False}})

    found = attach.read_light_mode(root, memory_gb=7.8, working=["a", "b", "c", "d"])

    assert found["at_work"] == 4 and found["waiting"] == 0 and found["agents_at_once"] is None


def test_the_count_is_left_out_when_the_screens_give_none(monkeypatch, root):
    fake_settings_file(monkeypatch, {})

    assert "at_work" not in attach.read_light_mode(root, memory_gb=7.8)


def test_the_existing_writer_still_takes_only_the_memory(monkeypatch, root):
    settings = fake_settings_file(monkeypatch, {"joybot": {"light_mode": True}})

    assert attach.write_company_settings(root, memory_gb=16) is True
    assert settings["kanban"]["max_in_progress"] == 2
