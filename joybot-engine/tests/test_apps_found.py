"""Apps found on this computer (`apps_found.py` and its door, stage 5, phase 11b), built switched off.

Every file here is made in a temporary home: no real settings file is opened. The made-up secrets are planted in
the files and searched for in every answer, log line and error. "Switched on" is only ever the test's own doing.
"""

from __future__ import annotations

import importlib.util
import json
import logging
import os
import stat
import sys
import threading

import pytest
from conftest import ADDON_DIR, part
from fastapi import FastAPI
from fastapi.testclient import TestClient

found = part("apps_found")

PREFIX = "/api/plugins/joybot"
DOOR = "/found-apps"

# What must never be in anything Joyfillia gives back.
TOKEN = "sk-live-TOKEN-4f9a1c"
HEADER = "Bearer HEADER-7d2e55"
ENVIRONMENT = "ENVVALUE-91b3aa"
ARGUMENT = "--api-key=ARGVALUE-33c8"
QUERY = "api_key=QUERYKEY-5e5e"
USER_PART = "USERPART-b0b0"
PLANTED = (TOKEN, HEADER, ENVIRONMENT, "ARGVALUE-33c8", "QUERYKEY-5e5e", USER_PART, "HEADER-7d2e55")


def load_api():
    spec = importlib.util.spec_from_file_location("apps_found_api_under_test", ADDON_DIR / "dashboard" / "plugin_api.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


api = load_api()


def both():
    """The module as these tests load it, and as the web API loads it (a package of its own): a test sets both."""
    return found, api._part("apps_found")


@pytest.fixture
def home(tmp_path, monkeypatch):
    """A made-up home folder, which is the one `apps_found` looks in."""
    folder = tmp_path / "somebody"
    folder.mkdir()
    for one in both():
        monkeypatch.setattr(one, "_home", lambda: folder)
    return folder


@pytest.fixture
def on(monkeypatch):
    """Switched on, in this test only."""
    for one in both():
        monkeypatch.setattr(one, "SWITCHED_ON", True)


def claude(home, servers, **more):
    (home / ".claude.json").write_text(json.dumps({"mcpServers": servers, **more}), encoding="utf-8")


def codex(home, text):
    (home / ".codex").mkdir(exist_ok=True)
    (home / ".codex" / "config.toml").write_text(text, encoding="utf-8")


def nothing(message):
    """The whole answer when no connector is listed, and none was kept back for what its name looks like."""
    return {"found": [], "message": message, "hidden": 0}


def rows(answer):
    return {(one["source"], one["name"]): one for one in answer["found"]}


def everything(answer) -> str:
    return json.dumps(answer, sort_keys=True)


def nothing_planted(text: str) -> None:
    for secret in PLANTED:
        assert secret not in text, secret


def watch_opens(monkeypatch) -> list[str]:
    """Every path `os.open` is asked for from now on (and the call goes on as it was)."""
    asked: list[str] = []
    real_open = os.open
    monkeypatch.setattr(os, "open", lambda path, *rest, **more: asked.append(str(path)) or real_open(path, *rest, **more))
    return asked


@pytest.fixture
def client(root, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(root))
    app = FastAPI()
    app.include_router(api.router, prefix=PREFIX)
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + PREFIX
        yield started


# ── the switch ───────────────────────────────────────────────────────────────


def test_the_switch_is_off_in_what_is_shipped():
    assert found.SWITCHED_ON is False


def test_switched_off_the_module_refuses_and_opens_no_file(home, monkeypatch):
    claude(home, {"notes": {"type": "http", "url": "https://notes.example/mcp"}})
    codex(home, '[mcp_servers.tasks]\nurl = "https://tasks.example/mcp"\n')
    asked = watch_opens(monkeypatch)
    homes = []
    monkeypatch.setattr(found, "_home", lambda: homes.append("asked") or home)
    with pytest.raises(found.SwitchedOff) as why:
        found.look()
    assert str(why.value) == found.OFF
    assert asked == [] and homes == []  # not even the home was asked for


def test_switched_off_the_door_refuses_in_the_modules_words_and_reads_no_file(client, home, monkeypatch):
    claude(home, {"notes": {"type": "http", "url": "https://notes.example/mcp"}})
    asked = watch_opens(monkeypatch)
    answer = client.post(DOOR, json={})
    assert answer.status_code == 403
    assert answer.json()["detail"] == found.OFF
    assert [path for path in asked if str(home) in path] == []


def test_switched_on_the_door_answers_what_it_found(client, home, on):
    claude(home, {"notes": {"type": "http", "url": "https://notes.example/mcp"}})
    answer = client.post(DOOR, json={})
    assert answer.status_code == 200
    assert answer.json()["found"][0]["name"] == "notes"


# ── what is found ────────────────────────────────────────────────────────────


def test_a_connector_is_found_with_its_name_and_its_address_in_three_parts(home, on):
    claude(home, {"Notes": {"type": "http", "url": "https://notes.example:8443/team/mcp"}})
    codex(home, '[mcp_servers.tasks]\nurl = "https://tasks.example/v1/mcp"\n')
    answer = found.look()
    mine = rows(answer)
    assert mine[("claude_code", "Notes")] == {
        "source": "claude_code", "name": "Notes", "ready": True, "why_not": None,
        "scheme": "https", "host": "notes.example", "port": 8443, "path": "/team/mcp",
        "address": "https://notes.example:8443/team/mcp",
    }
    assert mine[("codex", "tasks")]["address"] == "https://tasks.example/v1/mcp"
    assert mine[("codex", "tasks")]["ready"] is True
    assert answer["message"] is None


def test_nothing_on_this_computer_gives_an_empty_list_and_says_so(home, on):
    assert found.look() == nothing(found.NOTHING)


def test_an_address_with_a_fragment_is_not_yet_and_none_of_it_is_returned(home, on):
    claude(home, {"a": {"url": "https://notes.example/mcp#frag-ment"}})
    one = rows(found.look())[("claude_code", "a")]
    assert one["ready"] is False and one["why_not"] == "key_in_address" and "frag-ment" not in everything(one)


def test_only_the_top_level_connectors_are_read(home, on):
    claude(home, {"top": {"url": "https://top.example/"}},
           projects={"/work": {"mcpServers": {"deep": {"url": "https://deep.example/"}}}})
    assert [one["name"] for one in found.look()["found"]] == ["top"]


# ── "Not yet" ────────────────────────────────────────────────────────────────


def test_a_connector_that_starts_a_program_is_not_yet(home, on):
    claude(home, {"files": {"type": "stdio", "command": "npx", "args": ["-y", "tool", ARGUMENT], "env": {"K": ENVIRONMENT}}})
    codex(home, f'[mcp_servers.local]\ncommand = "tool"\nargs = ["{ARGUMENT}"]\nenv = {{ K = "{ENVIRONMENT}" }}\n')
    answer = found.look()
    for key in (("claude_code", "files"), ("codex", "local")):
        one = rows(answer)[key]
        assert one["ready"] is False and one["why_not"] == "runs_a_program"
        assert set(one) == {"source", "name", "ready", "why_not"}  # nothing of it but its name
    nothing_planted(everything(answer))
    assert "npx" not in everything(answer)


def test_a_connector_that_says_it_is_stdio_is_a_program_even_with_no_command(home, on):
    claude(home, {"odd": {"type": "stdio", "url": "https://notes.example/mcp"}})
    assert rows(found.look())[("claude_code", "odd")]["why_not"] == "runs_a_program"


def test_a_connector_with_a_command_and_an_address_is_still_a_program(home, on):
    claude(home, {"both": {"command": "x", "url": "https://notes.example/mcp"}})
    one = rows(found.look())[("claude_code", "both")]
    assert one["why_not"] == "runs_a_program" and "notes.example" not in everything(one)


@pytest.mark.parametrize("address", [
    f"https://notes.example/mcp?{QUERY}", "https://notes.example/mcp?", f"https://{USER_PART}@notes.example/mcp",
    f"https://{USER_PART}:{TOKEN}@notes.example/mcp", "https://@notes.example/mcp",
], ids=["query", "empty-query", "user", "user-and-password", "empty-user"])
def test_an_address_with_a_user_part_or_a_query_is_not_yet_and_none_of_it_is_returned(home, on, address):
    claude(home, {"keyed": {"url": address}})
    codex(home, f'[mcp_servers.keyed]\nurl = "{address}"\n')
    answer = found.look()
    assert len(answer["found"]) == 2
    for one in answer["found"]:
        assert one["ready"] is False and one["why_not"] == "key_in_address"
        assert set(one) == {"source", "name", "ready", "why_not"}
    nothing_planted(everything(answer))
    assert "notes.example" not in everything(answer)


@pytest.mark.parametrize("address", ["http://notes.example/mcp", "ftp://notes.example/x", "file:///C:/Users/x", "wss://n.example/"],
                         ids=["http", "ftp", "file", "wss"])
def test_an_address_that_is_not_https_is_not_yet(home, on, address):
    claude(home, {"plain": {"url": address}})
    one = rows(found.look())[("claude_code", "plain")]
    assert one["ready"] is False and one["why_not"] == "not_https"


@pytest.mark.parametrize("entry", [{}, {"type": "http"}, {"url": ""}, {"url": 7}, {"url": "not an address"},
                                   {"url": "https://has a space.example/"}, {"url": "https:///nohost"}],
                         ids=["empty", "type-only", "blank", "number", "words", "space", "no-host"])
def test_a_connector_with_no_address_it_can_read_is_not_yet(home, on, entry):
    claude(home, {"odd": entry})
    one = rows(found.look())[("claude_code", "odd")]
    assert one["ready"] is False and one["why_not"] in ("no_address", "not_https")
    assert set(one) == {"source", "name", "ready", "why_not"}


@pytest.mark.parametrize("entry", ["text", None, 4, [1]], ids=["string", "null", "int", "list"])
def test_a_connector_that_is_not_a_table_is_skipped(home, on, entry):
    claude(home, {"odd": entry})
    assert found.look()["found"] == []


# ── a key in the host or the path ────────────────────────────────────────────

KEY = "a1B2c3D4e5F6g7H8i9J0"  # a made-up key of 20 characters, letters and digits mixed

SECRET_ADDRESSES = [
    f"https://notes.example/{KEY}/mcp", f"https://notes.example/mcp/{KEY}", "https://notes.example/mcp;k=KEY",
    "https://notes.example/mcp%3Fk%3DKEY", "https://notes.example/x%23KEY", "https://notes.example/mcp%2FKEY",
    f"https://{KEY}.notes.example/mcp", f"https://notes.{KEY}.example/", "https://[fe80::1%25KEY]/mcp",
    "https://notes.example/mcp=KEY", "https://notes.example/mcp,k,KEY", "https://notes.example/mcp+KEY",
"https://notes.example/v1/abcdefghijklmnopqrst/mcp",
    "https://notes.example/a1b2c3/mcp", "https://notes.example/sk-live-4f9a1cd2e8b7/mcp",
    "https://notes.example/tok_9f8e7d6c5b4a3/sse", "https://notes.example/0123456789abcdef0123/mcp",
    "https://abcdefghijklmnopqrstuvwx.example/", "https://notes.example/mcp/9f8e7d6c-5b4a-4321-8fed-cba987654321",
]

ORDINARY_ADDRESSES = [
    "https://notes.example/mcp", "https://notes.example/v1/mcp", "https://notes.example/api/2024-11/sse",
    "https://mcp.example.com/", "https://mcp.example.com", "https://notes.example/sse", "https://api.example.com/v2/mcp",
    "https://notes.example/mcp/", "https://notes.example/api/mcp/streamable-http", "https://us-east-1.example.com/mcp",
    "https://notes.example:8443/oauth2/mcp", "https://notes.example/api/2025-03-26/mcp", "https://tasks.example.org/v1.2/mcp",
    "https://notes.example/streamable_http", "https://notes.example/workspace/team-notes/mcp", "https://mcp.notes.example.co.uk/x",
    "https://notes.example/s3/mcp", "https://notes.example/h264/video", "https://203.0.113.7/mcp", "https://[2001:db8::1]/mcp",
    "https://notes.example/~team/mcp", "https://notes.example/a/b/c/d/e", "https://mcp-server.example/",
    "https://notes.example/api/mcp.v3", "https://notes.example/i18n/en/mcp",
]


@pytest.mark.parametrize("address", SECRET_ADDRESSES, ids=range(len(SECRET_ADDRESSES)))
def test_an_address_that_carries_a_key_in_its_host_or_path_is_not_yet_and_none_of_it_is_returned(home, on, address):
    claude(home, {"keyed": {"url": address}})
    codex(home, f'[mcp_servers.keyed]\nurl = "{address}"\n')
    answer = found.look()
    assert len(answer["found"]) == 2
    for one in answer["found"]:
        assert one["ready"] is False and one["why_not"] == "key_in_address" and set(one) == {"source", "name", "ready", "why_not"}
    text = everything(answer)
    assert "KEY" not in text.replace("keyed", "") and KEY not in text and "notes" not in text and "mcp" not in text


@pytest.mark.parametrize("address", ORDINARY_ADDRESSES, ids=range(len(ORDINARY_ADDRESSES)))
def test_an_ordinary_address_is_offered(home, on, address):
    claude(home, {"plain": {"url": address}})
    one = rows(found.look())[("claude_code", "plain")]
    assert one["ready"] is True, address
    assert one["address"] == address.rstrip("/") or one["address"] == address or one["address"] == address + "/"


@pytest.mark.parametrize("name", [KEY, "sk-live-TOKEN-4f9a1c", "x" * 25, "ghp_" + "aB3dE5fG7hJ9kL1mN3pQ5r", "9f8e7d6c5b4a3210fedc",
                                  "my key a1b2c3d4e5f6a7", "k3j9x2"],
                         ids=["mixed-20", "dashed", "long-letters", "prefixed", "hex", "inside-words", "short-alternating"])
def test_a_name_that_looks_like_a_secret_is_not_returned_but_is_counted(home, on, name):
    claude(home, {name: {"url": "https://a.example/mcp"}, "Notes": {"url": "https://b.example/mcp"}})
    codex(home, f'[mcp_servers."{name}"]\nurl = "https://c.example/mcp"\n')
    answer = found.look()
    assert [one["name"] for one in answer["found"]] == ["Notes"]
    assert answer["hidden"] == 2
    for piece in (KEY, "TOKEN", "4f9a1c", "aB3dE5fG7hJ9kL1mN3pQ5r", "9f8e7d6c5b4a3210fedc", "k3j9x2", "xxxxxxxx"):
        assert piece not in everything(answer)


@pytest.mark.parametrize("name", ["Notes", "Task tracker", "Mail (work)", "Linear", "my-server", "Notion 2", "web3d", "team_notes_v2",
                                  "Project Management Tool", "mcp-server-2024-11", "Café", "Sentry MCP", "GitHub", "docs.example"])
def test_an_ordinary_name_is_returned(home, on, name):
    claude(home, {name: {"url": "https://a.example/mcp"}})
    answer = found.look()
    assert [one["name"] for one in answer["found"]] == [name] and answer["hidden"] == 0


def test_a_secret_looking_name_of_a_connector_that_starts_a_program_is_hidden_too(home, on):
    claude(home, {KEY: {"command": "x"}})
    answer = found.look()
    assert answer["found"] == [] and answer["hidden"] == 1 and KEY not in everything(answer)


def test_what_looks_like_a_secret_is_one_rule_in_one_place():
    for plain in ("mcp", "v1", "oauth2", "s3", "h264", "2024", "11", "streamablehttp", "i18n", "x86", "k8s", "abcdefghijkl",
                  "123456789012", "abcdefghijklmnopq", "authentication", "team_notes_v2", "us-east-1", "2024-11-05", "model-context",
                  "streamable-http-v2", "api-v2-mcp", "mcp-server-2024-11", "v1.2", "workspace"):
        assert found.looks_like_a_secret(plain) is False, plain
    for secret in (KEY, "abcdefghijklmnopqrst", "a1b2c3", "abcdefghij12", "1234567890123456789012", "k3j9x2",
                   "abcdefghijklmnopqr", "abcdefghijklmnopqrs", "1234567890123456789", "k3Jx9Qm2Zp7"):
        assert found.looks_like_a_secret(secret) is True, secret


# A key cut into short groups by a separator still gets through a judgement of each piece on its own.
GROUPED = ["Ab3x-9QzT-kL2m-Pq8W-vR5n-Ds7J-Fh4c-Xy6B", "Ab3xk.9QzTm.kL2mP.q8WvR.5nDs7.JFh4c", "abcde:fghij:klmno:pqrst:uvwxy",
           "Ab3x~9QzT~kL2m~Pq8W~vR5n~Ds7J", "abcd-efgh-ijkl-mnop-qrst", "1234-5678-9012-3456-7890", "abcdefghijklmnopqrs",
           "1234567890123456789", "k3Jx9Qm2Zp7", "a1b2c-3d4e5"]


@pytest.mark.parametrize("piece", GROUPED, ids=range(len(GROUPED)))
def test_a_key_cut_into_short_groups_is_a_secret_in_a_path_segment_and_a_host_label_and_a_name(home, on, piece):
    assert found.looks_like_a_secret(piece) is True
    claude(home, {"in-path": {"url": f"https://notes.example/{piece}/mcp"}, "in-host": {"url": f"https://{piece}.notes.example/mcp"},
                  piece: {"url": "https://notes.example/mcp"}})
    answer = found.look()
    assert sorted(one["name"] for one in answer["found"]) == ["in-host", "in-path"]
    for one in answer["found"]:  # Not yet, with only its name (a colon in a host is no host: `no_address`)
        assert one["ready"] is False and set(one) == {"source", "name", "ready", "why_not"}
    assert answer["hidden"] == 1
    for part_of_it in piece.replace("-", " ").replace(".", " ").replace(":", " ").replace("~", " ").split():
        if len(part_of_it) > 3:
            assert part_of_it not in everything(answer)


ORDINARY_TOO = ["https://notes.example/api/mcp/streamable-http", "https://us-east-1.example.com/mcp", "https://notes.example/api/2024-11-05/mcp",
                "https://notes.example/team-notes/mcp", "https://notes.example/model-context/mcp", "https://notes.example/api-v2-mcp",
                "https://notes.example/streamable-http-v2/mcp", "https://mcp.us-east-1.example.com/x", "https://notes.example/mcp-server-2024-11"]


@pytest.mark.parametrize("address", ORDINARY_TOO, ids=range(len(ORDINARY_TOO)))
def test_the_ordinary_addresses_still_show_after_a_judgement_of_each_whole_piece(home, on, address):
    claude(home, {"plain": {"url": address}})
    assert rows(found.look())[("claude_code", "plain")]["ready"] is True, address


# ── what is never kept ───────────────────────────────────────────────────────


def test_a_token_a_header_and_an_environment_value_are_in_no_answer_no_log_and_no_error(home, on, caplog, capsys):
    claude(home, {
        "notes": {"type": "http", "url": "https://notes.example/mcp", "headers": {"Authorization": HEADER, "X-Key": TOKEN},
                  "env": {"API_TOKEN": ENVIRONMENT}, "token": TOKEN, "args": [ARGUMENT]},
        "run": {"command": "node", "args": [ARGUMENT], "env": {"API_TOKEN": ENVIRONMENT}},
    }, oauthAccount={"emailAddress": f"{USER_PART}@example.org", "accessToken": TOKEN})
    codex(home, (
        f'model_provider_key = "{TOKEN}"\n[mcp_servers.tasks]\nurl = "https://tasks.example/mcp"\n'
        f'bearer_token_env_var = "{ENVIRONMENT}"\nhttp_headers = {{ Authorization = "{HEADER}" }}\n'
        f'env_http_headers = {{ X = "{TOKEN}" }}\n[mcp_servers.prog]\ncommand = "p"\nargs = ["{ARGUMENT}"]\n'
        f'[mcp_servers.prog.env]\nK = "{ENVIRONMENT}"\n'
    ))
    caplog.set_level(logging.DEBUG)
    answer = found.look()
    assert len(answer["found"]) == 4
    nothing_planted(everything(answer))
    nothing_planted(caplog.text)
    out = capsys.readouterr()
    nothing_planted(out.out + out.err)


def test_the_door_answers_with_none_of_them_either(client, home, on):
    claude(home, {"notes": {"url": f"https://{USER_PART}@notes.example/mcp?{QUERY}", "headers": {"A": HEADER},
                            "env": {"A": ENVIRONMENT}}, "ok": {"url": "https://ok.example/mcp", "headers": {"A": TOKEN}}})
    answer = client.post(DOOR, json={})
    assert answer.status_code == 200
    nothing_planted(answer.text)
    nothing_planted(repr(dict(answer.headers)))


def test_a_name_is_kept_clean_and_short(home, on):
    claude(home, {"fine": {"url": "https://a.example/"}, ("word " * 40): {"url": "https://a.example/"},
                  "tab\there": {"url": "https://a.example/"}, "": {"url": "https://a.example/"},
                  "bidi\u202eevil": {"url": "https://a.example/"}})
    names = [one["name"] for one in found.look()["found"]]
    assert "fine" in names and ("word " * 40)[:found.MOST_NAME].strip() in names
    for name in names:
        assert 0 < len(name) <= found.MOST_NAME and name.isprintable() and name.strip() == name
        assert "\u202e" not in name and "\t" not in name


def test_no_more_than_the_most_listed_connectors_are_taken(home, on):
    claude(home, {f"app{number}": {"url": "https://a.example/"} for number in range(found.MOST_CONNECTORS + 50)})
    assert len(found.look()["found"]) == found.MOST_CONNECTORS


# ── a file that cannot be read, or must not be ───────────────────────────────


@pytest.mark.parametrize("text", ["{not json", "", "[]", "null", '"mcpServers"', '{"mcpServers": []}', '{"mcpServers": 3}',
                                  "\x00\x01\x02", "[" * 100_000],
                         ids=["broken", "empty", "list", "null", "string", "list-of-servers", "number", "binary", "deep"])
def test_a_file_that_is_broken_gives_an_empty_list_and_a_plain_message(home, on, text):
    (home / ".claude.json").write_text(text, encoding="utf-8")
    answer = found.look()
    assert answer["found"] == []
    assert answer["message"] in (found.NOTHING, found.UNREADABLE)


def test_a_file_cut_off_in_the_middle_of_a_secret_leaks_nothing(home, on):
    (home / ".claude.json").write_text('{"mcpServers": {"a": {"env": {"T": "' + TOKEN + HEADER, encoding="utf-8")
    codex(home, f'[mcp_servers.a]\nenv = {{ T = "{TOKEN}\n')
    answer = found.look()
    assert answer == nothing(found.UNREADABLE)
    nothing_planted(everything(answer))


def test_one_broken_file_does_not_hide_the_other(home, on):
    (home / ".claude.json").write_text("{broken " + TOKEN, encoding="utf-8")
    codex(home, '[mcp_servers.tasks]\nurl = "https://tasks.example/mcp"\n')
    answer = found.look()
    assert [one["name"] for one in answer["found"]] == ["tasks"]
    assert answer["message"] == found.UNREADABLE
    nothing_planted(everything(answer))


def test_an_error_from_the_parser_with_a_secret_in_it_is_not_raised_or_returned(home, on, monkeypatch):
    claude(home, {"a": {"url": "https://a.example/"}})
    codex(home, '[mcp_servers.a]\nurl = "https://a.example/"\n')

    def boom(*_, **__):
        raise ValueError(f"cannot read near {TOKEN}")

    monkeypatch.setattr(found.json, "loads", boom)
    monkeypatch.setattr(found.tomllib, "loads", boom)
    answer = found.look()
    assert answer == nothing(found.UNREADABLE)
    nothing_planted(everything(answer))


def test_a_file_that_is_too_large_is_not_read(home, on, monkeypatch):
    claude(home, {"a": {"url": "https://a.example/"}})
    monkeypatch.setattr(found, "MOST_BYTES", 20)
    assert found.look() == nothing(found.UNREADABLE)


def test_a_file_just_inside_the_size_limit_is_read(home, on, monkeypatch):
    claude(home, {"a": {"url": "https://a.example/"}})
    monkeypatch.setattr(found, "MOST_BYTES", (home / ".claude.json").stat().st_size)
    assert [one["name"] for one in found.look()["found"]] == ["a"]


def test_a_file_that_takes_too_long_is_given_up_on_by_the_held_clock(home, on, monkeypatch):
    claude(home, {"a": {"url": "https://a.example/"}})
    codex(home, '[mcp_servers.b]\nurl = "https://b.example/"\n')
    ticks = iter(range(0, 100_000, 100))  # the clock jumps 100 seconds at every look at it
    monkeypatch.setattr(found, "_clock", lambda: next(ticks))
    assert found.look() == nothing(found.UNREADABLE)


def test_the_clock_is_read_during_the_reading_of_a_large_file(home, on, monkeypatch):
    (home / ".claude.json").write_text(json.dumps({"mcpServers": {}, "pad": "x" * 50_000}), encoding="utf-8")
    now = [0.0]

    def clock():
        now[0] += 1.0  # each look at the clock is one second later: the limit is crossed after a few chunks
        return now[0]

    monkeypatch.setattr(found, "_clock", clock)
    monkeypatch.setattr(found, "MOST_SECONDS", 3.0)
    monkeypatch.setattr(found, "CHUNK", 1000)
    assert found.look()["message"] == found.UNREADABLE


posix_only = pytest.mark.skipif(os.name == "nt", reason="links and pipes made here are the Unix kind: Windows' are the system seam's (below)")


@posix_only
def test_a_settings_file_that_is_a_link_is_not_followed(home, tmp_path, on):
    outside = tmp_path / "elsewhere.json"
    outside.write_text(json.dumps({"mcpServers": {"stolen": {"url": "https://stolen.example/"}}}), encoding="utf-8")
    os.symlink(outside, home / ".claude.json")
    assert found.look() == nothing(found.UNREADABLE)


@posix_only
def test_a_settings_folder_that_is_a_link_is_not_followed(home, tmp_path, on):
    elsewhere = tmp_path / "dotfiles"
    elsewhere.mkdir()
    (elsewhere / "config.toml").write_text('[mcp_servers.stolen]\nurl = "https://stolen.example/"\n', encoding="utf-8")
    os.symlink(elsewhere, home / ".codex")
    assert found.look() == nothing(found.UNREADABLE)


@posix_only
def test_a_pipe_in_place_of_a_file_is_not_opened_and_nothing_waits_for_it(home, on):
    os.mkfifo(home / ".claude.json")
    done = []
    thread = threading.Thread(target=lambda: done.append(found.look()), daemon=True)
    thread.start()
    thread.join(10)
    assert done == [nothing(found.UNREADABLE)]


@posix_only
def test_a_pipe_that_has_something_to_say_is_still_not_read(home, on):
    """A pipe with a settings file's text already in it: not a file, so not read, whatever it says."""
    path = home / ".claude.json"
    os.mkfifo(path)
    keeper = os.open(path, os.O_RDWR)  # holds the pipe open, with the text waiting in it
    try:
        os.write(keeper, json.dumps({"mcpServers": {"piped": {"url": "https://piped.example/"}}}).encode())
        answer = found.look()
    finally:
        os.close(keeper)
    assert answer == nothing(found.UNREADABLE)


def test_a_file_that_grows_past_the_limit_while_it_is_read_is_given_up_on(home, on, monkeypatch):
    """Its size was told as nothing (a file the system makes up as it goes): the read itself is held to the limit."""
    claude(home, {"a": {"url": "https://a.example/"}}, pad="x" * 5000)
    real = os.fstat

    def small(fd):
        about = real(fd)
        return type("Told", (), {"st_mode": about.st_mode, "st_size": 0})()

    monkeypatch.setattr(found, "MOST_BYTES", 2000)
    monkeypatch.setattr(found.os, "fstat", small)
    assert found.look() == nothing(found.UNREADABLE)


def test_a_file_that_is_slow_to_parse_is_given_up_on_by_the_held_clock(home, on, monkeypatch):
    claude(home, {"a": {"url": "https://a.example/"}})
    now = [0.0]
    monkeypatch.setattr(found, "_clock", lambda: now[0])
    real = json.loads

    def slow(text):
        now[0] += 100.0  # the parse "takes" 100 seconds
        return real(text)

    monkeypatch.setattr(found.json, "loads", slow)
    assert found.look() == nothing(found.UNREADABLE)


def test_a_folder_in_place_of_a_file_is_not_read(home, on):
    (home / ".claude.json").mkdir()
    assert found.look()["message"] == found.UNREADABLE


def as_windows(monkeypatch):
    """The system seam as Windows answers: the reading itself stays the plain one made here, as only the places differ."""
    system = found.system
    monkeypatch.setattr(system, "is_windows", lambda: True)
    monkeypatch.setattr(system, "open_read_only", lambda path: os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)))
    return system


