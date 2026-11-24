"""Publishing a copy (stage 7, phase 10, brief 111): files of a Workspace's folder, online at a link anyone can open.

The one rule: **what is checked is what is sent.** `check` has `secretscan.pack` pack the chosen files and
check the packed bytes, and holds the `Packed` here, in this process's memory, under a random id. `publish`
and `update` send exactly that pack's bytes, unpacked from `Packed.data` into the contract's `files`;
nothing is read from the folder at the send. So a file changed after the check is not what is sent; to
send the change, the files are checked again. A pack is held for HELD_FOR_S, MOST_HELD at a time (the
oldest goes first), and once sent it is dropped. A pack with a finding has no bytes and cannot be sent.

**Letting a finding through** is the Owner's alone, one finding per call: `check_again(check_id, waive=id)`
checks the same files again with what that check let through and one more id, which must be a finding that
check showed and that only looks like a secret (`secretscan.WAIVABLE`; never a Vault value). `check` itself
lets nothing through, and an Agent's tool cannot reach `check_again`.

**The title** is sent in the one-line form the Approval card shows (`outside.publish_title`) and is
key-checked (`secretscan.check_text`) before anything is sent; any finding refuses. A file's name is
key-checked by the pack itself.

**What the dialog is shown** (`shown`): the files and their size, what was left out, every finding in
the key check's own sentence with its file and line, and the names the web copy cannot hold. Never a value.

**An Agent's publish** is the tool `publish_copy` (`PUBLISH_TOOL`, handled by `use_tool`). `outside.py`
reads it as a send, so the guard asks the Owner on the Approvals screen and nothing runs before the yes.
At the yes the files are packed and checked then, and any finding refuses: nothing is sent, and the
Agent is told each file, line and kind in plain words. The yes counts only for what the card showed: an
Agent names files one by one (never a folder or the whole folder), and nothing is sent unless the pack
holds exactly the names the card listed; a call whose files the card could not list whole
(`outside.publish_shown_whole`), or whose title the card would show otherwise than it is sent, is refused.
A file changed between the card and the yes goes as it is at the yes, after the key check. An Agent publishes only from a Workspace it is a
Member of, and updates only a link published from that Workspace.

**The account** is phase 9's `online.Account`: every call is `account.call(work)`, with `work(client,
token)`, so the token is never seen here, and a sign-in the service ended is forgotten by `online.py`.
`account_for(store)` makes the account the doors and the tool use.

**Which folder a link came from** is kept in the store's settings (`LINK_KEY` + the link's id: the
Workspace and the chosen paths), so Update knows which link is this folder's. The links themselves are
the service's (`links`).

For phase 11 (live links) and the screens: the doors are under `/online/links` in `plugin_api.py`;
`links(account)` gives the published links and the live ones the service lists.
"""

from __future__ import annotations

import base64
import json
import os
import re
import secrets
import threading
import time
from collections import OrderedDict
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import online
from . import outside
from . import secretscan as scan
from .access import writable_for

TOOL_NAME = outside.PUBLISH_TOOL_NAME
HELD_FOR_S = 600.0
"""How long a checked pack is held for its send."""
MOST_HELD = 4
"""The most packs held at once: each may be 25 MB."""
MOST_FILES = 2000
"""The contract's most files in one copy."""
TITLE_MAX = 200
LINK_KEY = "publish.link:"

CHECK_AGAIN = "Check the files again before publishing: what was checked is no longer held. Nothing was sent."
FINDINGS = "Publish is off: the key check found something in these files. Nothing was sent."
NAMES = "Some file names cannot go on the web as they are. Rename them, then check again. Nothing was sent."
EMPTY = "There is nothing to publish here."
TOO_MANY = f"A published copy holds {MOST_FILES} files at most. Choose fewer, then check again."
TITLE = f"Give the copy a title of one line, {TITLE_MAX} characters at most."
FREE_LIMIT = "On Free you have 3 published links. Take one down, or get Pro."
NOT_THIS_WORKSPACES = "That link was not published from this Workspace, so it was not changed."
SHORT_NAME = ("A file is named by a short form Windows makes (a ~ and a digit, like PROGRA~1), which can stand for"
              " another file, so nothing was sent. Name each file by its full name.")
