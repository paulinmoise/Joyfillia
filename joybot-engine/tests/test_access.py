import pytest
from conftest import part

store_part, access = part("store"), part("access")
Scope, Workspace = store_part.Scope, store_part.Workspace
scope_for, home_for, target_for = access.scope_for, access.home_for, access.target_for


def workspace(ident, name, members=(), readers=()):
    return Workspace(id=ident, name=name, member_ids=tuple(members), reader_ids=tuple(readers), memory_count=0)


BAKERY = workspace(1, "Bakery", members=("frank", "shema"), readers=("ganza",))
LENDING = workspace(2, "Lending", members=("frank", "mutoni"))


def test_a_member_sees_its_workspace_and_company_memory():
    assert scope_for("shema", [BAKERY, LENDING]) == Scope(company=True, workspace_ids=frozenset({1}))
    assert scope_for("frank", [BAKERY, LENDING]) == Scope(company=True, workspace_ids=frozenset({1, 2}))


def test_an_agent_outside_the_workspace_sees_only_company_memory():
    assert scope_for("teta", [BAKERY, LENDING]) == Scope(company=True, workspace_ids=frozenset())
    assert scope_for("teta", []) == Scope(company=True, workspace_ids=frozenset())


def test_a_reader_sees_the_workspace_but_cannot_record_there():
    assert scope_for("ganza", [BAKERY, LENDING]) == Scope(company=True, workspace_ids=frozenset({1}))
    with pytest.raises(PermissionError):
        home_for("ganza", [BAKERY, LENDING])
    with pytest.raises(PermissionError):
        target_for("ganza", [BAKERY, LENDING], "Bakery")
    with pytest.raises(PermissionError):
        target_for("ganza", [BAKERY, LENDING], None)


def test_only_the_chief_of_staff_records_into_company_memory_without_a_workspace():
    with pytest.raises(PermissionError, match="not a Member of any Workspace"):
        home_for("teta", [BAKERY, LENDING])
    with pytest.raises(PermissionError):
        target_for("teta", [BAKERY, LENDING], "Company memory")
    assert home_for("default", [BAKERY, LENDING]) == ("company", None)
    assert target_for("default", [BAKERY, LENDING], None) == ("company", None)
    assert target_for("default", [BAKERY, LENDING], "Company memory") == ("company", None)


def test_an_agent_in_two_workspaces_records_into_the_older_one_unless_it_names_the_other():
    assert home_for("frank", [LENDING, BAKERY]) == ("workspace", 1)
    assert target_for("frank", [BAKERY, LENDING], None) == ("workspace", 1)
    assert target_for("frank", [BAKERY, LENDING], "  lending ") == ("workspace", 2)
    assert target_for("frank", [BAKERY, LENDING], "") == ("workspace", 1)


def test_naming_a_workspace_it_does_not_belong_to_is_refused_and_says_which_it_may_use():
    with pytest.raises(PermissionError) as refused:
        target_for("shema", [BAKERY, LENDING], "Lending")
    assert str(refused.value).endswith("You can record into: Bakery.")

    with pytest.raises(PermissionError) as unknown:
        target_for("frank", [BAKERY, LENDING], "Farm")
    assert str(unknown.value).endswith("You can record into: Bakery, Lending.")


def test_a_workspace_member_cannot_put_things_straight_into_company_memory():
    with pytest.raises(PermissionError) as refused:
        target_for("shema", [BAKERY], "Company memory")
    assert "Owner" in str(refused.value)


def test_an_agent_removed_from_a_workspace_stops_seeing_it_and_its_memories_stay(root):
    store = store_part.BrainStore(root / "joybot")
    bakery = store.create_workspace("Bakery")
    store.set_members(bakery.id, ["frank", "shema"])
    store.record(
        text="The oven supplier is Kigali Steel", layer="workspace", workspace_id=bakery.id,
        recorded_by="frank", stated_by_owner=False, source_kind="conversation",
    )

    store.set_members(bakery.id, ["shema"])

    assert store.search("supplier", scope_for("frank", store.workspaces())) == []
    [still_there] = store.search("supplier", scope_for("shema", store.workspaces()))
    assert still_there.recorded_by == "frank"
    store.close()


# ── who may change a Workspace's folder as its Members do (brief 251) ─────────────────────────────────────────────

NEW = workspace(3, "Kigali Cakes")


def facts(watched, started_in):
    """The two facts as the guard hands them: asked only when they decide."""
    def unasked():
        raise AssertionError("asked")

    return {"watched": (lambda: watched) if watched is not None else unasked,
            "started_in": (lambda: started_in) if started_in != "unasked" else unasked}


def test_a_member_works_in_its_workspace_and_no_fact_is_asked():
    assert access.works_in("frank", BAKERY, **facts(None, "unasked"))


def test_the_chief_of_staff_works_in_a_workspace_in_a_watched_session_that_started_there():
    assert access.works_in(access.CHIEF_OF_STAFF, NEW, **facts(True, NEW.id))
    assert access.works_in(access.CHIEF_OF_STAFF, BAKERY, **facts(True, BAKERY.id))


@pytest.mark.parametrize(("watched", "started_in"), [(False, 3), (True, None), (True, 1)])
def test_the_chief_of_staff_does_not_work_in_a_workspace_unwatched_or_from_a_session_started_elsewhere(watched, started_in):
    assert not access.works_in(access.CHIEF_OF_STAFF, NEW, **facts(watched, started_in))


def test_another_agent_that_is_no_member_does_not_work_there_and_no_fact_is_asked():
    assert not access.works_in("teta", NEW, **facts(None, "unasked"))
    assert not access.works_in("ganza", BAKERY, **facts(None, "unasked"))  # a Reader