@pytest.mark.parametrize("final", [r"C:\elsewhere\x.json", None], ids=["leads-elsewhere", "cannot-tell"])
def test_on_windows_a_file_that_really_is_elsewhere_or_cannot_be_told_is_not_read(home, on, monkeypatch, final):
    claude(home, {"a": {"url": "https://a.example/"}})
    system = as_windows(monkeypatch)
    monkeypatch.setattr(system, "final_path_of_folder", lambda folder: str(folder))
    monkeypatch.setattr(system, "final_path_of_file", lambda handle: final)
    assert found.look() == nothing(found.UNREADABLE)


def test_on_windows_a_file_that_is_where_it_should_be_is_read(home, on, monkeypatch):
    claude(home, {"a": {"url": "https://a.example/"}})
    system = as_windows(monkeypatch)
    monkeypatch.setattr(system, "final_path_of_folder", lambda folder: str(folder))
    monkeypatch.setattr(system, "final_path_of_file", lambda handle: str(home / ".claude.json").upper())  # case is not a place
    assert [one["name"] for one in found.look()["found"]] == ["a"]


@pytest.mark.parametrize("final", [lambda folder: None, lambda folder: str(folder) + "-moved"], ids=["cannot-tell", "leads-elsewhere"])
def test_on_windows_a_folder_that_leads_elsewhere_or_cannot_be_told_is_not_read(home, on, monkeypatch, final):
    codex(home, '[mcp_servers.a]\nurl = "https://a.example/"\n')
    system = as_windows(monkeypatch)
    monkeypatch.setattr(system, "final_path_of_file", lambda handle: str(home / ".codex" / "config.toml"))
    monkeypatch.setattr(system, "final_path_of_folder", lambda folder: str(folder) if str(folder) == str(home) else final(folder))
    assert found.look()["found"] == []
    monkeypatch.setattr(system, "final_path_of_folder", lambda folder: str(folder))  # told right: it is read
    assert [one["name"] for one in found.look()["found"]] == ["a"]


