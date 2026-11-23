"""Free's limits, held in the add-on (stage 7, phase 3a): the one module that answers "may", and the doors that ask it.

The limits are read back from the table in docs/product/free-and-pro.md, so the code cannot drift from it.
Against a real (temporary) store; the team doors reuse the team tests' real git and board.
"""

from __future__ import annotations

import re
import threading
from pathlib import Path

import pytest
from conftest import part
from test_mission_api import load_api, serve

# The team doors' own fixtures: a Workspace with a folder, git, and a task board, all temporary.
from test_team_api import WORKERS, asked, cakes, home as team_home, own_git_settings

licence = part("licence")
store_part = part("store")
books_part = part("books")

FREE_AND_PRO = Path(__file__).resolve().parents[2] / "docs" / "product" / "free-and-pro.md"

WORKSPACES_ON_FREE = "On Free, you can have 3 Workspaces. Get Pro for more."
SESSIONS_ON_FREE = "On Free, a Workspace has 5 open Sessions. Close one, or get Pro."
WORKERS_ON_FREE = "On Free, a team is a Boss with 3 workers. Start fewer, or get Pro."
AGENTS_ON_FREE = "On Free, you can have 4 Agents, the Chief of Staff included. Get Pro for more."
AGENTS_ON_PRO = "Pro has up to 100 Agents."

TODAY = "2026-11-23T00:00:00Z"


# ── the limits are the table's ───────────────────────────────────────────────


def table_row(label: str) -> tuple[str, str]:
    """A row of the Free and Pro table: its Free cell and its Pro cell."""
    for line in FREE_AND_PRO.read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) == 3 and cells[0] == label:
            return cells[1], cells[2]
    raise AssertionError(f"No row {label!r} in the Free and Pro table.")


def first_number(cell: str) -> int | None:
    found = re.search(r"\d+", cell)
    return int(found.group()) if found else None


def test_the_limits_are_those_of_the_free_and_pro_table():
    assert first_number(table_row("Workspaces")[0]) == licence.FREE.workspaces == 3
    assert first_number(table_row("Open Sessions in each Workspace")[0]) == licence.FREE.sessions == 5
    # "1 Boss with 3 workers": the number after "with".
    assert first_number(table_row("A team at work")[0].split("with")[1]) == licence.FREE.workers == 3
    free_agents, pro_agents = table_row("JoyBot Agents (the standing staff)")
    assert first_number(free_agents) == licence.FREE.agents == 4
    assert first_number(pro_agents) == licence.PRO.agents == 100
    # Everything else on Pro has no limit.
    for label in ("Workspaces", "Open Sessions in each Workspace", "A team at work"):
        assert table_row(label)[1] == "no limit"
    assert (licence.PRO.workspaces, licence.PRO.sessions, licence.PRO.workers) == (None, None, None)


# ── the module's answers ─────────────────────────────────────────────────────


@pytest.fixture
def free(tmp_path):
    store = store_part.BrainStore(tmp_path / "joybot")
    yield licence.Licence(books_part.Books(store))
    store.close()


