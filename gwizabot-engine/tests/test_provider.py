import json

import pytest
from conftest import load_addon, part

addon = load_addon()
store_part = part("store")
BrainStore, EVERYTHING, last_problem = store_part.BrainStore, store_part.EVERYTHING, store_part.last_problem


def home_of(root, agent):
    return root if agent == "default" else root / "profiles" / agent


def provider(root, agent, *, context="primary", identity=None, session="s1"):
    """That Agent's connection to the Brain, started the way Hermes starts it."""
    home = home_of(root, agent)
    home.mkdir(parents=True, exist_ok=True)
    started = addon.BrainProvider()
    started.initialize(
        session, hermes_home=str(home), agent_identity=agent if identity is None else identity,
        agent_context=context, platform="desktop",
    )
    return started


def remember(who, text, **args):
    return json.loads(who.handle_tool_call("brain_remember", {"text": text, **args}))


def search(who, query):
    return json.loads(who.handle_tool_call("brain_search", {"query": query}))


@pytest.fixture
def bakery(root):
    """A Workspace "Bakery" with keza and shema as Members. teta is in no Workspace."""
    store = BrainStore(root / "gwizabot")
    workspace = store.create_workspace("Bakery")
    store.set_members(workspace.id, ["keza", "shema"])
    store.close()
    return workspace


def everything(root):
    store = BrainStore(root / "gwizabot")
    try:
        return store.recent(EVERYTHING)
    finally:
        store.close()


def test_what_one_member_remembers_another_member_is_given(root, bakery):
    keza, shema = provider(root, "keza"), provider(root, "shema")

    answer = remember(keza, "The oven supplier is Kigali Steel")

    assert answer == {"ok": True, "id": 1, "where": "Bakery"}
    assert "The oven supplier is Kigali Steel (Bakery, keza noted" in shema.prefetch("who is our oven supplier?")
    assert search(shema, "supplier")["memories"][0]["text"] == "The oven supplier is Kigali Steel"


def test_an_agent_outside_the_workspace_is_given_nothing(root, bakery):
    remember(provider(root, "keza"), "The oven supplier is Kigali Steel")
    teta = provider(root, "teta")

    assert teta.prefetch("who is our oven supplier?") == ""
    assert search(teta, "supplier") == {"ok": True, "memories": []}


def test_the_chief_of_staff_records_into_company_memory_and_everyone_is_given_it(root, bakery):
    chief = provider(root, "default")

    answer = remember(chief, "The Owner wants reports no longer than one page", stated_by_owner=True)

    assert answer["where"] == "Company memory"
    for agent in ("keza", "teta"):
        given = provider(root, agent).prefetch("how long should a report be?")
        assert "one page (Company memory, the Chief of Staff noted, as said by the Owner" in given
    [kept] = everything(root)
    assert (kept.layer, kept.recorded_by, kept.stated_by_owner, kept.owner_reported) == ("company", "default", False, True)
    assert (kept.source_kind, kept.source_ref) == ("conversation", "s1")


def test_remembering_into_a_workspace_it_does_not_belong_to_is_refused_in_words(root, bakery):
    teta = provider(root, "teta")

    answer = remember(teta, "Sneaking this in", workspace="Bakery")

    assert answer["ok"] is False and "Bakery" in answer["error"] and "cannot record" in answer["error"]
    assert everything(root) == []


def test_a_member_of_two_workspaces_can_name_the_other(root, bakery):
    store = BrainStore(root / "gwizabot")
    lending = store.create_workspace("Lending")
    store.set_members(lending.id, ["keza"])
    store.close()
    keza = provider(root, "keza")

    assert remember(keza, "Oven loan is at 4 percent", workspace="lending")["where"] == "Lending"
    assert remember(keza, "Ovens are serviced in March")["where"] == "Bakery"