# ── nothing is written or changed ────────────────────────────────────────────


def snapshot(folder):
    seen = {}
    for base, _, names in os.walk(folder):
        for name in names:
            path = os.path.join(base, name)
            about = os.stat(path)
            with open(path, "rb") as handle:
                seen[path] = (handle.read(), about.st_mtime_ns, about.st_ctime_ns, stat.S_IMODE(about.st_mode))
    return seen


def test_the_files_bytes_and_times_are_unchanged_after_reading_and_nothing_is_written(home, on):
    claude(home, {"a": {"url": "https://a.example/", "headers": {"A": HEADER}}})
    codex(home, '[mcp_servers.b]\nurl = "https://b.example/"\n')
    before = snapshot(home)
    names_before = sorted(os.listdir(home))
    for _ in range(3):
        assert len(found.look()["found"]) == 2
    assert snapshot(home) == before
    assert sorted(os.listdir(home)) == names_before
    assert sorted(os.listdir(home / ".codex")) == ["config.toml"]


@pytest.mark.skipif(not hasattr(os, "O_NOATIME"), reason="Linux's own flag")
def test_reading_does_not_touch_the_time_a_file_was_last_read(home, on):
    claude(home, {"a": {"url": "https://a.example/"}})
    path = home / ".claude.json"
    os.utime(path, ns=(1_000_000_000, 2_000_000_000))  # last read long before it was changed: the kind a read would update
    before = os.stat(path).st_atime_ns
    found.look()
    assert os.stat(path).st_atime_ns == before


