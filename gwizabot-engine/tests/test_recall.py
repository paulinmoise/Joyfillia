from conftest import part

store_part, recall = part("store"), part("recall")
Memory, Workspace = store_part.Memory, store_part.Workspace


def memory(text, *, ident=1, workspace_id=1, by="keza", owner=False, at="2026-11-16T09:00:00Z"):
    return Memory(
        id=ident, text=text, layer="workspace" if workspace_id else "company", workspace_id=workspace_id,
        recorded_by=by, stated_by_owner=owner, source_kind="conversation", source_ref="", recorded_at=at, edited_at=None,
    )


def workspace(ident, name, members=(), readers=()):
    return Workspace(id=ident, name=name, member_ids=tuple(members), reader_ids=tuple(readers), memory_count=0)


NAMES = {1: "Bakery", 2: "Lending"}


def test_each_memory_is_one_line_with_where_who_and_when():
    block = recall.recall_block(
        [
            memory("Delivery is on Thursday", owner=True),
            memory("Flour comes from Musanze", by="shema", at="2026-11-12T18:30:00Z"),
            memory("The Owner wants one-page reports", workspace_id=None, by="owner", owner=True),
        ],
        NAMES,
    )

    assert block.splitlines()[1:] == [
        "- Delivery is on Thursday (Bakery, the Owner said, 2026-11-16)",
        "- Flour comes from Musanze (Bakery, shema noted, 2026-11-12)",
        "- The Owner wants one-page reports (Company memory, the Owner said, 2026-11-16)",
    ]
    assert "Brain" in block.splitlines()[0]


def test_no_memories_gives_no_block():
    assert recall.recall_block([], NAMES) == ""


def test_the_block_stops_at_a_whole_line_before_the_limit():
    many = [memory(f"Fact number {n} about the bakery ovens and their yearly servicing dates " * 2, ident=n) for n in range(30)]

    block = recall.recall_block(many, NAMES)

    assert 0 < len(block) <= recall.RECALL_MAX_CHARS
    assert block.endswith(")") and len(block.splitlines()) > 2


def test_one_very_long_memory_is_shortened_not_dropped():
    block = recall.recall_block([memory("oven " * 399)], NAMES)

    assert len(block) <= recall.RECALL_MAX_CHARS
    assert block.splitlines()[1].startswith("- oven oven") and "… (Bakery" in block


def test_a_memory_of_a_workspace_that_is_gone_still_reads_sensibly():
    assert "(a Workspace, keza noted" in recall.recall_block([memory("Left behind", workspace_id=9)], NAMES)


def test_the_briefing_names_the_agents_workspaces():
    bakery = workspace(1, "Bakery", members=("keza",))
    lending = workspace(2, "Lending", members=("mutoni",), readers=("keza",))
    farm = workspace(3, "Farm", members=("teta",))

    text = recall.briefing("keza", [bakery, lending, farm])

    assert "brain_remember" in text and "brain_search" in text
    assert "You record into Bakery" in text and "You can also read Lending" in text
    assert "Farm" not in text


def test_the_briefing_for_an_agent_with_no_workspace_points_at_company_memory():
    text = recall.briefing("default", [workspace(1, "Bakery", members=("keza",))])

    assert "You record into Company memory" in text and "Bakery" not in text


def test_the_briefing_forbids_recording_secrets():
    text = recall.briefing("keza", [])

    assert "password" in text and "key" in text and "token" in text


def test_the_tools_ask_for_what_the_provider_reads():
    assert recall.REMEMBER_TOOL["name"] == "brain_remember" and recall.SEARCH_TOOL["name"] == "brain_search"
    assert recall.REMEMBER_TOOL["parameters"]["required"] == ["text"]
    assert set(recall.REMEMBER_TOOL["parameters"]["properties"]) == {"text", "stated_by_owner", "workspace"}
    assert recall.SEARCH_TOOL["parameters"]["required"] == ["query"]
