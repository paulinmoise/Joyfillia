"""Live links (stage 7, phase 11, brief 135): `live.py` passes a visitor's request, after the service checked
the password, only to the one program on the one loopback port the Owner was shown. Proved against the
stand-in's relay, started the way the contract's own tests start it, with a small program of the test's own
on a port of this computer. Nothing here prints or keeps the process environment.
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import threading
import time
import types
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from conftest import part
from test_online import hand, standin  # the stand-in fixture, shared

online = part("online")
outside = part("outside")
live = part("live")
store_part = part("store")
books_part = part("books")
guard = part("guard")

EVERY_NAME = ("JOYFILLIA_RELEASE", "JOYFILLIA_SERVICE_URL", "JOYFILLIA_PUBLIC_KEYS", "JOYFILLIA_APP_VERSION")
PASSWORD = "plum-river-42"

# A program of the test's own: answers every request with what it was asked, and a few headers an answer
# should not carry to a visitor. It counts what reached it in a file.
PROGRAM = r'''
import json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
count = sys.argv[1]
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _go(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n).decode("latin-1") if n else ""
        with open(count, "a") as f: f.write(self.path + "\n")
        if self.path.startswith("/away"):
            self.send_response(302); self.send_header("Location", self.path.split("=", 1)[1]); self.send_header("Content-Length", "0"); self.end_headers(); return
        out = json.dumps({"method": self.command, "path": self.path, "headers": dict(self.headers.items()), "body": body}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Set-Cookie", "wide=1; Domain=example.com; Path=/")
        self.send_header("Set-Cookie", "mine=1; Path=/; HttpOnly")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        self.send_header("Clear-Site-Data", '"*"')
        self.send_header("X-Secret-Header", "inside")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        if self.command != "HEAD": self.wfile.write(out)
    do_GET = do_POST = do_PUT = do_DELETE = do_HEAD = do_OPTIONS = do_PATCH = _go
s = ThreadingHTTPServer(("127.0.0.1", 0), H)
print(s.server_address[1], flush=True)
s.serve_forever()
'''


class Program:
    def __init__(self, tmp_path, name="program", argv=()):
        self.hits_file = tmp_path / f"{name}-hits.txt"
        self.hits_file.write_text("", encoding="utf-8")
        self.proc = subprocess.Popen([sys.executable, "-c", PROGRAM, str(self.hits_file), *argv],
                                     stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                     text=True, env={"PATH": "", "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")})
        self.port = int(self.proc.stdout.readline())
        import psutil

        self.name = live._stem(psutil.Process(self.proc.pid).name())

    def hits(self) -> list[str]:
        return [line for line in self.hits_file.read_text(encoding="utf-8").splitlines() if line]

    def stop(self):
        self.proc.kill()
        self.proc.wait(timeout=10)


@pytest.fixture
def program(tmp_path):
    made = Program(tmp_path)
    yield made
    made.stop()


@pytest.fixture
def other(tmp_path):
    made = Program(tmp_path, "other")
    yield made
    made.stop()


@pytest.fixture
def engine_port():
    """A port this very process listens on: the engine's own, as the add-on sees it."""
    class H(BaseHTTPRequestHandler):
        hits = 0

        def log_message(self, *a):
            pass

        def do_GET(self):
            H.hits += 1
            self.send_response(200)
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"ok")

    server = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    server.handler = H
    yield server
    server.shutdown()
    server.server_close()


@pytest.fixture
def client(monkeypatch, standin, root):
    for name in EVERY_NAME:
        monkeypatch.delenv(name, raising=False)
    hand(monkeypatch, release="0", url=standin.url)
    return online.Client(home=root)


@pytest.fixture
def vault(monkeypatch):
    kept = online.MemoryVault()
    monkeypatch.setattr(online, "account_vault", lambda: kept)
    return kept


@pytest.fixture
def store(root):
    opened = store_part.BrainStore(root / "joybot")
    yield opened
    opened.close()


@pytest.fixture
def account(client, standin, store, vault):
    made = online.Account(client, vault, store)
    asked = made.ask_code("maya@example.com")
    made.sign_in(asked["request_id"], standin.code_for("maya@example.com"))
    return made


@pytest.fixture
def sent(monkeypatch):
    """Every request `online.py` sends, caught on its way out and then really sent."""
    caught: list[dict] = []
    real = online._exchange

    def spy(url, method, path, headers, body, *rest, **kw):
        caught.append({"method": method, "path": path, "body": body or b""})
        return real(url, method, path, headers, body, *rest, **kw)

    monkeypatch.setattr(online, "_exchange", spy)
    return caught