def test_telling_it_the_same_thing_twice_keeps_one_memory(root, bakery):
    keza = provider(root, "keza")

    first = remember(keza, "The oven supplier is Kigali Steel")
    again = remember(keza, "  the oven supplier is kigali steel ")

    assert again == {"ok": True, "id": first["id"], "where": "Bakery", "already_known": True}
    assert len(everything(root)) == 1


def test_a_note_the_agent_writes_for_itself_reaches_its_workspace(root, bakery):
    keza, shema = provider(root, "keza"), provider(root, "shema")

    keza.on_memory_write("add", "memory", "Flour price rose 8%", {"session_id": "s1"})

    assert "Flour price rose 8% (Bakery, keza noted" in shema.prefetch("flour price")
    [kept] = everything(root)
    assert (kept.source_kind, kept.stated_by_owner) == ("notes", False)


def test_a_changed_note_changes_the_memory_not_adds_one(root, bakery):
    keza = provider(root, "keza")
    keza.on_memory_write("add", "memory", "Flour price rose 8%")

    keza.on_memory_write("replace", "memory", "Flour price rose 11%", {"old_text": "Flour price rose 8%"})

    assert [m.text for m in everything(root)] == ["Flour price rose 11%"]


def test_a_changed_note_the_brain_never_had_is_recorded_as_new(root, bakery):
    provider(root, "keza").on_memory_write("replace", "memory", "Sugar now comes from Kabuye", {"old_text": "never seen"})

    assert [m.text for m in everything(root)] == ["Sugar now comes from Kabuye"]


def test_a_removed_note_leaves_the_memory(root, bakery):
    keza = provider(root, "keza")
    keza.on_memory_write("add", "memory", "Flour price rose 8%")

    keza.on_memory_write("remove", "memory", "Flour price rose 8%")

    assert len(everything(root)) == 1


def test_a_note_too_long_for_one_memory_is_cut_at_a_whole_sentence(root, bakery):
    long_note = "The oven needs servicing every March. " * 80

    provider(root, "keza").on_memory_write("add", "memory", long_note)

    [kept] = everything(root)
    assert len(kept.text) <= store_part.MAX_TEXT and kept.text.endswith("every March.")


def test_a_member_removed_from_the_workspace_is_given_nothing_at_its_next_question(root, bakery):
    keza, shema = provider(root, "keza"), provider(root, "shema")
    remember(keza, "The oven supplier is Kigali Steel")
    assert "Kigali Steel" in shema.prefetch("oven supplier")

    store = BrainStore(root / "gwizabot")
    store.set_members(bakery.id, ["keza"])
    store.close()

    assert shema.prefetch("oven supplier") == ""


def test_a_helper_records_nothing(root, bakery):
    helper = provider(root, "keza", context="subagent")

    helper.on_memory_write("add", "memory", "A Helper should not write this")
    answer = remember(helper, "Nor this")

    assert answer["ok"] is False and everything(root) == []


def test_the_agent_is_known_from_its_folder_when_hermes_does_not_name_it(root, bakery):
    for identity in ("custom", ""):
        remember(provider(root, "keza", identity=identity), f"Recorded while Hermes called me {identity or 'nothing'}")

    assert {m.recorded_by for m in everything(root)} == {"keza"}
    assert remember(provider(root, "default", identity="custom"), "From the first Agent")["where"] == "Company memory"
    assert remember(provider(root, "default", identity=""), "Also from the first Agent")["where"] == "Company memory"


def test_loading_the_brain_marks_the_agent_as_connected(root, bakery):
    provider(root, "keza")
    provider(root, "default")

    store = BrainStore(root / "gwizabot")
    assert sorted(store.seen()) == ["default", "keza"]
    store.close()


def test_a_store_that_will_not_open_does_not_break_the_turn(root):
    (root / "gwizabot").mkdir()
    (root / "gwizabot" / "brain.db").write_bytes(b"this is not a database, it is a text file" * 40)

    broken = provider(root, "keza")

    assert broken.prefetch("anything at all") == "" and broken.system_prompt_block() == ""
    answer = remember(broken, "Trying to keep this")
    assert answer == {"ok": False, "error": "The Brain could not be reached."}
    broken.on_memory_write("add", "memory", "And this")
    problem = last_problem(root / "gwizabot")
    assert (problem["agent"], problem["operation"]) == ("keza", "open")
    broken.shutdown()


