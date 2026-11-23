"""The nightly tidy-up: what it merges and what it only proposes, the night's line, and the Owner's doors."""

from __future__ import annotations

from conftest import part

store_part = part("store")
tidy = part("tidy")
Memory = store_part.Memory

BAKERY, LENDING, CAFE = 1, 2, 3


def memory(ident: int, text: str, *, workspace: int | None = BAKERY, by: str = "frank", at: str = "2026-11-01T09:00:00Z"):
    owner = by == store_part.OWNER
    return Memory(
        id=ident, text=text, layer="workspace" if workspace else "company", workspace_id=workspace,
        recorded_by=by, stated_by_owner=owner, source_kind="owner" if owner else "conversation", source_ref="",
        recorded_at=at, edited_at=None,
    )


# ── the rules, over a list of Memories ───────────────────────────────────────


def test_two_copies_differing_only_in_case_and_a_full_stop_become_one_and_the_owners_wins():
    agents = memory(1, "Orders before noon are ready the same day.", at="2026-10-01T09:00:00Z")
    owners = memory(2, "orders before noon are ready the same day", by="owner", at="2026-11-01T09:00:00Z")

    found = tidy.plan([agents, owners])

    assert [(merge.keep.id, [m.id for m in merge.drop]) for merge in found.merges] == [(2, [1])]


def test_without_the_owners_version_the_oldest_is_kept_and_copies_in_other_places_are_not_merged():
    newer = memory(1, "Flour comes on Mondays", at="2026-11-02T09:00:00Z")
    older = memory(2, "Flour comes on Mondays!", by="shema", at="2026-11-01T09:00:00Z")
    elsewhere = memory(3, "flour comes on mondays", workspace=LENDING)
    in_company = memory(4, "Flour comes on Mondays", workspace=None)

    found = tidy.plan([newer, older, elsewhere, in_company])

    assert [(merge.keep.id, [m.id for m in merge.drop]) for merge in found.merges] == [(2, [1])]


def test_orders_before_noon_and_orders_not_before_noon_are_proposed_never_merged():
    one = memory(1, "Orders before noon")
    other = memory(2, "Orders not before noon")
    unrelated = memory(3, "Moses prefers a phone call to email.")

    found = tidy.plan([one, other, unrelated])

    assert found.merges == ()
    assert [[m.id for m in pair] for pair in found.maybe_same] == [[1, 2]]


def test_the_designs_two_wordings_are_maybe_the_same_and_one_shared_word_is_not():
    one = memory(1, "Orders before noon are ready the same day.")
    other = memory(2, "Orders placed before 12 are ready that day.")
    calls = memory(3, "Call Moses")
    other_calls = memory(4, "Call Anna")
    in_lending = memory(5, "Orders before noon are ready the same day, always.", workspace=LENDING)

    found = tidy.plan([one, other, calls, other_calls, in_lending])

    assert [[m.id for m in pair] for pair in found.maybe_same] == [[1, 2]]


def test_a_memory_in_two_workspaces_is_proposed_for_company_memory_and_not_moved():
    bakery = memory(1, "Moses prefers a phone call to email.", at="2026-11-02T09:00:00Z")
    lending = memory(2, "moses prefers a phone call to email", workspace=LENDING, at="2026-11-01T09:00:00Z")
    only_here = memory(3, "Flour comes on Mondays")
    already_known = memory(4, "The Owner signs every contract", workspace=BAKERY)
    also_known = memory(5, "The Owner signs every contract", workspace=CAFE)
    in_company = memory(6, "The owner signs every contract.", workspace=None)

    found = tidy.plan([bakery, lending, only_here, already_known, also_known, in_company])

    assert found.merges == () and found.maybe_same == ()
    assert [[m.id for m in seen] for seen in found.seen_in_workspaces] == [[2, 1]]