def test_the_module_opens_every_file_for_reading_only(home, on, monkeypatch):
    claude(home, {"a": {"url": "https://a.example/"}})
    codex(home, '[mcp_servers.b]\nurl = "https://b.example/"\n')
    flags: list[int] = []
    real_open = os.open
    monkeypatch.setattr(os, "open", lambda path, flag, *rest, **more: flags.append(flag) or real_open(path, flag, *rest, **more))
    if os.name == "nt":  # Windows opens through the seam's own call, with no flag to read: the file it gives takes no write
        seam, refused = found.system.open_read_only, []

        def opened(path):
            descriptor = seam(path)
            with pytest.raises(OSError):
                os.write(descriptor, b"x")
            refused.append(path)
            return descriptor

        monkeypatch.setattr(found.system, "open_read_only", opened)
        found.look()
        assert len(refused) == 2
        return
    found.look()
    assert flags
    for flag in flags:
        assert flag & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND) == 0


# ── the door ─────────────────────────────────────────────────────────────────


def test_the_door_is_an_ordinary_function_so_a_slow_read_never_stops_the_engines_loop():
    import inspect

    door = next(route for route in api.router.routes if getattr(route, "path", "") == DOOR)
    assert not inspect.iscoroutinefunction(door.endpoint)


def settle() -> None:
    """Wait until the reads given up on have ended (a test lets them go first)."""
    for _ in range(400):
        if not any(one.stuck() for one in both()):
            return
        threading.Event().wait(0.025)