_SHORT_NAME = re.compile(r"~\d")
"""A part of a path that may be a Windows short name: a tilde, then a digit."""
TITLE_SECRET = "The title looks like it holds a key or a password, so nothing was sent. Change the title."
TITLE_NOT_SHOWN = ("The Approval card could not show this title as it would be sent, so nothing was sent. Choose"
                   " a plainer title.")
ONE_AT_A_TIME = "Let one finding through at a time."
NOT_WAIVABLE = "Only a finding this check showed, that only looks like a secret, can be let through."
MOST_RECORDS = 32
"""How many checks are remembered (without their bytes) so the next one keeps what the Owner let through."""

_SEGMENT = re.compile(r"[A-Za-z0-9._ ()@+,=~-]{1,120}")
"""A part of a file's path, as the contract's `files` takes it."""
_LINK_ID = re.compile(r"[A-Za-z0-9_-]{1,128}")
_URL = re.compile(r"https?://[!-~]{1,2000}")


def _clock() -> float:
    return time.monotonic()


@dataclass(frozen=True)
class Checked:
    """The answer of `check`: what was packed and what stands in the way."""

    id: str
    findings: tuple[scan.Finding, ...]
    files: int
    size: int
    left_out: tuple[str, ...]
    names: tuple[str, ...] = ()
    """Paths the contract's `files` cannot carry."""
    problem: str = ""
    """'' or one of 'findings', 'names', 'empty', 'too_many': why it cannot be sent."""
    chosen: tuple[str, ...] | None = None
    """What was chosen in the folder; None for all of it."""
    workspace_id: int | None = None
    """The Workspace whose folder it is, when the caller said; kept with the link for Update."""
    waived: tuple[str, ...] = ()
    """The findings the Owner let through, one per call of `check_again`."""
    folder: str = ""

    @property
    def ok(self) -> bool:
        return not self.problem


_HELD: OrderedDict[str, tuple[float, Checked, bytes | None]] = OrderedDict()
_HELD_LOCK = threading.Lock()
_RECORDS: OrderedDict[str, tuple[float, Checked, scan.VaultMatch | None]] = OrderedDict()
"""Each check, without its bytes, and the Vault's match call it used, for `check_again` and the title. A
record lasts as long as its pack would (HELD_FOR_S), sent or not."""


def _bad_names(paths: Iterable[str]) -> tuple[str, ...]:
    bad, seen = [], set()
    for path in paths:
        parts = path.split("/")
        if (any(part in (".", "..") or not _SEGMENT.fullmatch(part) or part.endswith((" ", ".")) for part in parts)
                or path.casefold() in seen):
            bad.append(path)
        seen.add(path.casefold())
    return tuple(bad)


def check(folder: str | Path, chosen: str | Iterable[str] | None = None, *,
          vault_match: scan.VaultMatch | None = None, workspace_id: int | None = None) -> Checked:
    """Packs and checks the chosen files of `folder` (all of it when none are chosen), and holds the pack
    for `publish` or `update`. Nothing is let through here. A chosen name out of the folder raises
    ValueError (secretscan's)."""
    return _check(folder, chosen, (), vault_match, workspace_id)


def check_again(check_id: object, *, waive: object = None) -> Checked:
    """The same files checked again, with what `check_id` let through and, with `waive`, one more finding:
    one that check showed and that only looks like a secret. Anything else is refused."""
    with _HELD_LOCK:
        _drop_old()
        record = _RECORDS.get(check_id) if isinstance(check_id, str) else None
    if record is None:
        raise online.Problem("check_again", CHECK_AGAIN)
    _at, before, vault_match = record
    waived = before.waived
    if waive is not None:
        if not isinstance(waive, str):
            raise online.Problem("one_at_a_time", ONE_AT_A_TIME)
        if not any(finding.id == waive and finding.waivable and finding.kind in scan.WAIVABLE
                   for finding in before.findings):
            raise online.Problem("not_waivable", NOT_WAIVABLE)
        waived = (*waived, waive)
    return _check(before.folder, before.chosen, waived, vault_match, before.workspace_id)


