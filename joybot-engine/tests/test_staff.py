"""Each Agent's name, role and character, read from the Agent's own record; and the Company's names."""

import pytest
import hermes_yaml as yaml
from conftest import part

staff_part = part("staff")
books_part = part("books")
BrainStore = part("store").BrainStore


def record(home, **own):
    home.mkdir(parents=True, exist_ok=True)
    (home / "profile.yaml").write_text(yaml.safe_dump({"ui_meta": {"joybot": own, "hermes-bots": {"title": "x"}}}), encoding="utf-8")


@pytest.fixture
def homes(root):
    frank, shema = root / "profiles" / "frank", root / "profiles" / "shema"
    record(frank, name="셀린 / Celine", role="Researcher", mascot="teta")
    shema.mkdir(parents=True)
    return {"default": root, "frank": frank, "shema": shema}


@pytest.fixture
def staff(root, homes):
    store = BrainStore(root / "joybot")
    yield staff_part.Staff(homes, books_part.Books(store))
    store.close()


def test_an_agents_name_role_and_character_come_from_its_own_record(staff):
    assert staff.get("frank") == staff_part.Member("frank", "셀린 / Celine", "Researcher", "teta", True)


def test_the_first_agent_is_stella_the_chief_of_staff_until_the_owner_says_otherwise(staff, root):
    assert staff.get("default") == staff_part.Member("default", "Stella", "Chief of Staff", "stella", True)
    record(root, name="Mutoni", role="My right hand")
    assert (staff.get("default").name, staff.get("default").role) == ("Mutoni", "My right hand")


def test_an_agent_nobody_named_goes_by_its_id_written_as_a_name(staff):
    assert staff.get("shema") == staff_part.Member("shema", "Shema", "", "", True)


def test_a_half_hired_agent_is_not_finished(staff, homes):
    record(homes["shema"], name="Shema", finished=False)
    assert staff.get("shema").finished is False


def test_a_record_that_cannot_be_read_gives_the_defaults(staff, homes):
    (homes["frank"] / "profile.yaml").write_text("ui_meta: [not, a, mapping\n", encoding="utf-8")
    assert staff.get("frank").name == "Frank"
    (homes["frank"] / "profile.yaml").write_text(yaml.safe_dump({"ui_meta": {"joybot": {"name": 7, "role": ["x"]}}}), encoding="utf-8")
    assert staff.get("frank") == staff_part.Member("frank", "Frank", "", "", True)


def test_everyone_is_listed_with_the_first_agent_first(staff):
    assert [member.agent_id for member in staff.all()] == ["default", "frank", "shema"]
    assert staff.get("nobody") is None


def test_the_company_has_no_names_until_the_owner_gives_them(staff):
    assert staff.company() == staff_part.Company("", "", "")
    company = staff.set_company(name="  Kigali Bakes ", owner="Moses", owner_email="moses@example.com")
    assert company == staff_part.Company("Kigali Bakes", "Moses", "moses@example.com") == staff.company()


def test_one_name_can_be_changed_without_the_others(staff):
    staff.set_company(name="Kigali Bakes", owner="Moses", owner_email="moses@example.com")
    assert staff.set_company(owner_email="") == staff_part.Company("Kigali Bakes", "Moses", "")


@pytest.mark.parametrize("bad", ["two\nlines", "x" * 81, 7])
def test_a_company_or_owner_name_must_be_one_short_line(staff, bad):
    with pytest.raises(ValueError):
        staff.set_company(name=bad)
    assert staff.company().name == ""


def test_a_role_with_a_line_break_or_2000_letters_is_refused():
    assert staff_part.checked_role("  Researcher for the bakery ") == "Researcher for the bakery"
    for bad in ("one\ntwo", "r" * 2000, "", "   ", 5):
        with pytest.raises(ValueError):
            staff_part.checked_role(bad)


def test_an_email_address_is_checked_for_shape_only():
    assert staff_part.checked_email(" Moses@Example.com ") == "Moses@Example.com"
    assert staff_part.checked_email("") == ""
    for bad in ("moses", "moses@", "@example.com", "a b@example.com", "a@b", "a@b.c\nBcc: x@y.z", "x" * 250 + "@example.com", 7):
        with pytest.raises(ValueError):
            staff_part.checked_email(bad)


def test_what_an_agent_is_told_uses_the_company_and_its_own_record(staff):
    staff.set_company(name="Kigali Bakes", owner="Moses")
    told = staff.soul("frank")
    assert told.startswith("# 셀린 / Celine\n") and "Researcher" in told and "Kigali Bakes" in told and "Moses" in told
    assert "first contact" in staff.soul("default") and "first contact" not in told
    assert staff.soul("nobody") is None


def test_colleagues_are_named_with_their_roles(staff):
    assert staff.labels() == {"default": "Stella (Chief of Staff)", "frank": "셀린 / Celine (Researcher)", "shema": "Shema"}