@pytest.fixture
def pro(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    store = store_part.BrainStore(tmp_path / "joybot")
    books = books_part.Books(store)
    store_pro_token(store)
    yield licence.Licence(books)
    store.close()


@pytest.mark.parametrize(
    ("kind", "within", "at_limit", "sentence"),
    [
        ("workspaces", 2, 3, WORKSPACES_ON_FREE),
        ("sessions", 4, 5, SESSIONS_ON_FREE),
        ("agents", 3, 4, AGENTS_ON_FREE),
    ],
)
def test_on_free_one_more_is_refused_at_the_limit_with_its_sentence(free, kind, within, at_limit, sentence):
    assert free.is_pro() is False
    assert free.may(kind, within).may is True
    assert free.may(kind, within).sentence is None
    refused = free.may(kind, at_limit)
    assert (refused.may, refused.sentence) == (False, sentence)
    assert free.may(kind, at_limit + 7).may is False  # over the limit (Pro ended): still only more is refused


def test_on_free_a_team_may_start_three_workers_and_not_four(free):
    assert free.may("workers", 0, adding=3).may is True
    refused = free.may("workers", 0, adding=4)
    assert (refused.may, refused.sentence) == (False, WORKERS_ON_FREE)


def test_with_pro_there_is_no_limit_but_a_hundred_agents(pro):
    assert pro.is_pro() is True
    for kind in ("workspaces", "sessions"):
        assert pro.may(kind, 10_000).may is True
    assert pro.may("workers", 0, adding=6).may is True
    assert pro.may("agents", 99).may is True
    refused = pro.may("agents", 100)
    assert (refused.may, refused.sentence) == (False, AGENTS_ON_PRO)


@pytest.mark.parametrize("kept", [None, "", "0", "yes", "true", "1 ", "pro"])
def test_only_one_exact_value_means_pro(tmp_path, kept):
    store = store_part.BrainStore(tmp_path / "joybot")
    books = books_part.Books(store)
    if kept is not None:
        books.set_setting(licence.PRO_KEY, kept)
    assert licence.Licence(books).is_pro() is False
    store.close()


def test_a_kind_nobody_knows_is_a_mistake_not_a_yes(free):
    with pytest.raises(ValueError):
        free.may("computers", 0)
    with pytest.raises(ValueError):
        free.may("workspaces", -1)
    with pytest.raises(ValueError):
        free.may("workers", 0, adding=0)


# ── the doors /workspaces and /teams ─────────────────────────────────────────


@pytest.fixture
def data(root, monkeypatch) -> Path:
    """An empty data folder with the Chief of Staff and three more Agents hired, and no Workspace."""
    monkeypatch.setenv("HERMES_HOME", str(root))
    for agent in ("frank", "shema", "teta"):
        (root / "profiles" / agent).mkdir(parents=True)
        (root / "profiles" / agent / "config.yaml").write_text("")
    return root


@pytest.fixture
def api(data):
    return serve(load_api("licence_api_under_test"))


def in_store(root: Path, work):
    store = store_part.BrainStore(root / "joybot")
    try:
        return work(store)
    finally:
        store.close()


def make_workspaces(root: Path, how_many: int, *, pro: bool = False) -> None:
    def work(store):
        for number in range(how_many):
            store.create_workspace(f"Workspace {number}")
        if pro:
            store_pro_token(store)

    in_store(root, work)


def set_pro(root: Path, on: bool) -> None:
    in_store(root, lambda store: store_pro_token(store) if on else books_part.Books(store).set_setting(licence.TOKEN_KEY, None))


def workspace_names(api) -> list[str]:
    return [one["name"] for one in api.get("/summary", params={"today_from": TODAY}).json()["workspaces"]]


def test_the_fourth_workspace_is_refused_at_its_door_on_free_with_its_sentence(api, data):
    for name in ("One", "Two", "Three"):
        assert api.post("/workspaces", json={"name": name}).status_code == 200

    refused = api.post("/workspaces", json={"name": "Four"})

    assert (refused.status_code, refused.json()["detail"]) == (402, WORKSPACES_ON_FREE)
    assert workspace_names(api) == ["One", "Two", "Three"]


def test_with_pro_a_fourth_workspace_is_made(api, data):
    make_workspaces(data, 3, pro=True)
    assert api.post("/workspaces", json={"name": "Four"}).status_code == 200
    assert len(workspace_names(api)) == 4


def test_with_eleven_workspaces_and_pro_ended_all_eleven_open_and_a_twelfth_is_refused(api, data):
    make_workspaces(data, 11, pro=True)
    set_pro(data, False)

    assert len(workspace_names(api)) == 11  # nothing hidden, nothing deleted
    one = api.patch("/workspaces/5", json={"name": "Still mine"})  # what exists still works
    assert one.status_code == 200 and one.json()["workspace"]["name"] == "Still mine"
    refused = api.post("/workspaces", json={"name": "Twelve"})
    assert (refused.status_code, refused.json()["detail"]) == (402, WORKSPACES_ON_FREE)
    assert len(workspace_names(api)) == 11


def test_two_workspaces_made_at_once_on_free_never_pass_the_limit(api, data):
    make_workspaces(data, 2)
    answers = []

    def make(name):
        answers.append(api.post("/workspaces", json={"name": name}).status_code)

    threads = [threading.Thread(target=make, args=(f"Race {n}",)) for n in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(answers) == [200, 402, 402, 402]
    assert len(workspace_names(api)) == 3


def test_a_refused_workspace_for_another_reason_keeps_its_own_words(api, data):
    """A mistake in what was asked is still a 422 with its own sentence, not the licence's."""
    answer = api.post("/workspaces", json={"name": "Bad", "tint": 5})
    assert answer.status_code == 422


@pytest.fixture
def team_client(team_home):
    with serve(load_api("licence_team_api_under_test")) as started:
        yield started


def more_workers() -> list[dict]:
    return [*WORKERS, {"agent": "zola", "job": "The delivery page", "effort": "through"}]


def three_workers(data: Path) -> list[dict]:
    """Three workers who are Members of Workspace 1 (the Boss is teta)."""
    in_store(data, lambda store: store.set_members(1, ["frank", "shema", "teta", "zola"]))
    return more_workers()


def test_a_team_of_three_workers_starts_on_free(team_client, team_home, cakes):
    answer = team_client.post("/teams", json=asked(workers=three_workers(team_home)))
    assert answer.status_code == 200, answer.text
    assert len(answer.json()["team"]["workers"]) == 3


def test_the_second_teams_fourth_worker_is_refused_with_its_sentence_and_nothing_is_made(team_client, team_home, cakes):
    first = team_client.post("/teams", json=asked(workers=three_workers(team_home)))
    assert first.status_code == 200, first.text
    four = [*more_workers(), {"agent": "extra", "job": "One too many", "effort": "quickly"}]

    refused = team_client.post("/teams", json=asked(workers=four, session_id="second-boss"))

    assert (refused.status_code, refused.json()["detail"]) == (402, WORKERS_ON_FREE)
    assert not (cakes / ".worktrees" / "mission-2-1").exists()
    only = team_client.get("/missions", params={"today_from": TODAY}).json()["missions"]
    assert len(only) == 1


def test_with_pro_a_fourth_worker_passes_the_licence(team_client, team_home, cakes):
    """Pro lifts the limit; the engine's own rule of six workers is not Pro's to lift."""
    (team_home / "profiles" / "kito").mkdir(parents=True)
    (team_home / "profiles" / "kito" / "config.yaml").write_text("")
    in_store(team_home, lambda store: store.set_members(1, ["frank", "shema", "teta", "zola", "kito"]))
    set_pro(team_home, True)
    four = [*more_workers(), {"agent": "kito", "job": "The map page", "effort": "quickly"}]

    answer = team_client.post("/teams", json=asked(workers=four))

    assert answer.status_code == 200, answer.text
    assert len(answer.json()["team"]["workers"]) == 4


# ── the door /licence ────────────────────────────────────────────────────────


def test_licence_gives_the_counts_and_the_answers_on_free(api, data):
    make_workspaces(data, 2)

    answer = api.get("/licence").json()

    assert answer["pro"] is False
    assert answer["workspaces"] == {"used": 2, "limit": 3, "may": True, "sentence": None}
    # Three Agents in profiles and the Chief of Staff, whose folder is the data folder itself.
    assert answer["agents"] == {"used": 4, "limit": 4, "may": False, "sentence": AGENTS_ON_FREE}
    # Not asked about: no count, and no "no".
    assert answer["sessions"] == {"used": None, "limit": 5, "may": True, "sentence": None}
    assert answer["workers"] == {"used": None, "limit": 3, "may": True, "sentence": None}


def test_licence_says_no_to_the_sixth_open_session(api, data):
    one = api.get("/licence", params={"open_sessions": 5}).json()["sessions"]
    assert one == {"used": 5, "limit": 5, "may": False, "sentence": SESSIONS_ON_FREE}
    fifth = api.get("/licence", params={"open_sessions": 4}).json()["sessions"]
    assert fifth["may"] is True and fifth["sentence"] is None


def test_licence_says_no_to_a_fourth_worker(api, data):
    four = api.get("/licence", params={"workers": 4}).json()["workers"]
    assert four == {"used": 4, "limit": 3, "may": False, "sentence": WORKERS_ON_FREE}
    assert api.get("/licence", params={"workers": 3}).json()["workers"]["may"] is True


def test_licence_says_no_to_the_fifth_agent(api, data):
    (data / "profiles" / "vera").mkdir(parents=True)
    (data / "profiles" / "vera" / "config.yaml").write_text("")
    # Four exist now (the Chief of Staff and three) plus this one: five.
    assert api.get("/licence").json()["agents"] == {"used": 5, "limit": 4, "may": False, "sentence": AGENTS_ON_FREE}


def test_licence_with_pro_has_no_limit(api, data):
    make_workspaces(data, 12, pro=True)

    answer = api.get("/licence", params={"open_sessions": 40, "workers": 6}).json()

    assert answer["pro"] is True
    assert answer["workspaces"] == {"used": 12, "limit": None, "may": True, "sentence": None}
    assert answer["sessions"] == {"used": 40, "limit": None, "may": True, "sentence": None}
    assert answer["workers"] == {"used": 6, "limit": None, "may": True, "sentence": None}
    assert answer["agents"] == {"used": 4, "limit": 100, "may": True, "sentence": None}


def test_licence_with_pro_ended_counts_what_exists_and_refuses_only_more(api, data):
    make_workspaces(data, 11, pro=True)
    set_pro(data, False)

    answer = api.get("/licence").json()

    assert answer["pro"] is False
    assert answer["workspaces"] == {"used": 11, "limit": 3, "may": False, "sentence": WORKSPACES_ON_FREE}


@pytest.mark.parametrize("params", [{"open_sessions": -1}, {"open_sessions": "many"}, {"workers": 0},
                                    {"workers": 7}, {"open_sessions": 10**9}, {"workers": "3; DROP TABLE"}])
def test_licence_refuses_a_count_that_is_not_a_count(api, data, params):
    assert api.get("/licence", params=params).status_code == 422


def test_licence_changes_nothing(api, data):
    make_workspaces(data, 1)
    before = api.get("/licence").json()
    api.get("/licence", params={"open_sessions": 2, "workers": 2})
    assert api.get("/licence").json() == before
    assert workspace_names(api) == ["Workspace 0"]


def test_nothing_in_a_licence_answer_is_a_name_a_path_or_a_key(api, data):
    in_store(data, lambda store: store.create_workspace("Secret Client Plan", folder=None))
    text = api.get("/licence").text
    assert "Secret" not in text and str(data) not in text


def test_licence_takes_as_many_workers_as_the_engine_allows_in_a_team_and_no_more(api, data):
    most = part("teams").MOST_WORKERS
    assert api.get("/licence", params={"workers": most}).status_code == 200
    assert api.get("/licence", params={"workers": most + 1}).status_code == 422


def test_more_workers_than_the_engine_allows_keep_the_engines_own_words_on_free(team_client, team_home, cakes):
    seven = [{"agent": f"a{n}", "job": "Help", "effort": "hard"} for n in range(7)]
    refused = team_client.post("/teams", json=asked(workers=seven))
    assert refused.status_code == 422 and "6" in refused.json()["detail"]


# ══ Get Pro and the Pro code (stage 7, phase 3c) ══════════════════════════════
# Against the stand-in, started the way the contract's own tests start it (a free port of 127.0.0.1, an
# empty database in a temporary folder, its own signing keys made for the run). Each data folder is one
# computer: its own store, so its own random computer id. The values the app hands are set with
# `monkeypatch`; nothing here prints or keeps the process environment.

import datetime as _dt
import importlib.util as _importlib_util
import json as _json
import os as _os
import sys as _sys

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

online = part("online")
signing = part("signing")

_CONTRACT_TESTS = Path(__file__).resolve().parents[1] / "online" / "contract" / "tests"

_RUN_KEY = Ed25519PrivateKey.generate()
"""The Pro key made for this run: 3a's tests make Pro with a token it signs (ruling of 24 November 2026)."""
_RUN_KEYS_TEXT = _json.dumps({"pro": [{"id": "pro-run", "key": signing.public_key_text(_RUN_KEY)}]})


@pytest.fixture(autouse=True)
def run_keys_handed(monkeypatch):
    """The run's public Pro key, handed as the app would, for every test here (a test may hand others)."""
    monkeypatch.setenv("JOYFILLIA_PUBLIC_KEYS", _RUN_KEYS_TEXT)


def store_pro_token(store) -> None:
    """Pro on this store's computer, the only way there is: a Pro token signed with the run's key."""
    now = int(_dt.datetime.now(_dt.UTC).timestamp())
    body = {"computer_id": online.computer_id(store), "plan": "yearly", "pro_until": now + 365 * DAY,
            "renew_after": now + 7 * DAY, "code_ref": "run-code", "issued_at": now}
    ends = _dt.datetime.now(_dt.UTC) + _dt.timedelta(days=30)
    books_part.Books(store).set_setting(licence.TOKEN_KEY, signing.sign(_RUN_KEY, "pro", "pro-run", 1, ends, body))
_HANDED = ("JOYFILLIA_RELEASE", "JOYFILLIA_SERVICE_URL", "JOYFILLIA_PUBLIC_KEYS", "JOYFILLIA_APP_VERSION")
DAY = 24 * 3600


def _contract():
    name = "joyfillia_contract_conftest"
    if name not in _sys.modules:
        spec = _importlib_util.spec_from_file_location(name, _CONTRACT_TESTS / "conftest.py")
        module = _importlib_util.module_from_spec(spec)
        _sys.modules[name] = module
        spec.loader.exec_module(module)
    return _sys.modules[name]


@pytest.fixture
def standin(tmp_path, monkeypatch):
    """The stand-in, and the app's four values handed for it: non-release, its address, its keys."""
    contract = _contract()
    folder = tmp_path / "standin"
    folder.mkdir()
    proc = contract._start_standin(folder)
    try:
        service = contract.Service(contract.StandInHarness(folder))
        for name in _HANDED:
            monkeypatch.delenv(name, raising=False)
        monkeypatch.setenv("JOYFILLIA_RELEASE", "0")
        monkeypatch.setenv("JOYFILLIA_SERVICE_URL", service.url)
        monkeypatch.setenv("JOYFILLIA_PUBLIC_KEYS", (folder / "public-keys.json").read_text(encoding="utf-8"))
        monkeypatch.setenv("JOYFILLIA_APP_VERSION", "1.0.0-test.1")
        yield service
    finally:
        err = contract._stop_standin(proc)
        assert "Traceback" not in err, "the stand-in failed inside:\n" + err[-4000:]


class Computer:
    """One computer: a data folder of its own, its store, and the licence read from it. `days` moves
    this computer's clock (the stand-in's has its own, moved by `harness.advance`)."""

    def __init__(self, folder: Path):
        folder.mkdir(parents=True, exist_ok=True)
        self.folder = folder
        self.store = store_part.BrainStore(folder / "joybot")
        self.books = books_part.Books(self.store)
        self.days = 0.0

    def now(self) -> _dt.datetime:
        return _dt.datetime.now(_dt.UTC) + _dt.timedelta(days=self.days)

    def licence(self, **kw):
        return licence.Licence(self.books, home=self.folder, now=self.now, **kw)

    def token(self) -> str | None:
        return self.books.setting(licence.TOKEN_KEY)

    def close(self) -> None:
        self.store.close()


@pytest.fixture
def computers(tmp_path):
    made: list[Computer] = []

    def make(name: str) -> Computer:
        made.append(Computer(tmp_path / name))
        return made[-1]

    yield make
    for one in made:
        one.close()


def buy(standin, product: str = "pro_yearly", email: str = "buyer@example.com", event: str = "evt_pro_0001") -> str:
    """Pro paid for on the stand-in (a callback signed as the payment company would), and its code."""
    period_end = standin.harness.now() + 365 * DAY if product != "pro_lifetime" else None
    paid = standin.pay({"id": event, "type": "paid", "product": product, "email": email, "amount_cents": 9900,
                        "subscription_id": f"sub_{event}", **({"period_end": period_end} if period_end else {})})
    assert paid.status == 200, paid
    return standin.pro_code_for(email)


def later(standin, *machines: Computer, days: float) -> None:
    """Time passes for the service and for these computers alike."""
    standin.harness.advance(days * DAY)
    for machine in machines:
        machine.days += days


def payload_of(token: str) -> dict:
    middle = token.split(".")[1]
    return _json.loads(signing._unbase64(middle))


# ── a code unlocks Pro ───────────────────────────────────────────────────────


def test_a_pro_code_unlocks_pro_and_the_token_is_for_this_computer(standin, computers):
    pc = computers("one")
    assert pc.licence().is_pro() is False
    answer = pc.licence().activate(buy(standin))
    assert answer["ok"] is True and answer["pro"]["pro"] is True
    assert pc.licence().is_pro() is True
    assert pc.licence().limits() == licence.PRO
    signed = payload_of(pc.token())
    assert signed["purpose"] == "pro"
    assert signed["body"]["computer_id"] == online.computer_id(pc.store)
    state = pc.licence().pro_state()
    assert state["plan"] == "yearly" and state["sentence"] is None


def test_a_code_in_lower_case_with_spaces_still_unlocks_pro(standin, computers):
    pc = computers("one")
    code = buy(standin)
    assert pc.licence().activate(f"  {code.lower()} ")["ok"] is True


@pytest.mark.parametrize("code", ["", "JF-1234-ABCD-EFGH-IJKL", "JF-AAAA-AAAA-AAAA", "x" * 300, None, 12],
                         ids=["empty", "digits", "short", "long", "none", "number"])
def test_a_code_not_in_the_codes_shape_is_refused_before_anything_is_sent(standin, computers, monkeypatch, code):
    sent = []
    monkeypatch.setattr(online, "_exchange", lambda *a, **k: sent.append(a) or (_ for _ in ()).throw(AssertionError))
    answer = computers("one").licence().activate(code)
    assert answer["ok"] is False and answer["sentence"] == licence.NOT_A_CODE
    assert sent == []


def test_an_unknown_code_is_refused_with_the_add_ons_sentence(standin, computers):
    answer = computers("one").licence().activate("JF-AAAA-BBBB-CCCC-DDDD")
    assert answer == {"ok": False, "code": "unknown_code", "sentence": online.sentence_for("unknown_code")}


# ── a token edited by one byte is refused ────────────────────────────────────


def _edited(token: str) -> str:
    key_id, payload, signature = token.split(".")
    raw = bytearray(signing._unbase64(payload))
    at = raw.index(b'"plan":"') + len(b'"plan":"')
    raw[at] = ord("x") if raw[at] != ord("x") else ord("y")
    return f"{key_id}.{signing._base64(bytes(raw))}.{signature}"


def test_a_token_edited_by_one_byte_is_refused(standin, computers):
    pc = computers("one")
    pc.licence().activate(buy(standin))
    pc.books.set_setting(licence.TOKEN_KEY, _edited(pc.token()))
    assert pc.licence().is_pro() is False
    assert "changed after it was signed" in pc.licence().pro_state()["sentence"]


def test_a_token_from_the_service_edited_by_one_byte_is_refused_and_nothing_is_kept(standin, computers, monkeypatch):
    pc = computers("one")
    code = buy(standin)
    real = online.Client.pro_activate

    def edited(self, *a, **k):
        answer = real(self, *a, **k)
        return {**answer, "pro_token": _edited(answer["pro_token"])}

    monkeypatch.setattr(online.Client, "pro_activate", edited)
    answer = pc.licence().activate(code)
    assert answer["ok"] is False and "changed after it was signed" in answer["sentence"]
    assert pc.token() is None and pc.licence().is_pro() is False
    assert pc.store.read("SELECT serial FROM signed_serials WHERE purpose = 'pro'") == []


def test_a_token_signed_for_another_computer_is_not_pro_here(standin, computers):
    one, two = computers("one"), computers("two")
    one.licence().activate(buy(standin))
    two.books.set_setting(licence.TOKEN_KEY, one.token())
    assert two.licence().is_pro() is False
    assert two.licence().pro_state()["sentence"] == licence.NOT_THIS_COMPUTER


def test_an_answer_that_is_not_a_signed_token_is_refused(standin, computers, monkeypatch):
    pc = computers("one")
    code = buy(standin)
    for odd in ({}, {"pro_token": 7}, {"pro_token": ["a"]}, {"pro_token": "not.a.token"}):
        monkeypatch.setattr(online.Client, "pro_activate", lambda self, *a, _odd=odd, **k: _odd)
        answer = pc.licence().activate(code)
        assert answer["ok"] is False and pc.token() is None


# ── what the token says, read in full ────────────────────────────────────────


@pytest.fixture
def own_keys(monkeypatch, computers):
    """Keys made here, handed as the app would, so a test can sign a Pro token of any shape."""
    private = Ed25519PrivateKey.generate()
    monkeypatch.setenv("JOYFILLIA_PUBLIC_KEYS", _json.dumps({"pro": [{"id": "pro-test", "key": signing.public_key_text(private)}]}))
    pc = computers("own")

    def sign(body: dict, *, serial: int = 1, days: int = 30) -> str:
        ends = _dt.datetime.now(_dt.UTC) + _dt.timedelta(days=days)
        return signing.sign(private, "pro", "pro-test", serial, ends, body)

    return pc, sign


def _body(pc, **change) -> dict:
    now = int(_dt.datetime.now(_dt.UTC).timestamp())
    body = {"computer_id": online.computer_id(pc.store), "plan": "monthly", "pro_until": now + 20 * DAY,
            "renew_after": now + 7 * DAY, "code_ref": "abc123", "issued_at": now}
    body.update(change)
    return {k: v for k, v in body.items() if v is not ...}


@pytest.mark.parametrize("change", [
    {"extra": 1}, {"plan": "forever"}, {"plan": None}, {"computer_id": ...}, {"issued_at": "today"},
    {"renew_after": True}, {"pro_until": "never"}, {"code_ref": 5},
], ids=["extra", "plan", "no-plan", "no-id", "issued", "renew", "until", "ref"])
def test_a_signed_token_that_cannot_be_fully_read_is_not_pro(own_keys, change):
    pc, sign = own_keys
    pc.books.set_setting(licence.TOKEN_KEY, sign(_body(pc, **change)))
    assert pc.licence().is_pro() is False


def test_a_signed_token_read_in_full_is_pro_and_a_lifetime_one_too(own_keys):
    pc, sign = own_keys
    pc.books.set_setting(licence.TOKEN_KEY, sign(_body(pc)))
    assert pc.licence().is_pro() is True
    pc.books.set_setting(licence.TOKEN_KEY, sign(_body(pc, plan="lifetime", pro_until=None), serial=2))
    assert pc.licence().is_pro() is True


def test_an_old_setting_that_says_pro_is_not_pro_without_a_token(computers):
    pc = computers("one")
    pc.books.set_setting(licence.PRO_KEY, "1")
    assert pc.licence().is_pro() is False


def test_reading_pro_remembers_the_time_at_most_once_an_hour(own_keys, monkeypatch):
    pc, sign = own_keys
    pc.books.set_setting(licence.TOKEN_KEY, sign(_body(pc)))
    noted = []
    real = signing.commit
    monkeypatch.setattr(signing, "commit", lambda *a, **k: noted.append(1) or real(*a, **k))
    assert pc.licence().is_pro() is True
    pc.days = 30 / (24 * 60)  # half an hour later
    assert pc.licence().is_pro() is True
    assert noted == [1]
    pc.days = 2 / 24  # two hours after the first read
    assert pc.licence().is_pro() is True
    assert noted == [1, 1]


# ── renewal every 7 days, 30 days without a connection ───────────────────────


def test_renewal_asks_the_service_only_once_7_days_have_passed(standin, computers, monkeypatch):
    pc = computers("one")
    pc.licence().activate(buy(standin))
    first = pc.token()
    asked = []
    real = online.Client.pro_renew
    monkeypatch.setattr(online.Client, "pro_renew", lambda self, *a, **k: asked.append(1) or real(self, *a, **k))
    later(standin, pc, days=6)
    assert pc.licence().renew()["pro"] is True and asked == [] and pc.token() == first
    later(standin, pc, days=1.1)
    assert pc.licence().renew()["pro"] is True and asked == [1]
    assert pc.token() != first and payload_of(pc.token())["serial"] > payload_of(first)["serial"]


def test_a_token_31_days_old_falls_back_to_free_with_nothing_lost(standin, computers):
    pc = computers("one")
    pc.licence().activate(buy(standin))
    for number in range(5):
        pc.store.create_workspace(f"Workspace {number}")
    pc.days = 31  # no connection for 31 days: the service is never asked
    assert pc.licence().is_pro() is False
    assert pc.licence().pro_state()["sentence"] == licence.OFFLINE_TOO_LONG
    assert len(pc.store.workspaces()) == 5  # nothing is taken away
    assert pc.licence().may(licence.WORKSPACES, 5).may is False  # only more is refused
    assert pc.token() is not None  # kept, so Pro comes back once the computer connects again
    standin.harness.advance(31 * DAY)
    assert pc.licence().renew()["pro"] is True
    assert pc.licence().is_pro() is True


def test_a_renewed_token_that_cannot_be_saved_leaves_the_old_one_working(standin, computers, monkeypatch):
    pc = computers("one")
    pc.licence().activate(buy(standin))
    first = pc.token()
    later(standin, pc, days=8)

    def broken(db, token):
        raise OSError("the disk is full")

    with monkeypatch.context() as patched:
        patched.setattr(licence, "_keep_token", broken)
        answer = pc.licence().renew()
    assert pc.token() == first
    assert answer["pro"] is True and pc.licence().is_pro() is True


def test_a_service_that_does_not_answer_keeps_pro_until_the_token_ends(standin, computers, monkeypatch):
    pc = computers("one")
    pc.licence().activate(buy(standin))
    later(standin, pc, days=8)
    monkeypatch.setenv("JOYFILLIA_SERVICE_URL", "http://127.0.0.1:9")
    answer = pc.licence().renew()
    assert answer["pro"] is True and answer["sentence"] is None
    assert pc.licence().is_pro() is True


def test_a_failed_renewal_is_not_tried_again_within_the_hour(standin, computers, monkeypatch):
    pc = computers("one")
    pc.licence().activate(buy(standin))
    later(standin, pc, days=8)
    asked = []

    def down(self, *a, **k):
        asked.append(1)
        raise online.Problem("unreachable", online.UNREACHABLE)

    monkeypatch.setattr(online.Client, "pro_renew", down)
    pc.licence().renew()
    pc.licence().renew()
    assert asked == [1]
    pc.licence().renew(force=True)
    assert asked == [1, 1]


def test_an_answer_with_a_reason_nobody_knows_takes_nothing_away(standin, computers, monkeypatch):
    pc = computers("one")
    pc.licence().activate(buy(standin))
    later(standin, pc, days=8)
    monkeypatch.setattr(online.Client, "pro_renew", lambda self, *a, **k: {"pro": False, "reason": "because", "message": "<b>hi</b>"})
    pc.licence().renew()
    assert pc.licence().is_pro() is True and pc.books.setting(licence.LOST_KEY) is None


# ── two computers, a third moves Pro, at most once in 7 days ─────────────────


def test_a_third_computer_moves_pro_and_the_one_that_lost_it_reads_why(standin, computers):
    one, two, three = computers("one"), computers("two"), computers("three")
    code = buy(standin)
    assert one.licence().activate(code)["ok"] is True
    later(standin, one, two, three, days=1)
    assert two.licence().activate(code)["ok"] is True

    asked = three.licence().activate(code)
    assert asked["ok"] is False and asked["code"] == "two_computers"
    assert len(asked["computers"]) == 2 and asked["sentence"] == online.sentence_for("two_computers")
    assert three.licence().is_pro() is False

    moved = three.licence().activate(code, move=True)
    assert moved["ok"] is True and three.licence().is_pro() is True

    later(standin, one, two, three, days=8)  # the next renewal of the computer seen least lately
    one.licence().renew()
    # The service's "not Pro any more" is not signed: the token holds to its own end, and says why.
    assert one.licence().is_pro() is True
    assert one.licence().pro_state()["sentence"].startswith(licence.LOST_SOON["moved"])
    assert two.licence().renew()["pro"] is True
    one.days = 31  # past the end of the token signed on day 0
    assert one.licence().is_pro() is False
    assert one.licence().pro_state()["sentence"] == licence.LOST["moved"]


def test_a_second_move_inside_7_days_is_refused(standin, computers):
    one, two, three = computers("one"), computers("two"), computers("three")
    code = buy(standin)
    one.licence().activate(code)
    two.licence().activate(code)
    assert three.licence().activate(code, move=True)["ok"] is True
    later(standin, one, two, three, days=2)
    again = one.licence().activate(code, move=True)
    assert again["ok"] is False and again["code"] == "move_too_soon"
    assert again["sentence"].startswith("Pro was moved less than 7 days ago, so it can move again on ")
    later(standin, one, two, three, days=6)
    assert one.licence().activate(code, move=True)["ok"] is True


def test_remove_takes_pro_off_this_computer_and_frees_its_place(standin, computers):
    one, two, three = computers("one"), computers("two"), computers("three")
    code = buy(standin)
    one.licence().activate(code)
    two.licence().activate(code)
    assert two.licence().remove()["ok"] is True
    assert two.licence().is_pro() is False and two.token() is None
    assert two.licence().pro_state()["sentence"] is None  # removed by hand here: nothing to explain
    assert three.licence().activate(code)["ok"] is True  # a free place, no move


def test_a_renewed_code_ends_the_old_one_and_its_computers_read_why(standin, computers):
    pc = computers("one")
    pc.licence().activate(buy(standin))
    account = standin.sign_in("buyer@example.com")
    old = standin.pro_code_for("buyer@example.com")
    assert standin.call("POST", "/v1/pro/replace-code", {"code": old}, token=account).status == 200
    later(standin, pc, days=8)
    pc.licence().renew()
    assert pc.licence().is_pro() is True  # to the token's own end
    assert pc.licence().pro_state()["sentence"].startswith(licence.LOST_SOON["replaced"])
    pc.days = 31
    assert pc.licence().is_pro() is False
    assert pc.licence().pro_state()["sentence"] == licence.LOST["replaced"]
    pc.days = 8
    # The new code from the purchase email brings Pro back, and the reason is gone.
    assert pc.licence().activate(standin.pro_code_for("buyer@example.com"))["ok"] is True
    assert pc.licence().pro_state()["sentence"] is None


def test_nothing_the_service_says_in_words_reaches_the_screen(standin, computers):
    one, two, three = computers("one"), computers("two"), computers("three")
    code = buy(standin)
    one.licence().activate(code)
    two.licence().activate(code)
    three.licence().activate(code, move=True)
    later(standin, one, days=8)
    one.licence().renew()
    text = _json.dumps(one.licence().pro_state())
    assert "Pro was moved to another computer." not in text  # the stand-in's own message


# ── the doors ────────────────────────────────────────────────────────────────


@pytest.fixture
def pro_api(standin, root, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(root))
    return serve(load_api("licence_pro_api_under_test"))


def test_the_doors_unlock_pro_with_a_code_and_licence_says_pro(pro_api, standin, root):
    assert pro_api.get("/licence/pro").json()["pro"] is False
    answer = pro_api.post("/licence/pro/activate", json={"code": buy(standin)}).json()
    assert answer["ok"] is True
    assert pro_api.get("/licence").json()["pro"] is True
    state = pro_api.get("/licence/pro").json()
    assert state["pro"] is True and state["plan"] == "yearly"
    assert set(state) == {"pro", "plan", "until", "offline_until", "sentence", "buy_url", "test_service", "title"}
    assert state["offline_until"] > state["until"] - 366 * DAY  # about 30 days from now


def test_the_pro_door_never_shows_the_token_or_the_computer_id(pro_api, standin, root):
    pro_api.post("/licence/pro/activate", json={"code": buy(standin)})
    text = pro_api.get("/licence/pro").text + pro_api.post("/licence/pro/renew").text
    token = in_store(root, lambda store: books_part.Books(store).setting(licence.TOKEN_KEY))
    me = in_store(root, online.computer_id)
    assert token.split(".")[2] not in text and me not in text


def test_buy_on_the_website_is_the_handed_service_address_only(pro_api, standin):
    assert pro_api.get("/licence/pro").json()["buy_url"] == f"{standin.url}/pro"


def test_with_the_service_off_there_is_no_address_to_buy_at(pro_api, standin, monkeypatch):
    monkeypatch.setenv("JOYFILLIA_RELEASE", "1")  # a release never reaches this computer's address
    state = pro_api.get("/licence/pro").json()
    assert state["buy_url"] is None


@pytest.mark.parametrize("payload", [{}, {"code": 5}, {"code": "JF-AAAA-BBBB-CCCC-DDDD", "move": "yes"},
                                     {"code": "JF-AAAA-BBBB-CCCC-DDDD", "extra": 1}],
                         ids=["empty", "number", "move", "extra"])
def test_the_activate_door_refuses_a_body_it_cannot_read(pro_api, payload):
    assert pro_api.post("/licence/pro/activate", json=payload).status_code == 422


def test_the_remove_door_takes_no_other_computer(pro_api):
    assert pro_api.post("/licence/pro/remove", json={"computer_id": "someone-elses-0001"}).status_code == 422


def test_a_token_saved_then_refused_while_remembered_gives_the_old_one_back(standin, computers, monkeypatch):
    pc = computers("one")
    pc.licence().activate(buy(standin))
    first = pc.token()
    later(standin, pc, days=8)

    def newer_seen(*a, **k):
        raise signing.Refused("serial", "A newer Pro token has already been seen, so this older one is not trusted.")

    with monkeypatch.context() as patched:
        patched.setattr(signing, "commit", newer_seen)
        pc.licence().renew()
    assert pc.token() == first and pc.licence().is_pro() is True


def test_get_pro_is_titled_by_the_limit_that_was_met_and_by_nothing_else(pro_api):
    title = lambda why: pro_api.get("/licence/pro", params={"why": why}).json()["title"]
    assert title(WORKSPACES_ON_FREE) == "You've reached Free's limit of 3 Workspaces"
    assert title(SESSIONS_ON_FREE) == "You've reached Free's limit of 5 open Sessions in a Workspace"
    assert title(WORKERS_ON_FREE) == "You've reached Free's limit of a Boss with 3 workers"
    assert title(AGENTS_ON_FREE) == "You've reached Free's limit of 4 Agents"
    assert title("<img src=x onerror=alert(1)>") is None
    assert pro_api.get("/licence/pro").json()["title"] is None
    assert pro_api.get("/licence/pro", params={"why": "x" * 301}).status_code == 422


def test_each_title_names_the_number_of_its_limit():
    for (kind, who), title in licence._TITLES.items():
        assert str(getattr(licence.FREE if who == "free" else licence.PRO, kind)) in title


def test_writing_the_old_setting_licence_pro_gives_free_at_the_doors(api, data):
    in_store(data, lambda store: books_part.Books(store).set_setting(licence.PRO_KEY, "1"))
    assert api.get("/licence").json()["pro"] is False
    for name in ("One", "Two", "Three"):
        assert api.post("/workspaces", json={"name": name}).status_code == 200
    assert api.post("/workspaces", json={"name": "Four"}).status_code == 402



# ── send-back 1 after review 105 ─────────────────────────────────────────────


def test_a_clock_held_back_more_than_a_day_after_pro_was_read_is_not_pro(standin, computers):
    pc = computers("one")
    pc.licence().activate(buy(standin))
    pc.days = 29.5
    assert pc.licence().is_pro() is True  # read on day 29.5: that time is remembered
    pc.days = 31
    assert pc.licence().is_pro() is False  # ended without a connection
    pc.days = 28  # the clock set back to keep Pro
    assert pc.licence().is_pro() is False
    assert "clock" in pc.licence().pro_state()["sentence"]


def test_renewal_remembers_the_time_too(standin, computers):
    pc = computers("one")
    pc.licence().activate(buy(standin))
    later(standin, pc, days=8)
    assert pc.licence().renew()["pro"] is True
    pc.days = 6
    assert pc.licence().is_pro() is False


def _serial(machine: Computer):
    return machine.store.read("SELECT serial FROM signed_serials WHERE purpose = 'pro'")


def test_another_computers_newer_token_from_activate_or_renew_is_refused_and_nothing_is_kept(standin, computers, monkeypatch):
    one, two = computers("one"), computers("two")
    code = buy(standin)
    one.licence().activate(code)
    good, mark = one.token(), _serial(one)
    two.licence().activate(code)
    theirs = two.token()
    assert payload_of(theirs)["serial"] > payload_of(good)["serial"]

    with monkeypatch.context() as patched:
        patched.setattr(online.Client, "pro_activate", lambda self, *a, **k: {"pro_token": theirs})
        answer = one.licence().activate(code)
    assert answer["ok"] is False and answer["sentence"] == licence.NOT_THIS_COMPUTER
    assert one.token() == good and _serial(one) == mark and one.licence().is_pro() is True

    later(standin, one, days=8)
    with monkeypatch.context() as patched:
        patched.setattr(online.Client, "pro_renew", lambda self, *a, **k: {"pro": True, "pro_token": theirs})
        one.licence().renew(force=True)
    assert one.token() == good and _serial(one) == mark and one.licence().is_pro() is True


def test_an_unsigned_not_pro_answer_keeps_a_token_valid_by_its_own_end(standin, computers, monkeypatch):
    pc = computers("one")
    pc.licence().activate(buy(standin))
    later(standin, pc, days=8)
    monkeypatch.setattr(online.Client, "pro_renew", lambda self, *a, **k: {"pro": False, "reason": "removed", "message": "x"})
    pc.licence().renew()
    assert pc.token() is not None and pc.licence().is_pro() is True
    state = pc.licence().pro_state()
    assert state["sentence"].startswith(licence.LOST_SOON["removed"]) and "x" not in state["sentence"].split()
    pc.days = 31
    assert pc.licence().is_pro() is False
    assert pc.licence().pro_state()["sentence"] == licence.LOST["removed"]


@pytest.mark.skipif(_os.name != "nt", reason="Windows integrity levels: a caller's level is read only on Windows")
@pytest.mark.parametrize(("method", "path"), [("get", "/licence/pro"), ("post", "/licence/pro/activate"),
                                              ("post", "/licence/pro/renew"), ("post", "/licence/pro/remove")],
                         ids=["pro", "activate", "renew", "remove"])
def test_a_caller_at_low_is_refused_at_the_pro_doors(root, monkeypatch, method, path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    monkeypatch.setenv("HERMES_HOME", str(root))
    api = load_api("licence_low_api_under_test")
    monkeypatch.setattr(api._part("low"), "caller_level", lambda client, server: 0x1000)
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    caller = TestClient(app, client=("127.0.0.1", 50123))
    body = {"json": {"code": "JF-AAAA-BBBB-CCCC-DDDD"}} if path.endswith("activate") else {}
    answer = getattr(caller, method)(f"/api/plugins/joybot{path}", **body)
    assert answer.status_code == 403
    assert answer.json()["detail"] == api.ONLY_FROM_THE_APP