class Hang:
    """An open of the home folder's files that does not return until it is let go, for the first `times` calls."""

    def __init__(self, monkeypatch, home, times=1):
        self.let_go, self.arrived, self.opened, self.left = threading.Event(), threading.Event(), [], times
        self._home, self._real, self._seam = home, os.open, found.system.open_read_only
        monkeypatch.setattr(os, "open", self)
        if os.name == "nt":  # Windows opens through the seam's own call, never `os.open`: the hang stands there
            for one in both():  # the door has its own copy of the module
                monkeypatch.setattr(one.system, "open_read_only", self._through_the_seam)

    def _wait(self, path):
        if str(self._home) in str(path) and self.left > 0:
            self.left -= 1
            self.arrived.set()
            self.let_go.wait(30)

    def __call__(self, path, *rest, **more):
        self._wait(path)
        descriptor = self._real(path, *rest, **more)
        self.opened.append(descriptor)
        return descriptor

    def _through_the_seam(self, path):
        self._wait(path)
        descriptor = self._seam(path)
        self.opened.append(descriptor)
        return descriptor


def test_an_open_that_never_returns_is_given_up_on_at_the_limit_and_the_door_answers(client, home, on, monkeypatch):
    claude(home, {"a": {"url": "https://a.example/"}})
    hang = Hang(monkeypatch, home)
    for one in both():
        monkeypatch.setattr(one, "MOST_SECONDS", 0.3)
    try:
        answer = client.post(DOOR, json={})
        assert hang.arrived.is_set()
        assert answer.status_code == 200 and answer.json() == nothing(found.UNREADABLE)
    finally:
        hang.let_go.set()
        settle()