@pytest.mark.parametrize(
    ("tool", "args"),
    [
        ("brain_remember", {}),
        ("brain_remember", {"text": ""}),
        ("brain_remember", {"text": "x" * 10_000}),
        ("brain_remember", {"text": 42}),
        ("brain_search", {}),
        ("brain_search", {"query": None}),
        ("brain_forget_everything", {"text": "x y"}),
    ],
)
def test_the_tools_answer_in_json_even_for_nonsense(root, bakery, tool, args):
    answer = json.loads(provider(root, "keza").handle_tool_call(tool, args))

    assert answer["ok"] is False and isinstance(answer["error"], str) and answer["error"].endswith(".")
    assert everything(root) == []


def test_searching_for_nothing_in_particular_is_not_an_error(root, bakery):
    assert search(provider(root, "keza"), "?!") == {"ok": True, "memories": []}


def test_nothing_the_agent_said_is_written_to_the_problems_file(root, bakery):
    keza = provider(root, "keza")
    keza._store.close()

    answer = remember(keza, "The safe code word is zanzibar")
    keza.on_memory_write("add", "memory", "zanzibar again")
    assert keza.prefetch("zanzibar") == ""

    assert answer["ok"] is False
    assert "zanzibar" not in (root / "gwizabot" / "problems.jsonl").read_text()
    assert last_problem(root / "gwizabot")["agent"] == "keza"


def test_two_providers_in_one_program_keep_their_own_agent(root, bakery):
    keza, chief = provider(root, "keza"), provider(root, "default")

    remember(keza, "Known to the bakery only")
    remember(chief, "Known to the whole Company")

    assert "Bakery" in keza.system_prompt_block() and "Bakery" not in chief.system_prompt_block()
    assert {m.text: m.recorded_by for m in everything(root)} == {
        "Known to the bakery only": "keza",
        "Known to the whole Company": "default",
    }


# Found on the first real run: an Agent hired and spoken to before it had the Brain stayed without
# it until the engine restarted. Hermes rebuilds a started Agent only when this answer changes, and
# asks it of a provider that has not been initialized.
def test_it_tells_the_engine_it_is_there_so_a_started_agent_is_rebuilt_with_the_brain():
    from conftest import ADDON_DIR

    signature = addon.BrainProvider().identity_signature()

    assert signature == {"brain": "gwizabot", "version": int((ADDON_DIR / "VERSION").read_text())}


def test_it_offers_its_two_tools_and_its_name(root, bakery):
    keza = provider(root, "keza")

    assert keza.name == "gwizabot" and keza.is_available() is True
    assert [tool["name"] for tool in keza.get_tool_schemas()][:2] == ["brain_remember", "brain_search"]


def test_an_agent_is_told_who_it_works_with(root, bakery):
    import hermes_yaml as yaml

    shema_home = home_of(root, "shema")
    shema_home.mkdir(parents=True, exist_ok=True)
    (shema_home / "config.yaml").write_text("")
    (shema_home / "profile.yaml").write_text(
        yaml.safe_dump({"ui_meta": {"gwizabot": {"name": "Shema", "role": "Analyst"}}}), encoding="utf-8"
    )

    assert "- In Bakery you work with Shema (Analyst)." in provider(root, "keza").system_prompt_block()


def test_the_briefing_is_still_given_when_the_colleagues_cannot_be_read(root, bakery, monkeypatch):
    def broken(*args, **kwargs):
        raise OSError("no folder")

    monkeypatch.setattr(part("attach"), "agent_homes", broken)
    assert "# The Brain" in provider(root, "keza").system_prompt_block()