@pytest.fixture(autouse=True)
def nothing_open(monkeypatch):
    """Each test starts with no link open here, waits at the relay are short, and every link it opened is stopped."""
    monkeypatch.setattr(live, "_OPEN", {})
    monkeypatch.setattr(live, "WAIT_S", 1.0)
    yield
    for link in list(live._OPEN.values()):
        link._stopped.set()


def opens(sent) -> list[dict]:
    return [r for r in sent if r["method"] == "POST" and r["path"] == "/v1/live/open"]


def visit(standin, link: dict, path: str = "", *, password: str = PASSWORD, method: str = "GET", headers=None, raw=None):
    auth = base64.b64encode(f"visitor:{password}".encode()).decode()
    return standin.at(standin.harness.addresses["live"], method, f"/{link['id']}/{path}",
                      headers={"Authorization": f"Basic {auth}", **(headers or {})}, raw=raw)


def opened(account, client, program, **kw) -> dict:
    return live.start(account, client, port=program.port, program=program.name, hours=kw.pop("hours", 2),
                      password=kw.pop("password", PASSWORD), **kw)


def the_link(link_id: str):
    return live._OPEN[link_id]


def item(path="/", method="GET", headers=None, body="") -> dict:
    return {"request_id": "r1", "method": method, "path": path, "headers": headers or {}, "body": body}


def wait_until(check, within=5.0) -> bool:
    end = time.monotonic() + within
    while time.monotonic() < end:
        if check():
            return True
        time.sleep(0.05)
    return check()


# ── which port may be shown ──────────────────────────────────────────────────


def test_the_program_on_the_port_is_named(program):
    shown = live.target(program.port)

    assert shown.as_dict() == {"address": f"localhost:{program.port}", "port": program.port, "program": program.name}
    assert shown.pid == program.proc.pid


def test_the_engines_port_is_refused(engine_port, account, client, sent):
    port = engine_port.server_address[1]

    with pytest.raises(online.Problem) as refused:
        live.target(port)
    assert refused.value.code == "engine_port" and str(refused.value) == live.ENGINE_PORT

    with pytest.raises(online.Problem):
        live.start(account, client, port=port, program="python", hours=2, password=PASSWORD)
    assert opens(sent) == [] and engine_port.handler.hits == 0


def test_an_engines_program_is_refused_by_its_command_line(tmp_path):
    engine = Program(tmp_path, "engine", argv=("hermes_cli.main", "serve"))
    try:
        with pytest.raises(online.Problem) as refused:
            live.target(engine.port)
        assert refused.value.code == "engine_port"
    finally:
        engine.stop()


def a_listener(**kw):
    fields = {"pid": 4242, "ip": "127.0.0.1", "name": "node.exe", "created": 1.0, "kind": ""}
    return live.Listener(**{**fields, **kw})


@pytest.mark.parametrize(("found", "code"), [
    ([a_listener(kind="this")], "engine_port"),
    ([a_listener(kind="app", name="Joyfillia.exe")], "engine_port"),
    ([a_listener(kind="engine")], "engine_port"),
    ([a_listener(kind="unread")], "unread"),
    ([a_listener(name="")], "unread"),
    ([a_listener(created=None)], "unread"),
    ([a_listener(), a_listener(pid=99, ip="::1")], "two_programs"),
    ([a_listener(ip="192.168.1.20")], "not_loopback"),
    ([a_listener(name="no<de>")], "unread"),
    ([], "nothing_there"),
], ids=["above-me", "app", "engine", "kind-unread", "no-name", "no-start", "two", "lan", "odd-name", "none"])
def test_a_port_that_cannot_be_shown_is_refused(monkeypatch, found, code):
    monkeypatch.setattr(live, "_listeners", lambda port: found)

    with pytest.raises(online.Problem) as refused:
        live.target(5173)
    assert refused.value.code == code


def test_a_list_of_sockets_that_cannot_be_read_refuses(monkeypatch):
    def unread(port):
        raise live._Unread

    monkeypatch.setattr(live, "_listeners", unread)
    with pytest.raises(online.Problem) as refused:
        live.target(5173)
    assert refused.value.code == "unread"


@pytest.mark.parametrize("port", [80, 1023, 0, 65536, "5173", 5173.0, True, None, 9222, 9229],
                         ids=["80", "1023", "0", "65536", "text", "float", "bool", "none", "9222", "9229"])