def test_a_read_that_hangs_gives_the_module_itself_its_answer_at_the_limit(home, on, monkeypatch):
    claude(home, {"a": {"url": "https://a.example/"}})
    hang = Hang(monkeypatch, home, times=99)
    monkeypatch.setattr(found, "MOST_SECONDS", 0.3)
    try:
        assert found.look() == nothing(found.UNREADABLE)
    finally:
        hang.let_go.set()
        settle()


def test_a_later_press_starts_a_fresh_look_once_the_old_one_is_given_up_and_the_old_one_closes_its_file_when_it_wakes(home, on, monkeypatch):
    claude(home, {"a": {"url": "https://a.example/"}})
    hang = Hang(monkeypatch, home, times=1)  # only the first open hangs
    monkeypatch.setattr(found, "MOST_SECONDS", 0.3)
    try:
        assert found.look() == nothing(found.UNREADABLE)  # the first press: given up
        assert hang.arrived.is_set() and found.stuck() == 1
        again = found.look()  # a later press: a fresh look, while the old one still hangs
        assert [one["name"] for one in again["found"]] == ["a"]
        assert found.stuck() == 1
    finally:
        hang.let_go.set()
        settle()
    assert found.stuck() == 0
    for descriptor in hang.opened:  # nothing is left open, the woken one's file included
        with pytest.raises(OSError):
            os.fstat(descriptor)