def _check(folder, chosen, waived: tuple[str, ...], vault_match, workspace_id) -> Checked:
    if isinstance(chosen, str):
        chosen = [chosen]
    chosen = None if chosen is None else tuple(chosen)
    if chosen is not None and not all(isinstance(name, str) for name in chosen):
        raise ValueError("Name the files as paths inside the folder.")
    packed = scan.pack(folder, chosen, vault_match=vault_match, waived=list(waived))
    names: tuple[str, ...] = ()
    problem = ""
    if not packed.ok:
        problem = "findings"
    else:
        paths = list(scan.unpacked(packed.data))
        names = _bad_names(paths)
        problem = ("empty" if not paths else "too_many" if len(paths) > MOST_FILES else "names" if names else "")
    checked = Checked(secrets.token_urlsafe(18), packed.findings, packed.files, packed.size, packed.left_out,
                      names, problem, chosen, workspace_id, tuple(waived), os.fspath(folder))
    with _HELD_LOCK:
        _drop_old()
        _HELD[checked.id] = (_clock(), checked, packed.data if checked.ok else None)
        while len(_HELD) > MOST_HELD:
            _HELD.popitem(last=False)
        _RECORDS[checked.id] = (_clock(), checked, vault_match)
        while len(_RECORDS) > MOST_RECORDS:
            _RECORDS.popitem(last=False)
    return checked


def _vault_match_of(check_id: object) -> scan.VaultMatch | None:
    with _HELD_LOCK:
        _drop_old()
        record = _RECORDS.get(check_id) if isinstance(check_id, str) else None
    return record[2] if record else None


def _drop_old() -> None:
    """Packs and their records end together, HELD_FOR_S after the check."""
    now = _clock()
    for kept in (_HELD, _RECORDS):
        for key in [key for key, (at, *_rest) in kept.items() if now - at > HELD_FOR_S]:
            del kept[key]


_SENTENCES = {"findings": FINDINGS, "names": NAMES, "empty": EMPTY, "too_many": TOO_MANY}


@contextmanager
def _sending(check_id: object) -> Iterator[tuple[Checked, list[dict]]]:
    """The contract's `files` of a held pack that may be sent, or a refusal; nothing is read from disk.
    The pack is taken out while it is sent, so two presses send it once, and put back if the send fails."""
    with _HELD_LOCK:
        _drop_old()
        held = _HELD.get(check_id) if isinstance(check_id, str) else None
        if held is None:
            raise online.Problem("check_again", CHECK_AGAIN)
        _at, checked, data = held
        if not checked.ok or data is None:
            problem = checked.problem or "findings"
            raise online.Problem(problem, _SENTENCES.get(problem, FINDINGS))
        del _HELD[check_id]
    files = [{"path": path, "data": base64.b64encode(raw).decode("ascii")} for path, raw in scan.unpacked(data).items()]
    try:
        yield checked, files
    except BaseException:
        with _HELD_LOCK:
            _HELD[check_id] = held
            _HELD.move_to_end(check_id, last=False)
            while len(_HELD) > MOST_HELD:
                _HELD.popitem(last=False)
        raise


def shown(checked: Checked) -> dict:
    """What the dialog shows of a check. Never a value."""
    return {
        "check": checked.id, "ok": checked.ok, "files": checked.files, "size": checked.size,
        "left_out": list(checked.left_out), "names": list(checked.names),
        "findings": [finding.as_dict() for finding in checked.findings],
        "sentence": _SENTENCES.get(checked.problem, "") if checked.problem else "",
    }


# ── the service ──────────────────────────────────────────────────────────────


def _title(title: object, vault_match: scan.VaultMatch | None = None) -> str:
    """The title as it is sent, which is as the Approval card shows it; key-checked, and refused on any finding."""
    if (not isinstance(title, str) or not title.strip() or len(title) > TITLE_MAX or not title.isprintable()):
        raise online.Problem("title", TITLE)
    sent = outside.publish_title(title)
    if scan.check_text("title", sent, vault_match):
        raise online.Problem("title_secret", TITLE_SECRET)
    return sent