def test_a_port_out_of_range_or_a_debuggers_is_refused(monkeypatch, port):
    monkeypatch.setattr(live, "_listeners", lambda p: [a_listener()])

    with pytest.raises(online.Problem):
        live.target(port)


def test_an_any_address_listener_is_reached_on_loopback(monkeypatch):
    monkeypatch.setattr(live, "_listeners", lambda p: [a_listener(ip="0.0.0.0"), a_listener(ip="::")])

    shown = live.target(5173)

    assert (shown.ip, shown.program) == ("127.0.0.1", "node")


def test_this_process_and_those_above_it_are_this(engine_port):
    [found] = live._listeners(engine_port.server_address[1])

    assert found.kind == "this"


# ── a visitor through the relay ──────────────────────────────────────────────


def test_a_visitor_with_the_password_reaches_the_program(account, client, program, standin, sent):
    link = opened(account, client, program, title="Our prices")

    began = time.monotonic()
    page = visit(standin, link, "prices?x=1")
    took = time.monotonic() - began

    assert page.status == 200, page.raw
    seen = json.loads(page.raw)
    assert seen["path"] == "/prices?x=1" and seen["method"] == "GET"
    assert program.hits() == ["/prices?x=1"]
    assert took < 5
    [request] = opens(sent)
    assert json.loads(request["body"]) == {"hours": 2, "password": PASSWORD, "title": "Our prices"}


def test_the_password_is_sent_only_when_it_opens_and_the_service_keeps_only_a_slow_hash(account, client, program, standin, sent):
    link = opened(account, client, program)
    visit(standin, link)

    holding = [r for r in sent if PASSWORD.encode() in r["body"]]
    assert [r["path"] for r in holding] == ["/v1/live/open"]
    assert PASSWORD not in standin.harness.stored_text()
    assert "scrypt$" in standin.harness.stored_text()


def test_five_wrong_passwords_close_the_link(account, client, program, standin):
    link = opened(account, client, program)

    answers = [visit(standin, link, password="wrong-password").status for _ in range(5)]

    assert answers == [401, 401, 401, 401, 410]
    assert visit(standin, link).status == 410
    assert program.hits() == []


def test_the_program_reads_localhost_and_its_port_and_only_allowed_headers(account, client, program, standin):
    link = opened(account, client, program)

    page = visit(standin, link, headers={"Cookie": "mine=1", "Origin": "https://elsewhere.example", "X-Custom": "1",
                                         "Accept-Language": "en"})

    seen = {k.lower(): v for k, v in json.loads(page.raw)["headers"].items()}
    assert seen["host"] == f"localhost:{program.port}"
    assert seen["cookie"] == "mine=1" and seen["accept-language"] == "en"
    assert "authorization" not in seen and "origin" not in seen and "x-custom" not in seen


def test_a_body_goes_through_as_it_was_sent(account, client, program, standin):
    link = opened(account, client, program)

    page = visit(standin, link, "form", method="POST", headers={"Content-Type": "text/plain"}, raw=b"name=Maya")

    assert json.loads(page.raw)["body"] == "name=Maya"


def test_an_answers_headers_that_could_set_something_for_another_site_are_dropped(account, client, program, standin):
    link = opened(account, client, program)

    page = visit(standin, link)

    assert page.status == 200
    assert page.headers.get("set-cookie") == "mine=1; Path=/; HttpOnly"
    for dropped in ("access-control-allow-origin", "strict-transport-security", "clear-site-data", "x-secret-header"):
        assert dropped not in page.headers


@pytest.mark.parametrize(("to", "kept"), [
    ("/next", "/next"),
    ("https://elsewhere.example/", None),
    ("//elsewhere.example/", None),
    ("http://localhost:{port}/inside?a=1", "/inside?a=1"),
    ("http://localhost:1/inside", None),
], ids=["path", "other-site", "scheme-less", "same-program", "other-port"])
def test_a_redirect_stays_within_the_program(account, client, program, to, kept):
    link = the_link(opened(account, client, program)["id"])

    passed = live.handle(link, item(f"/away?to={to.format(port=program.port)}"))

    assert passed.status == 302
    assert passed.headers.get("Location") == kept


# ── nothing else on this computer ────────────────────────────────────────────


@pytest.mark.parametrize("path", ["http://127.0.0.1:{other}/", "//127.0.0.1:{other}/", "127.0.0.1:{other}/", "",
                                  "/a b", "/a\r\nHost: x", "/#frag"],
                         ids=["absolute", "scheme-less", "authority", "empty", "space", "crlf", "fragment"])
