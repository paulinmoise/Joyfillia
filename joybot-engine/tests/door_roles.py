"""The real programs of test_door.py (brief 254): each runs as a process of its own.

    engine [--open]          a stand-in for the engine's web app, guarded by the add-on's door, on 127.0.0.1 at a port
                             Windows picks; prints the port; stops cleanly when its standard input closes. --open: the
                             Vault's folder is taken as open to Low.
    call URL [METHOD]        one request; the key, if any, is the first line of standard input
    hidden ROLE ...          the same, or `app`, from a program whose level the engine cannot read (its own process
                             shut to every other program, as Electron's own processes are above Medium)
    app URL FOLDER PY        as the app does: a call with no key; on the door's refusal naming an id, the helper
                             (`PY -I door.py`) once, then the call once more with the key it gave
    stand-in PORT ID         listens on PORT and answers every call with the door's refusal naming ID; prints the
                             names of the headers it was sent
    peek FOLDER              tries to list FOLDER and open each file in it

Every answer is one line of JSON on standard output. No key is ever printed: only whether one was held or seen.
"""


import json
import os
import socket
import sys
import urllib.error
import urllib.request
from pathlib import Path

ADDON = Path(__file__).resolve().parents[1] / "addon" / "joybot"
SENTENCE = "Joyfillia's own settings can be changed only from the app."


def hide() -> None:
    """Shut this process to every other program: an empty list of who may open it."""
    import ctypes
    from ctypes import wintypes as w

    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = w.HANDLE
    advapi32.InitializeAcl.argtypes = [ctypes.c_void_p, w.DWORD, w.DWORD]
    advapi32.SetSecurityInfo.argtypes = [w.HANDLE, ctypes.c_int, w.DWORD, ctypes.c_void_p, ctypes.c_void_p,
                                         ctypes.c_void_p, ctypes.c_void_p]
    acl = ctypes.create_string_buffer(64)
    if not advapi32.InitializeAcl(acl, 64, 2):
        raise ctypes.WinError(ctypes.get_last_error())
    if advapi32.SetSecurityInfo(kernel32.GetCurrentProcess(), 6, 0x4, None, None, acl, None):  # kernel object; DACL
        raise ctypes.WinError(ctypes.get_last_error())