def _link_id(link_id: object) -> str:
    if not isinstance(link_id, str) or not _LINK_ID.fullmatch(link_id):
        raise online.Problem("not_in_contract", online.NOT_IN_CONTRACT)
    return link_id


def _whole(value: object) -> bool:
    return type(value) is int and value >= 0


def _link(answer: object) -> dict:
    """A link as the contract gives it, each field of its type; anything else cannot be read."""
    if not isinstance(answer, dict):
        raise online.Problem("unreadable", online.UNREADABLE)
    link = {name: answer.get(name) for name in ("id", "title", "url", "size", "files", "created_at", "updated_at")}
    if (not isinstance(link["id"], str) or not _LINK_ID.fullmatch(link["id"])
            or not isinstance(link["title"], str) or len(link["title"]) > TITLE_MAX
            or not isinstance(link["url"], str) or not _URL.fullmatch(link["url"])
            or not all(_whole(link[name]) for name in ("size", "files", "created_at", "updated_at"))):
        raise online.Problem("unreadable", online.UNREADABLE)
    return link


def _live(answer: object) -> dict:
    if not isinstance(answer, dict):
        raise online.Problem("unreadable", online.UNREADABLE)
    live = {name: answer.get(name) for name in ("id", "title", "url", "ends_at")}
    if (not isinstance(live["id"], str) or not _LINK_ID.fullmatch(live["id"]) or not isinstance(live["title"], str)
            or not isinstance(live["url"], str) or not _URL.fullmatch(live["url"]) or not _whole(live["ends_at"])):
        raise online.Problem("unreadable", online.UNREADABLE)
    return live


def _calling(account, work):
    try:
        return account.call(work)
    except online.Problem as refused:
        if refused.code == "free_limit":
            worded = online.Problem("free_limit", FREE_LIMIT, status=refused.status, extra=refused.extra)
            worded.sent_with = refused.sent_with
            raise worded from None
        raise


def publish(account, check_id: str, title: object, *, store=None) -> dict:
    """Sends the held pack `check_id` as a new published copy and returns the link. With `store`, and a
    check made for a Workspace, which folder it came from is kept for Update."""
    title = _title(title, _vault_match_of(check_id))
    with _sending(check_id) as (checked, files):
        link = _link(_calling(account, lambda client, token: client.links_publish(token, title, files)))
    if store is not None and checked.workspace_id is not None:
        _keep(store, link["id"], checked.workspace_id, checked.chosen)
    return link


def update(account, link_id: str, check_id: str, *, title: object = None) -> dict:
    """Replaces a published copy with the held pack `check_id`. Files not in it are gone from the copy."""
    link_id = _link_id(link_id)
    title = None if title is None else _title(title, _vault_match_of(check_id))
    with _sending(check_id) as (_checked, files):
        return _link(_calling(account, lambda client, token: client.links_update(token, link_id, files, title=title)))


def take_down(account, link_id: str, *, store=None) -> None:
    """The copy is no longer served."""
    link_id = _link_id(link_id)
    answer = _calling(account, lambda client, token: client.links_delete(token, link_id))
    if not isinstance(answer, dict) or answer.get("done") is not True:
        raise online.Problem("unreadable", online.UNREADABLE)
    if store is not None:
        _books(store).set_setting(LINK_KEY + link_id, None)


def links(account, *, store=None) -> dict:
    """The account's published links (each with the Workspace it was published from, as kept here, or
    None), the live links the service lists, and the limit of published links (None when there is none)."""
    answer = _calling(account, lambda client, token: client.links(token))
    if not isinstance(answer, dict) or not isinstance(answer.get("links"), list) or not isinstance(answer.get("live"), list):
        raise online.Problem("unreadable", online.UNREADABLE)
    published = [_link(one) for one in answer["links"]]
    for link in published:
        kept = kept_link(store, link["id"]) if store is not None else None
        link["workspace_id"] = kept["workspace_id"] if kept else None
    held = _calling(account, lambda client, token: client.account(token))
    counts = held.get("links") if isinstance(held, dict) else None
    limit = counts.get("published_limit") if isinstance(counts, dict) else "unread"
    if limit is not None and not _whole(limit):
        raise online.Problem("unreadable", online.UNREADABLE)
    return {"links": published, "live": [_live(one) for one in answer["live"]], "published_limit": limit}