def test_a_request_for_another_port_never_reaches_it(account, client, program, other, path):
    link = the_link(opened(account, client, program)["id"])

    passed = live.handle(link, item(path.format(other=other.port)))

    assert passed.status == 400 and not passed.reached
    assert other.hits() == [] and program.hits() == []


def test_the_relay_connects_only_to_the_links_address_and_port(account, client, program, other, standin, monkeypatch):
    link = opened(account, client, program)
    real = live._connection
    reached = []

    def recording(host, port):
        reached.append((host, port))
        return real(host, port)

    monkeypatch.setattr(live, "_connection", recording)
    for path in ("", f"http:/127.0.0.1:{other.port}/", f"..%2F..%2F:{other.port}"):
        visit(standin, link, path)

    assert set(reached) == {("127.0.0.1", program.port)}
    assert other.hits() == []


@pytest.mark.parametrize("named", [{"Host": "elsewhere.example"}, {"host": "127.0.0.1:9119"},
                                   {"X-Forwarded-Host": "elsewhere.example"}, {"Forwarded": "host=elsewhere.example"}],
                         ids=["host", "host-lower", "x-forwarded-host", "forwarded"])
def test_a_request_with_a_changed_host_name_is_refused(account, client, program, named):
    link = the_link(opened(account, client, program)["id"])

    passed = live.handle(link, item(headers=named))

    assert passed.status == 400 and not passed.reached
    assert program.hits() == []


def test_a_changed_host_name_through_the_relay_is_refused(account, client, program, standin):
    link = opened(account, client, program)

    page = visit(standin, link, headers={"X-Forwarded-Host": "elsewhere.example"})

    assert page.status == 400
    assert program.hits() == []


@pytest.mark.parametrize("bad", [
    {"method": "CONNECT"}, {"method": "TRACE"}, {"method": None}, {"headers": []}, {"headers": {"A": "x\ny"}},
    {"headers": {"Bad Name": "x"}}, {"body": "not base64!"}, {"body": 5}, {"path": 7},
], ids=["connect", "trace", "no-method", "list-headers", "two-line", "bad-name", "not-b64", "num-body", "num-path"])
def test_a_request_that_cannot_be_read_whole_is_refused(account, client, program, bad):
    link = the_link(opened(account, client, program)["id"])

    passed = live.handle(link, {**item(), **bad})

    assert passed.status == 400 and not passed.reached
    assert program.hits() == []


def test_another_program_on_the_port_after_the_start_gets_nothing(account, client, program, monkeypatch):
    link = the_link(opened(account, client, program)["id"])
    monkeypatch.setattr(live, "_listeners", lambda port: [a_listener(pid=program.proc.pid + 1, name=program.name)])

    passed = live.handle(link, item())

    assert passed.status == 502 and not passed.reached
    assert program.hits() == []


def test_start_refuses_when_the_program_is_not_the_one_shown(account, client, program, sent):
    with pytest.raises(online.Problem) as refused:
        live.start(account, client, port=program.port, program="node-but-not", hours=2, password=PASSWORD)

    assert str(refused.value) == live.NOT_SHOWN
    assert opens(sent) == []


@pytest.mark.parametrize(("field", "value"), [("hours", 3), ("hours", "2"), ("password", "short"),
                                              ("password", " padded-pass "), ("password", "two\nlines!"),
                                              ("title", "a\nb"), ("title", "x" * 201)],
                         ids=["hours-3", "hours-text", "pw-short", "pw-padded", "pw-two-lines", "title-lines", "title-long"])
def test_what_cannot_be_read_opens_nothing(account, client, program, sent, field, value):
    kw = {"port": program.port, "program": program.name, "hours": 2, "password": PASSWORD, field: value}

    with pytest.raises(online.Problem):
        live.start(account, client, **kw)
    assert opens(sent) == []


def test_the_ticket_is_never_shown(account, client, program):
    link = opened(account, client, program)
    ticket = the_link(link["id"])._ticket

    assert ticket.startswith("live_")
    assert ticket not in json.dumps(link) and ticket not in json.dumps(live.running())
    assert ticket not in repr(the_link(link["id"]))


# ── how it ends ──────────────────────────────────────────────────────────────