def at_medium(argv: list[str]) -> int:
    """Start argv at Medium, where the real engine runs (its Python lies in the data folder, labelled Medium), with
    this program's standard handles; wait. From a shell at High a test engine would otherwise run at High, which
    reads a caller that shut itself."""
    import ctypes
    import subprocess
    from ctypes import wintypes as w

    class Label(ctypes.Structure):
        _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", w.DWORD)]

    class StartupInfo(ctypes.Structure):
        _fields_ = [("cb", w.DWORD), ("lpReserved", w.LPWSTR), ("lpDesktop", w.LPWSTR), ("lpTitle", w.LPWSTR),
                    ("dwX", w.DWORD), ("dwY", w.DWORD), ("dwXSize", w.DWORD), ("dwYSize", w.DWORD),
                    ("dwXCountChars", w.DWORD), ("dwYCountChars", w.DWORD), ("dwFillAttribute", w.DWORD),
                    ("dwFlags", w.DWORD), ("wShowWindow", w.WORD), ("cbReserved2", w.WORD),
                    ("lpReserved2", ctypes.c_void_p), ("hStdInput", w.HANDLE), ("hStdOutput", w.HANDLE),
                    ("hStdError", w.HANDLE)]

    class ProcessInformation(ctypes.Structure):
        _fields_ = [("hProcess", w.HANDLE), ("hThread", w.HANDLE), ("dwProcessId", w.DWORD), ("dwThreadId", w.DWORD)]

    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = w.HANDLE
    kernel32.GetStdHandle.restype = w.HANDLE
    kernel32.GetStdHandle.argtypes = [w.DWORD]
    kernel32.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
    kernel32.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
    advapi32.OpenProcessToken.argtypes = [w.HANDLE, w.DWORD, ctypes.POINTER(w.HANDLE)]
    advapi32.CreateRestrictedToken.argtypes = [w.HANDLE, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, ctypes.c_void_p,
                                               w.DWORD, ctypes.c_void_p, ctypes.POINTER(w.HANDLE)]
    advapi32.ConvertStringSidToSidW.argtypes = [w.LPCWSTR, ctypes.POINTER(ctypes.c_void_p)]
    advapi32.GetLengthSid.argtypes = [ctypes.c_void_p]
    advapi32.SetTokenInformation.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
    advapi32.CreateProcessAsUserW.argtypes = [w.HANDLE, w.LPCWSTR, w.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, w.BOOL,
                                              w.DWORD, ctypes.c_void_p, w.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p]

    def check(ok) -> None:
        if not ok:
            raise ctypes.WinError(ctypes.get_last_error())

    own, token, sid = w.HANDLE(), w.HANDLE(), ctypes.c_void_p()
    check(advapi32.OpenProcessToken(kernel32.GetCurrentProcess(), 0x1 | 0x2 | 0x8 | 0x80, ctypes.byref(own)))
    check(advapi32.CreateRestrictedToken(own, 0, 0, None, 0, None, 0, None, ctypes.byref(token)))
    check(advapi32.ConvertStringSidToSidW("S-1-16-8192", ctypes.byref(sid)))
    label = Label(sid, 0x20)
    check(advapi32.SetTokenInformation(token, 25, ctypes.byref(label), ctypes.sizeof(label) + advapi32.GetLengthSid(sid)))
    info = StartupInfo()
    info.cb = ctypes.sizeof(info)
    info.dwFlags = 0x100  # STARTF_USESTDHANDLES
    info.hStdInput, info.hStdOutput, info.hStdError = (kernel32.GetStdHandle(n) for n in (0xFFFFFFF6, 0xFFFFFFF5, 0xFFFFFFF4))
    started = ProcessInformation()
    line = ctypes.create_unicode_buffer(subprocess.list2cmdline(argv))
    check(advapi32.CreateProcessAsUserW(token, None, line, None, None, True, 0x400, None, None, ctypes.byref(info),
                                        ctypes.byref(started)))
    kernel32.WaitForSingleObject(started.hProcess, 0xFFFFFFFF)
    code = w.DWORD()
    kernel32.GetExitCodeProcess(started.hProcess, ctypes.byref(code))
    return code.value


def call(url: str, method: str = "GET", key: str | None = None) -> dict:
    request = urllib.request.Request(url, method=method, data=b"{}" if method != "GET" else None)
    if key:
        request.add_header("X-Joyfillia-Door", key)
    try:
        with urllib.request.urlopen(request, timeout=20) as answer:
            status, headers, body = answer.status, answer.headers, answer.read().decode()
    except urllib.error.HTTPError as refused:
        status, headers, body = refused.code, refused.headers, refused.read().decode()
    try:
        parsed = json.loads(body)
    except ValueError:
        parsed = None
    detail = parsed.get("detail") if isinstance(parsed, dict) else None
    return {"status": status, "id": headers.get("x-joyfillia-door-id"), "reason": headers.get("x-joyfillia-door-reason"),
            "door": detail == SENTENCE, "body": parsed if detail != SENTENCE else None}


def helper(python: str, folder: str, door_id: str, port: int) -> dict:
    import subprocess

    asked = json.dumps({"data_folder": folder, "id": door_id, "port": port}) + "\n"
    done = subprocess.run([python, "-I", str(ADDON / "door.py")], input=asked.encode(), capture_output=True,
                          timeout=60, env={"SystemRoot": os.environ.get("SystemRoot", r"C:\Windows")}, check=False)
    return json.loads(done.stdout.decode() or "{}")


def app(url: str, folder: str, python: str, method: str = "GET") -> dict:
    """As the app's main process does: one call, the helper once on the door's refusal, the call once more."""
    port = int(url.split(":")[2].split("/")[0])
    first = call(url, method)
    told = {"statuses": [first["status"]], "helper": None}
    if first["status"] == 403 and first["door"] and first["id"]:
        given = helper(python, folder, first["id"], port)
        told["helper"] = "key" if "key" in given else given.get("refused")
        if "key" in given:
            again = call(url, method, given["key"])
            told["statuses"].append(again["status"])
            told["body"] = again["body"]
    return told