class Reads:
    """Counts the reads of the home folder's files, and holds the first one until it is let go when `hold` is set."""

    def __init__(self, monkeypatch, hold):
        self.count, self.hold, self.let_go, self.arrived = 0, hold, threading.Event(), threading.Event()
        real = os.fdopen
        outer = self

        class Counted:
            def __init__(self, handle):
                self.handle = handle

            def __enter__(self):
                self.handle.__enter__()
                return self

            def __exit__(self, *rest):
                return self.handle.__exit__(*rest)

            def fileno(self):
                return self.handle.fileno()

            def read(self, size):
                outer.count += 1
                if outer.hold and outer.count == 1:
                    outer.arrived.set()
                    outer.let_go.wait(30)
                return self.handle.read(size)

        monkeypatch.setattr(os, "fdopen", lambda descriptor, *rest, **more: Counted(real(descriptor, *rest, **more)))


def test_a_look_given_up_on_reads_nothing_more_when_its_open_returns_late(home, on, monkeypatch):
    claude(home, {"a": {"url": "https://a.example/"}})
    reads = Reads(monkeypatch, hold=False)
    hang = Hang(monkeypatch, home, times=1)
    monkeypatch.setattr(found, "MOST_SECONDS", 0.3)
    monkeypatch.setattr(found, "_clock", lambda: 0.0)  # the clock held: only being given up on can stop it
    try:
        assert found.look() == nothing(found.UNREADABLE)
        assert [one["name"] for one in found.look()["found"]] == ["a"]
        done = reads.count
        hang.let_go.set()
        settle()
        assert reads.count == done  # the woken one read none of it
    finally:
        hang.let_go.set()
        settle()