def test_after_the_end_time_nothing_is_passed_on_and_the_link_closes(account, client, program, standin, monkeypatch):
    link = opened(account, client, program, hours=1)
    held = the_link(link["id"])
    later = time.monotonic() + 3600 + 1
    monkeypatch.setattr(live, "_clock", lambda: later)

    passed = live.handle(held, item())

    assert passed.status == 410 and not passed.reached
    assert wait_until(lambda: visit(standin, link).status == 410)
    assert program.hits() == []
    assert live.running() == []


def test_stop_now_refuses_within_5_seconds(account, client, program, standin):
    link = opened(account, client, program)
    held = the_link(link["id"])
    assert visit(standin, link).status == 200

    began = time.monotonic()
    live.stop(account, link["id"])

    assert visit(standin, link).status == 410
    assert wait_until(lambda: not any(worker.is_alive() for worker in held._workers), within=live.STOP_WITHIN_S)
    assert time.monotonic() - began < live.STOP_WITHIN_S
    assert live.handle(held, item()).status == 410
    assert program.hits() == ["/"]
    assert live.running() == []


def test_stop_now_holds_here_even_when_the_service_cannot_be_reached(account, client, program, monkeypatch):
    link = opened(account, client, program)
    held = the_link(link["id"])

    def unreachable(work):
        raise online.Problem("unreachable", online.UNREACHABLE)

    monkeypatch.setattr(account, "call", unreachable)
    with pytest.raises(online.Problem):
        live.stop(account, link["id"])

    assert live.handle(held, item()).status == 410
    assert program.hits() == []


def test_on_free_a_second_live_link_is_refused(account, client, program, sent):
    opened(account, client, program)

    with pytest.raises(online.Problem) as refused:
        opened(account, client, program)

    assert refused.value.code == "free_limit" and str(refused.value) == live.FREE_LIMIT
    assert len(live.running()) == 1


def test_a_suggested_password_is_one_the_service_takes():
    made = {live.suggest_password() for _ in range(50)}

    assert len(made) > 40
    assert all(live.PASSWORD_MIN <= len(one) <= live.PASSWORD_MAX and one.count("-") == 2 for one in made)


# ── an Agent's request is a send ─────────────────────────────────────────────


@pytest.fixture
def frank(root, monkeypatch, store):
    home = root / "profiles" / "frank"
    home.mkdir(parents=True)
    monkeypatch.setattr(guard, "_home", lambda: home)
    monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)
    monkeypatch.setattr(guard, "_unattended", lambda: False)
    monkeypatch.setattr(guard, "_approvals_off", lambda: False)
    monkeypatch.setitem(sys.modules, "agent.redact", types.SimpleNamespace(redact_sensitive_text=lambda text, **_: text))
    return "frank"


def test_an_agents_live_link_waits_for_the_yes_on_a_card_naming_port_and_program(frank, account, client, program,
                                                                                    standin, sent, store):
    args = {"port": program.port, "program": program.name, "hours": 2, "title": "Demo"}

    answer = guard.before_tool(tool_name=live.TOOL_NAME, args=args, tool_call_id="t1", session_id="s1")

    assert answer["action"] == "approve"
    assert f"localhost:{program.port}, run by {program.name}, for 2 hours" in answer["message"]
    [request] = books_part.Books(store).requests(waiting=True)
    assert (request.kind, request.tool, request.agent) == ("live", live.TOOL_NAME, "frank")
    assert f"localhost:{program.port}" in request.detail["body"] and program.name in request.detail["body"]
    assert sent == []

    said = json.loads(live.use_tool(store, "frank", args, account=account, client=client))  # the yes

    assert said["ok"] is True and said["shows"] == f"localhost:{program.port}, run by {program.name}"
    assert visit(standin, said, password=said["password"]).status == 200


@pytest.mark.parametrize("args", [{"port": 5173, "hours": 2}, {"port": "5173", "program": "node", "hours": 2},
                                  {"port": 5173, "program": "node", "hours": 3},
                                  {"port": 5173, "program": "node\nrun by something else", "hours": 2}],
                         ids=["no-program", "text-port", "hours-3", "two-line-program"])
def test_a_card_that_cannot_name_port_program_and_hours_cannot_be_approved(frank, account, client, store, sent, args):
    send = outside.classify(live.TOOL_NAME, args)

    assert send.kind == "live" and outside.summary(send).startswith(outside.LIVE_NOT_WHOLE[:30])
    said = json.loads(live.use_tool(store, "frank", args, account=account, client=client))
    assert said == {"ok": False, "error": outside.LIVE_NOT_WHOLE_REFUSED}
    assert opens(sent) == []