def account_for(store) -> online.Account:
    """The account of phase 9 (`online.Account`): its token stays in `online.account_vault()`."""
    return online.Account(online.Client(), online.account_vault(), store)


# ── which folder a link came from ────────────────────────────────────────────


def _books(store):
    from .books import Books

    return Books(store)


def _keep(store, link_id: str, workspace_id: int, chosen: Iterable[str] | None) -> None:
    kept = {"workspace_id": int(workspace_id), "chosen": None if chosen is None else [str(one) for one in chosen]}
    _books(store).set_setting(LINK_KEY + link_id, json.dumps(kept))


def kept_link(store, link_id: str) -> dict | None:
    """The Workspace and the chosen paths a link was published from, or None."""
    raw = _books(store).setting(LINK_KEY + link_id)
    try:
        kept = json.loads(raw) if raw else None
    except ValueError:
        return None
    if not isinstance(kept, dict) or type(kept.get("workspace_id")) is not int:
        return None
    chosen = kept.get("chosen")
    if chosen is not None and not (isinstance(chosen, list) and all(isinstance(one, str) for one in chosen)):
        return None
    return {"workspace_id": kept["workspace_id"], "chosen": chosen}


def links_of(store, workspace_id: int) -> list[str]:
    """The ids of the links published from that Workspace, as kept here."""
    ids = []
    for (key,) in store.read("SELECT key FROM settings WHERE key LIKE ? ORDER BY key", (LINK_KEY + "%",)):
        link_id = key[len(LINK_KEY):]
        kept = kept_link(store, link_id)
        if kept is not None and kept["workspace_id"] == workspace_id:
            ids.append(link_id)
    return ids


# ── an Agent's publish ───────────────────────────────────────────────────────

PUBLISH_TOOL = {
    "name": TOOL_NAME,
    "description": (
        "Publish a copy of files you name one by one from your Workspace's folder (not folders) at a link anyone "
        "can open, or update a copy you published from it. The Owner is asked first. Joyfillia checks the files for keys and passwords when it "
        "sends them; if it finds one, nothing is sent and you are told where: remove it, then ask again."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "workspace": {"type": "string", "description": "The Workspace's name. Needed when you are in several."},
            "files": {"type": "array", "items": {"type": "string"},
                      "description": "Each file by its path inside the Workspace's folder, one by one. Not folders."},
            "title": {"type": "string", "description": "A short title for the copy."},
            "link": {"type": "string", "description": "The id of a link published from this Workspace, to update it."},
        },
        "required": ["title", "files"],
    },
}


def _tool_answer(**fields: Any) -> str:
    return json.dumps(fields, ensure_ascii=False)


def _refusal(error: str) -> str:
    return _tool_answer(ok=False, error=error)


def _agents_workspace(store, agent: str, named: object):
    workspaces = store.workspaces()
    mine = [w for w in workspaces if w.id in writable_for(agent, workspaces).workspace_ids]
    wanted = named.strip().lower() if isinstance(named, str) else ""
    if wanted:
        mine = [w for w in mine if w.name.strip().lower() == wanted]
    if len(mine) != 1:
        raise PermissionError("Name one Workspace you are a Member of." if not wanted or not mine
                              else "Name the Workspace by its full name.")
    if not mine[0].folder:
        raise PermissionError("That Workspace has no folder yet.")
    return mine[0]


MOST_NAMED = 64
"""The longest path of a Workspace's file the Agent's refusal names; a longer one is "a file"."""
_PLAIN_PART = re.compile(r"[A-Za-z0-9._~-]{1,100}")