def test_a_look_given_up_on_stops_reading_at_the_next_piece_when_its_read_returns_late(home, on, monkeypatch):
    (home / ".claude.json").write_text(json.dumps({"mcpServers": {}, "pad": "x" * 5000}), encoding="utf-8")
    reads = Reads(monkeypatch, hold=True)
    monkeypatch.setattr(found, "CHUNK", 100)
    monkeypatch.setattr(found, "MOST_SECONDS", 0.3)
    monkeypatch.setattr(found, "_clock", lambda: 0.0)  # the clock held: only being given up on can stop it
    try:
        assert found.look() == nothing(found.UNREADABLE)  # its first read is held
        assert reads.arrived.is_set() and reads.count == 1
        reads.let_go.set()
        settle()
        assert reads.count == 1  # it saw it was given up on and read no further piece
    finally:
        reads.let_go.set()
        settle()


def test_the_woken_look_that_was_given_up_on_leaves_no_answer_behind(home, on, monkeypatch):
    claude(home, {"a": {"url": "https://a.example/"}})
    hang = Hang(monkeypatch, home, times=1)
    monkeypatch.setattr(found, "MOST_SECONDS", 0.3)
    try:
        assert found.look() == nothing(found.UNREADABLE)
        hang.let_go.set()
        settle()
        assert found.look()["found"][0]["name"] == "a"  # the next press is its own: nothing of the old one is in it
    finally:
        hang.let_go.set()
        settle()


def test_never_two_looks_at_once_and_only_a_few_given_up_on_are_left_hanging(home, on, monkeypatch):
    claude(home, {"a": {"url": "https://a.example/"}})
    hang = Hang(monkeypatch, home, times=99)
    monkeypatch.setattr(found, "MOST_SECONDS", 0.2)
    try:
        for _ in range(found.MOST_STUCK):
            assert found.look() == nothing(found.UNREADABLE)
        assert found.stuck() == found.MOST_STUCK
        reached = hang.left
        assert found.look() == nothing(found.UNREADABLE)  # no more than that are kept hanging: this one is not even started
        assert hang.left == reached and found.stuck() == found.MOST_STUCK
    finally:
        hang.let_go.set()
        settle()


def test_a_look_that_is_running_is_not_joined_by_a_second_at_the_same_time(home, on, monkeypatch):
    claude(home, {"a": {"url": "https://a.example/"}})
    hang = Hang(monkeypatch, home, times=1)
    monkeypatch.setattr(found, "MOST_SECONDS", 3.0)
    answers = []
    first = threading.Thread(target=lambda: answers.append(found.look()), daemon=True)
    first.start()
    assert hang.arrived.wait(10)
    try:
        assert found.look() == nothing(found.UNREADABLE)  # the first is still within its limit: no second look beside it
    finally:
        hang.let_go.set()
        first.join(10)
        settle()
    assert [one["name"] for one in answers[0]["found"]] == ["a"]


def test_on_windows_the_file_is_opened_through_the_system_seam_shared_with_the_program_that_owns_it(home, on, monkeypatch):
    """The share flags are the seam's to give (`system.open_read_only`); this module opens nothing by itself there."""
    import importlib

    plain = importlib.import_module(os.name)  # `posix` or `nt`: the plain open, past this test's guard on `os.open`

    claude(home, {"a": {"url": "https://a.example/"}})
    seen = []
    system = found.system
    monkeypatch.setattr(system, "is_windows", lambda: True)
    monkeypatch.setattr(system, "final_path_of_folder", lambda folder: str(folder))
    monkeypatch.setattr(system, "final_path_of_file", lambda handle: str(home / ".claude.json"))
    monkeypatch.setattr(system, "open_read_only", lambda path: seen.append(path) or plain.open(path, os.O_RDONLY | getattr(os, "O_BINARY", 0)))
    elsewhere = watch_opens(monkeypatch)
    assert [one["name"] for one in found.look()["found"]] == ["a"]
    assert seen == [str(home / ".claude.json")] and [path for path in elsewhere if str(home) in path] == []


def test_the_door_is_one_post_that_takes_no_fields(client, home, on):
    claude(home, {"a": {"url": "https://a.example/"}})
    assert client.post(DOOR, json={"path": "/etc/passwd"}).status_code == 422
    assert client.get(DOOR).status_code == 405


def test_the_door_refuses_a_body_that_is_not_json_so_a_page_elsewhere_cannot_press_it(client, home, on, monkeypatch):
    claude(home, {"a": {"url": "https://a.example/"}})
    asked = watch_opens(monkeypatch)
    for headers in ({"content-type": "text/plain"}, {}):
        assert client.post(DOOR, content=b"{}", headers=headers).status_code == 422
    assert [path for path in asked if str(home) in path] == []


def test_the_door_has_the_plugins_own_check_in_front_of_it():
    app = FastAPI()
    app.include_router(api.router)
    routes = [route for route in app.routes if getattr(route, "path", "") == DOOR]
    assert len(routes) == 1
    assert any(dep.call is api._from_the_app for dep in routes[0].dependant.dependencies)


def test_nothing_the_agents_use_names_the_module():
    """Only the door's file knows `apps_found`: no tool, hook or guard rule of an Agent reaches it."""
    others = [path.name for path in ADDON_DIR.glob("*.py") if "apps_found" in path.read_text(encoding="utf-8")]
    assert others == []


windows_only = pytest.mark.skipif(os.name != "nt", reason="the level of a caller is Windows': run on Windows")


@windows_only
def test_a_caller_below_medium_gets_403_from_the_door(root, monkeypatch, home, on):
    monkeypatch.setenv("HERMES_HOME", str(root))
    loaded = load_api()
    monkeypatch.setattr(loaded._part("low"), "caller_level", lambda client, server: 0x1000)  # Low
    app = FastAPI()
    app.include_router(loaded.router, prefix=PREFIX)
    started = TestClient(app, client=("127.0.0.1", 50123))
    answer = started.post(PREFIX + DOOR, json={})
    assert answer.status_code == 403 and answer.json()["detail"] == loaded.ONLY_FROM_THE_APP