def test_an_agent_naming_another_program_than_the_one_on_the_port_opens_nothing(frank, account, client, program, store, sent):
    said = json.loads(live.use_tool(store, "frank", {"port": program.port, "program": "node", "hours": 2},
                                    account=account, client=client))

    assert said == {"ok": False, "error": live.NOT_SHOWN}
    assert opens(sent) == []


def test_an_agent_cannot_show_the_engines_port(frank, account, client, engine_port, store, sent):
    args = {"port": engine_port.server_address[1], "program": "python", "hours": 1}

    said = json.loads(live.use_tool(store, "frank", args, account=account, client=client))

    assert said == {"ok": False, "error": live.ENGINE_PORT}
    assert opens(sent) == [] and engine_port.handler.hits == 0


def test_an_agents_live_link_in_a_task_is_refused(frank, store, monkeypatch, sent):
    monkeypatch.setenv("HERMES_KANBAN_TASK", "task-1")

    answer = guard.before_tool(tool_name=live.TOOL_NAME, args={"port": 5173, "program": "node", "hours": 1},
                               tool_call_id="t1", session_id="s1")

    assert answer["action"] == "block"
    assert sent == []


def test_the_brain_offers_the_tool():
    addon = sys.modules["joybot_addon"]

    assert live.LIVE_TOOL["name"] == outside.LIVE_TOOL_NAME == "show_live"
    assert "show_live" in [one["name"] for one in addon.BrainProvider.get_tool_schemas(None)]


# ── the doors under /online/live ─────────────────────────────────────────────


@pytest.fixture
def doors(root, monkeypatch, account, vault, client):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from test_api import load_api

    api = load_api()
    monkeypatch.setenv("HERMES_HOME", str(root))
    monkeypatch.setattr(api._part("online"), "account_vault", lambda: vault)
    door_live = api._part("live")
    monkeypatch.setattr(door_live, "_OPEN", {})
    monkeypatch.setattr(door_live, "WAIT_S", 1.0)
    app = FastAPI()
    app.include_router(api.router, prefix="/api/plugins/joybot")
    with TestClient(app) as started:
        started.base_url = str(started.base_url) + "/api/plugins/joybot"
        started.live = door_live
        yield started
    for link in list(door_live._OPEN.values()):
        link._stopped.set()


def test_the_doors_name_the_program_start_list_and_stop(doors, program, standin):
    shown = doors.get("/online/live/target", params={"port": program.port})
    assert shown.status_code == 200
    assert shown.json()["program"] == program.name and shown.json()["address"] == f"localhost:{program.port}"
    assert live.PASSWORD_MIN <= len(shown.json()["password"]) <= live.PASSWORD_MAX

    started = doors.post("/online/live/start", json={"port": program.port, "program": program.name, "hours": 2,
                                                     "password": PASSWORD, "title": "Demo"})
    assert started.status_code == 200, started.text
    link = started.json()["live"]
    assert (link["port"], link["program"], link["password"]) == (program.port, program.name, PASSWORD)
    assert "ticket" not in started.text
    assert visit(standin, link).status == 200

    assert [one["id"] for one in doors.get("/online/live").json()["live"]] == [link["id"]]

    stopped = doors.post(f"/online/live/{link['id']}/stop")
    assert stopped.status_code == 200 and stopped.json() == {"done": True}
    assert visit(standin, link).status == 410
    assert doors.get("/online/live").json()["live"] == []


def test_the_target_door_refuses_the_engines_port(doors, engine_port):
    answer = doors.get("/online/live/target", params={"port": engine_port.server_address[1]})

    assert answer.status_code == 422 and answer.json()["detail"] == live.ENGINE_PORT


@pytest.mark.parametrize("payload", [{"port": 5173}, {"port": 5173, "program": "node", "hours": 2, "password": PASSWORD,
                                                      "other": 1}, []],
                         ids=["missing", "unknown", "list"])
def test_the_start_door_refuses_what_it_cannot_read(doors, payload, sent):
    answer = doors.post("/online/live/start", json=payload)

    assert answer.status_code == 422
    assert opens(sent) == []


def test_every_live_door_has_the_callers_check(doors):
    from test_api import load_api

    api = load_api()
    paths = {route.path for route in api.router.routes if "/online/live" in getattr(route, "path", "")}
    assert paths == {"/online/live", "/online/live/target", "/online/live/start", "/online/live/{link_id}/stop"}
    assert any(getattr(dep.dependency, "__name__", "") == "_from_the_app" for dep in api.router.dependencies)