def stand_in(port: int, door_id: str) -> dict:
    from http.server import BaseHTTPRequestHandler, HTTPServer

    seen: list[list[str]] = []

    class Refuse(BaseHTTPRequestHandler):
        def _answer(self) -> None:
            seen.append(sorted(name.lower() for name in self.headers.keys()))
            body = json.dumps({"detail": SENTENCE}).encode()
            self.send_response(403)
            self.send_header("Content-Type", "application/json")
            self.send_header("X-Joyfillia-Door-Id", door_id)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        do_GET = do_POST = _answer

        def log_message(self, *_args) -> None:
            pass

    server = HTTPServer(("127.0.0.1", port), Refuse)
    server.timeout = 1
    print(json.dumps({"listening": True}), flush=True)
    for _ in range(int(os.environ.get("STAND_IN_SECONDS", "30"))):
        server.handle_request()
        if len(seen) >= 2:
            break
    server.server_close()
    return {"seen": seen}


def peek(folder: str) -> dict:
    told = {}
    try:
        names = os.listdir(folder)
        told["list"] = "listed"
    except OSError as error:
        names, told["list"] = [], f"refused {getattr(error, 'winerror', None)}"
    for name in names:
        try:
            with open(os.path.join(folder, name), "rb"):
                told[name] = "opened"
        except OSError as error:
            told[name] = f"refused {getattr(error, 'winerror', None)}"
    return told


def engine(open_to_low: bool) -> None:
    import asyncio
    import importlib.util
    import threading
    import types

    import uvicorn
    from fastapi import FastAPI, Request, WebSocket
    from fastapi.responses import JSONResponse

    spec = importlib.util.spec_from_file_location("brain_api_door_engine", ADDON / "dashboard" / "plugin_api.py")
    api = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = api
    spec.loader.exec_module(api)
    if open_to_low:
        api._part("vault")._shut = lambda folder: False
    app = FastAPI()
    counted = {"posts": 0}

    @app.get("/api/status")
    def status():
        return {"ok": True}

    @app.get("/seen")
    def seen(request: Request):
        return {"header": any(name.lower().startswith("x-joyfillia-door") for name in request.headers.keys())}

    @app.post("/count")
    def count():
        counted["posts"] += 1
        return {"posts": counted["posts"]}

    @app.get("/env")
    def env():
        key = api._DOOR.get("key")
        return {"held": key is not None, "in_environment": bool(key) and any(key in v for v in os.environ.values())}

    @app.get("/names-an-id")
    def names_an_id():
        return JSONResponse({"detail": SENTENCE}, status_code=403,
                            headers={"X-Joyfillia-Door-Id": "0123456789abcdef", "X-Joyfillia-Door-Reason": "unkept"})

    @app.websocket("/api/sock")
    async def sock(ws: WebSocket):
        await ws.accept()
        await ws.send_text(json.dumps({"header": any(n.lower().startswith("x-joyfillia-door") for n in ws.headers.keys())}))
        await ws.close()

    app.include_router(api.router, prefix="/api/plugins/joybot")
    server = types.SimpleNamespace(app=app)
    assert api.guard_the_engine(server) is True
    listener = socket.socket()
    listener.bind(("127.0.0.1", int(os.environ.get("ENGINE_PORT", "0"))))
    running = uvicorn.Server(uvicorn.Config(app, log_level="warning", lifespan="off"))
    thread = threading.Thread(target=lambda: asyncio.run(running.serve(sockets=[listener])), daemon=True)
    thread.start()
    while not running.started:
        thread.join(0.05)
    print(json.dumps({"port": listener.getsockname()[1], "pid": os.getpid()}), flush=True)
    sys.stdin.read()  # until the test closes it: then a clean stop
    running.should_exit = True
    thread.join(10)


def main(argv: list[str]) -> int:
    role, *rest = argv
    if role == "at-medium":
        return at_medium([sys.executable, str(Path(__file__).resolve()), *rest])
    if role == "hidden":
        hide()
        role, *rest = rest
    if role == "engine":
        engine("--open" in rest)
        return 0
    if role == "call":
        key = sys.stdin.readline().strip() or None
        told = call(rest[0], rest[1] if len(rest) > 1 else "GET", key)
    elif role == "app":
        told = app(rest[0], rest[1], rest[2], rest[3] if len(rest) > 3 else "GET")
    elif role == "stand-in":
        told = stand_in(int(rest[0]), rest[1])
    elif role == "peek":
        told = peek(rest[0])
    else:
        raise SystemExit(f"no role {role}")
    print(json.dumps(told), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