def _named(path: str, instead: str) -> str:
    """The one way a refusal to the Agent speaks a file's name: only when it is at most MOST_NAMED characters and
    every part is letters, digits and . _ ~ - (no space, so never a sentence); otherwise `instead`. A file's or an
    archive member's name, written as a sentence, can never speak as Joyfillia (brief 151, the same rule as
    `plugin_shelf._word` for a path)."""
    plain = bool(path) and len(path) <= MOST_NAMED and all(_PLAIN_PART.fullmatch(part) for part in path.split("/"))
    return path if plain else instead


def _finding_words(finding: scan.Finding) -> str:
    where = _named(finding.path, "a file") if finding.path else "the files"
    if finding.inside:
        where += f" ({_named(finding.inside, 'a file inside it')})"
    if finding.line:
        where += f", line {finding.line}"
    return f"{finding.sentence} In {where}."


def _packed_paths(check_id: str) -> list[str]:
    """The paths in a held pack, as they would be sent; none when it is not held."""
    with _HELD_LOCK:
        held = _HELD.get(check_id)
    return list(scan.unpacked(held[2])) if held and held[2] is not None else []


def _sent(check_id: str) -> None:
    with _HELD_LOCK:
        _HELD.pop(check_id, None)


def _card_redactor():
    """The engine's way of hiding secrets, as the guard uses it for the card; without it, nothing is shown."""
    try:
        from agent.redact import redact_sensitive_text
    except Exception:
        return lambda _text: outside.UNCHECKED
    return lambda text: redact_sensitive_text(text, force=True)


def use_tool(store, agent: str, args: object, *, account=None) -> str:
    """The Agent's `publish_copy`, run after the Owner's yes. Packs and checks now; any finding refuses."""
    args = args if isinstance(args, dict) else {}
    if args.get("files") is None:
        return _refusal(outside.PUBLISH_FILES_ONLY)  # an Agent names files one by one: never a whole folder
    if not outside.publish_shown_whole(args):
        return _refusal(outside.PUBLISH_FROM_DIALOG)  # the Owner's yes was on a card that did not list every file
    try:
        workspace = _agents_workspace(store, agent, args.get("workspace"))
        files = args.get("files")
        if files is not None and not (isinstance(files, list) and files and all(isinstance(f, str) for f in files)):
            raise ValueError("Name the files as a list of paths inside the Workspace's folder.")
        if any(_SHORT_NAME.search(part) for name in files for part in name.replace("\\", "/").split("/")):
            return _refusal(SHORT_NAME)
        link_id = outside.publish_link(args)  # read as the card read it: a link of only quotes is a new copy
        if link_id is not None:
            kept = kept_link(store, link_id) if isinstance(link_id, str) and _LINK_ID.fullmatch(link_id) else None
            if kept is None or kept["workspace_id"] != workspace.id:
                return _refusal(NOT_THIS_WORKSPACES)
        title = _title(args.get("title"))
        if outside.publish_card_subject(args.get("title"), _card_redactor()) != title:
            return _refusal(TITLE_NOT_SHOWN)  # the Owner's yes was on another title than the one that would go
        # `check`, never `check_again`: an Agent never lets a finding through.
        checked = check(workspace.folder, files, workspace_id=workspace.id)
        if not checked.ok:
            words = [_SENTENCES.get(checked.problem, FINDINGS)]
            words += [_finding_words(finding) for finding in checked.findings]
            words += [
                f"This name cannot go on the web: {_named(name, '')}." if _named(name, "") else "A file's name cannot go on the web."
                for name in checked.names
            ]
            return _refusal(" ".join(words))
        if set(_packed_paths(checked.id)) != set(outside.publish_names(files) or ()):
            _sent(checked.id)  # a folder, or a name left out: not what the card listed, and never sent
            return _refusal(outside.PUBLISH_FILES_ONLY)
        account = account if account is not None else account_for(store)
        if link_id is not None:
            link = update(account, link_id, checked.id, title=title)
        else:
            link = publish(account, checked.id, title, store=store)
    except (PermissionError, ValueError) as refused:
        return _refusal(str(refused))
    except online.Problem as refused:
        return _refusal(str(refused))
    return _tool_answer(ok=True, id=link["id"], url=link["url"], files=link["files"], size=link["size"])
