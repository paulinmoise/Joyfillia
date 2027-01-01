"""Puts the Brain add-on, and the setting that selects it, into each Agent's folder.

Hermes looks for a memory add-on inside the data folder of the Agent that is starting,
and every named Agent has a data folder of its own. So the add-on is copied into each
one. Copies, not links: deleting an Agent must never be able to reach the original.
"""

from __future__ import annotations

import copy
import hashlib
import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable

ADDON_NAME = "joybot"
"""The add-on's folder name, the name Hermes selects it by, and the name of its web API."""

_NOT_PART_OF_THE_ADDON = ("__pycache__",)


def brain_root(hermes_home: str | Path) -> Path:
    """The data folder all Agents share, given any one Agent's own folder."""
    home = Path(hermes_home)
    if home.parent.name == "profiles" and home.parent.parent != home.parent:
        return home.parent.parent
    return home


def _is_agent(home: Path) -> bool:
    """Hermes's own rule for which folder under `profiles` is a live profile: a valid id, one of
    its identity files inside, and no deletion marker. Writing settings into any other folder
    would turn a half-made or half-deleted one into an Agent that shows in the roster."""
    from hermes_constants import PROFILE_ID_RE, named_profile_is_live

    return home.name != "default" and bool(PROFILE_ID_RE.match(home.name)) and named_profile_is_live(home)


def agent_homes(root: Path) -> dict[str, Path]:
    """Every Agent's own folder by its id. The first Agent lives in the data folder itself."""
    homes = {"default": root}
    profiles = root / "profiles"
    if profiles.is_dir():
        for child in sorted(profiles.iterdir()):
            if _is_agent(child):
                homes[child.name] = child
    return homes


@dataclass
class AttachReport:
    """What happened to each Agent, by its id."""

    attached: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    failed: list[dict[str, str]] = field(default_factory=list)


def fingerprint(folder: Path) -> str:
    """Changes whenever any file of the add-on in `folder` is added, removed or edited."""
    digest = hashlib.sha256()
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        relative = path.relative_to(folder)
        if any(part in _NOT_PART_OF_THE_ADDON for part in relative.parts):
            continue
        digest.update(relative.as_posix().encode())
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def place_copy(source: Path, target: Path) -> bool:
    """Make `target` an exact copy of the add-on in `source`. True when anything changed.

    The new copy is made beside the old one and swapped in when it is whole, so a copy that
    fails half-way (a full disk, a file held by a virus scanner) leaves the Agent on the copy
    it had. The names in between start with a dot, which Hermes never loads as an add-on.
    """
    if target.resolve() == source.resolve():
        return False
    fresh = target.with_name(f".{target.name}.new")
    stale = target.with_name(f".{target.name}.old")
    _remove(fresh)
    _remove(stale)
    if target.is_dir() and not _is_link(target) and fingerprint(target) == fingerprint(source):
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copytree(source, fresh, ignore=shutil.ignore_patterns(*_NOT_PART_OF_THE_ADDON))
    except BaseException:
        _remove(fresh)
        raise
    if target.exists() or _is_link(target):
        if _is_link(target):
            _remove(target)
        else:
            target.rename(stale)
    fresh.rename(target)
    _remove(stale)
    return True


def _is_link(path: Path) -> bool:
    return path.is_symlink() or os.path.isjunction(path)


def _remove(path: Path) -> None:
    if path.is_symlink():
        # Never follow a link someone put here: remove the link, not what it points at.
        path.unlink()
    elif os.path.isjunction(path):
        os.rmdir(path)
    elif path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()


def attach_all(root: Path, source: Path, *, write_setting: Callable[[Path], bool]) -> AttachReport:
    """Give every Agent an up-to-date copy of the add-on and the setting that selects it.

    `write_setting(home)` returns True when it had to change that Agent's settings. One
    Agent failing is reported and does not stop the others.
    """
    report = AttachReport()
    for agent, home in agent_homes(root).items():
        try:
            copied = place_copy(source, home / "plugins" / ADDON_NAME)
            changed = write_setting(home) or copied
        except Exception as error:  # reported, so one bad folder cannot hide the rest
            report.failed.append({"agent": agent, "reason": type(error).__name__})
            continue
        (report.attached if changed else report.unchanged).append(agent)
        try:
            # The gateway leaves the data folder as it starts (brief 223): every Agent, since each may run one.
            place_stand_start(home)
        except Exception as error:
            report.failed.append({"agent": agent, "reason": type(error).__name__})
        if (home / "plugins" / VAULT_START).is_dir():
            try:
                # The Vault's piece, where an Agent's keys moved, is kept as new as the add-on (phase 7).
                place_copy(Path(source) / _VAULT_START_SOURCE.name, home / "plugins" / VAULT_START)
            except Exception as error:
                report.failed.append({"agent": agent, "reason": type(error).__name__})
    return report


# ── the folder the engine stands in, at its start (brief 223) ──────────────────
# `stand.py` moves the gateway out of the data folder and the install. The add-on is a Memory provider, loaded only at
# the first message; this puts the small piece that moves the gateway as it starts (`stand_start/`) into an Agent's
# folder, as `plugins/joybot_stand`, with its name in `plugins.enabled`. Nothing else in the settings changes.

STAND_START = "joybot_stand"
_STAND_START_SOURCE = Path(__file__).resolve().parent / "stand_start"


def _stand_start_settings(settings: dict) -> bool:
    plugins = dict(settings["plugins"]) if isinstance(settings.get("plugins"), dict) else {}
    enabled = list(plugins["enabled"]) if isinstance(plugins.get("enabled"), list) else []
    if STAND_START in enabled:
        return False
    settings["plugins"] = {**plugins, "enabled": [*enabled, STAND_START]}
    return True


def place_stand_start(home: Path) -> bool:
    """Put the piece into that Agent's folder and switch it on in its settings. True when anything changed."""
    copied = place_copy(_STAND_START_SOURCE, Path(home) / "plugins" / STAND_START)
    return _edit_settings(Path(home), _stand_start_settings) or copied


# ── the Vault at the engine's start (stage 5, phase 7) ─────────────────────────
# `vault_keys.py` decides when an Agent's keys are in the Vault; this puts the small piece that makes the engine
# read them from the start (`vault_start/`) into that Agent's folder, and takes it away again. A plugin of the
# engine's: its folder under `plugins/`, its name in `plugins.enabled`, and its secret source's section under
# `secrets:`. Nothing else in the settings changes.

VAULT_START = "joybot_vault"
"""The piece's name in an Agent's `plugins/` and `plugins.enabled`, and its secret source's name under `secrets:`."""
_VAULT_START_SOURCE = Path(__file__).resolve().parent / "vault_start"


def _vault_start_settings(settings: dict, *, on: bool) -> bool:
    plugins = dict(settings["plugins"]) if isinstance(settings.get("plugins"), dict) else {}
    enabled = [one for one in plugins.get("enabled", []) if one != VAULT_START] if isinstance(
        plugins.get("enabled"), list) else []
    secrets = dict(settings["secrets"]) if isinstance(settings.get("secrets"), dict) else {}
    secrets.pop(VAULT_START, None)
    if on:
        enabled.append(VAULT_START)
        secrets[VAULT_START] = {"enabled": True}
    if enabled or "enabled" in plugins:
        plugins["enabled"] = enabled
    wanted = dict(settings)
    for name, section in (("plugins", plugins), ("secrets", secrets)):
        if section:
            wanted[name] = section
        else:
            wanted.pop(name, None)
    if wanted == settings:
        return False
    settings.clear()
    settings.update(wanted)
    return True


def place_vault_start(home: Path) -> bool:
    """Put the piece into that Agent's folder and switch it on in its settings. True when anything changed."""
    copied = place_copy(_VAULT_START_SOURCE, Path(home) / "plugins" / VAULT_START)
    return _edit_settings(Path(home), lambda settings: _vault_start_settings(settings, on=True)) or copied


def remove_vault_start(home: Path) -> bool:
    """Switch the piece off in that Agent's settings and take its folder away. True when anything changed."""
    changed = _edit_settings(Path(home), lambda settings: _vault_start_settings(settings, on=False))
    target = Path(home) / "plugins" / VAULT_START
    if target.exists() or _is_link(target):
        _remove(target)
        changed = True
    return changed


def vault_source_enabled(settings: object) -> bool:
    """Whether those settings switch the Vault's source on, decided as the engine decides it for every source it
    reads (`SecretSource.is_enabled`, which `VaultSource` does not change): the source's section under `secrets:` is
    a mapping whose `enabled` is true. Other words in the section do not change the answer. Every reader of the switch
    asks this (brief 179); `_vault_start_settings` is its one writer.

    The engine's start of its own home also skips every source unless one section holds `enabled` as exactly true
    (`env_loader._apply_external_secret_sources`); an Agent served by another home's gateway is read without that
    step. Where the two differ (`enabled: 1` alone), this says on: the sweep then takes out only a copy of the
    Vault's own key, never another one."""
    secrets = settings.get("secrets") if isinstance(settings, dict) else None
    section = secrets.get(VAULT_START) if isinstance(secrets, dict) else None
    return bool(isinstance(section, dict) and section.get("enabled"))


def vault_start_on(home: Path) -> bool:
    """Whether that Agent's keys are read from the Vault: its settings switch the piece's source on. Raises when its
    settings cannot be read: the caller cannot tell, and says so (`vault_keys`)."""
    return vault_source_enabled(read_settings(Path(home), strict=True))


def write_agent_settings(home: Path) -> bool:
    """Write the settings JoyBot needs an Agent to have. False when they are all there already."""
    return _edit_settings(home, _agent_settings)


def enable_web_api(root: Path) -> bool:
    """Allow Hermes to load the add-on's web API. False when it already may."""
    return _edit_settings(root, _allow_web_api)


APPROVAL_WAIT_S = 86400
WAKE_PHRASE = "hey joybot"
_HERMES_WAKE_PHRASE = "hey hermes"


def _whole(value: object) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def _section(settings: dict, name: str) -> dict:
    return dict(settings[name]) if isinstance(settings.get(name), dict) else {}


def _agent_settings(settings: dict) -> bool:
    """Bring an Agent's settings to what JoyBot needs. True when anything had to change."""
    wanted = {
        # The Brain is the Agent's memory add-on.
        "memory": {**_section(settings, "memory"), "provider": ADDON_NAME},
        # An Agent waits a day for the Owner's answer, and approvals cannot be switched off:
        # with them off, Hermes lets a send through without asking.
        "approvals": {**_section(settings, "approvals"), "timeout": APPROVAL_WAIT_S},
        # Hermes signs a new install up for Nous's free model service by itself. The Owner decided
        # JoyBot starts with it off (16 November 2026).
        "nous": {**_section(settings, "nous"), "guest": False},
        "wake_word": _section(settings, "wake_word"),
        # Hermes picks up a Claude Code or Codex sign-in it finds on the PC, and writes into that
        # program's own sign-in file. JoyBot uses no sign-in the Owner did not give it (Plan 4,
        # decision 2).
        "auth": {**_section(settings, "auth"), "adopt_external_logins": False},
        "telemetry": _section(settings, "telemetry"),
        "onboarding": _section(settings, "onboarding"),
        "display": _section(settings, "display"),
        # A long conversation is compressed under the id it has. Set to false, the engine goes on under a new id each
        # time, and Joyfillia keeps things by a Session's id: the copy it is held to, a Boss's team, the pause of an
        # app, a Loop's result (brief 360). The engine's default is true today; it is pinned, never left to it.
        "compression": {**_section(settings, "compression"), "in_place": True},
    }
    # Hermes asks every new user to share usage statistics with Nous. JoyBot answers no for
    # them and does not ask. An Owner who answered it in Hermes's own settings keeps that answer.
    # Hermes itself keeps an answered "no" as just the version of the question that was shown.
    shared = wanted["telemetry"].get("shared_metrics")
    answered = isinstance(shared, dict) and (shared.get("enabled") is not None or _whole(shared.get("offer_version")) >= 2)
    if not answered:
        wanted["telemetry"]["shared_metrics"] = {"enabled": False, "send": False, "offer_version": 2}
    # Nor does an Agent offer, in its first reply, to build a profile of the user.
    wanted["onboarding"].setdefault("profile_build", "off")
    if wanted["approvals"].get("mode") == "off":
        wanted["approvals"]["mode"] = "manual"
    # A schedule or any other run nobody watches must never approve its own sends. "deny" is
    # Hermes's default; only a setting that was switched to "approve" is put back.
    for unattended in ("cron_mode", "single_query_mode", "unattended_mode"):
        if wanted["approvals"].get(unattended) == "approve":
            wanted["approvals"][unattended] = "deny"
    # Only the sherpa engine listens for the phrase that is written; the others listen for a
    # trained "hey hermes" whatever the label says. A phrase the Owner chose is left alone.
    phrase = wanted["wake_word"].get("phrase")
    if not isinstance(phrase, str) or phrase.strip().lower() in ("", _HERMES_WAKE_PHRASE):
        wanted["wake_word"].update(phrase=WAKE_PHRASE, provider="sherpa")
    # What the Owner types while an Agent works waits its turn. Hermes's own setting cuts the
    # Agent short and starts on the new message; "steer", which adds to the work under way, is
    # kept if someone chose it.
    if wanted["display"].get("busy_input_mode") not in ("queue", "steer"):
        wanted["display"]["busy_input_mode"] = "queue"
    changed = any(settings.get(name) != section for name, section in wanted.items())
    settings.update(wanted)
    return changed


def tasks_at_once(memory_gb: float) -> int:
    """How many Tasks may run at the same time on a PC with that much memory. Hermes works this
    out on Linux only; on Windows it sets no limit at all."""
    if memory_gb >= 24:
        return 8
    return 4 if memory_gb >= 12 else 2


def installed_memory_gb() -> float:
    """The PC's memory in GB. 0 when it cannot be read, which gives the smallest limit."""
    try:
        import psutil

        return psutil.virtual_memory().total / 2**30
    except Exception:
        return 0.0


# ── light mode ────────────────────────────────────────────────────────────────
# For a PC with 8 GB: two Agents at work at once, the others wait their turn. This is where the
# rule lives; the screens only show it and ask for it to be switched (stage 7, phase 6).

LIGHT_BELOW_GB = 9
"""A PC that reports less than this is an "8 GB" PC: Windows reports an 8 GB laptop as 7.4 to 7.9."""
LIGHT_AGENTS = 2
"""Agents at work at once with light mode on: the Chief of Staff and one more."""
LIGHT_TASKS = LIGHT_AGENTS
"""Board Tasks at once with light mode on."""
_LIGHT_SECTION = "joybot"
_LIGHT_KEY = "light_mode"


def _chosen(settings: dict) -> bool | None:
    """The Owner's switch as it is written: True, False, or None when it was never set (or is not a yes or no)."""
    chosen = _section(settings, _LIGHT_SECTION).get(_LIGHT_KEY)
    return chosen if isinstance(chosen, bool) else None


def light_mode_on(settings: dict, memory_gb: float) -> bool:
    """Whether light mode is on: the Owner's switch if he set one, else on for a PC of 8 GB or less.
    A PC whose memory could not be read (0) counts as small."""
    chosen = _chosen(settings)
    return chosen if chosen is not None else memory_gb < LIGHT_BELOW_GB


def _tasks_limit(settings: dict, memory_gb: float) -> int:
    return LIGHT_TASKS if light_mode_on(settings, memory_gb) else tasks_at_once(memory_gb)


def agents_at_work(working: Iterable[object]) -> int:
    """How many Agents are at work, from the ids the screens say are: each counted once."""
    return len({name.strip() for name in working if isinstance(name, str) and name.strip()})


def _company_settings(settings: dict, *, memory_gb: float, switched: bool = False) -> bool:
    """Bring the settings of the whole Company (kept with the first Agent) to what JoyBot needs.
    `switched`: the Owner has just moved the light mode switch."""
    before = {name: _section(settings, name) for name in ("onboarding", "kanban")}
    # JoyBot has its own first run; Hermes's setup chat, which also signs the user up for
    # Nous's free service, never starts.
    onboarding = {**before["onboarding"], "run": False}
    kanban = dict(before["kanban"])
    # A limit the Owner set by hand is kept. So is a choice about Hermes splitting Tasks by
    # itself; left unset, JoyBot switches that off: in a Mission the Boss writes the Plan.
    # The switch moves a limit only when it is one of JoyBot's own two numbers (light mode's, or
    # the memory's); any other number is the Owner's.
    current = kanban.get("max_in_progress")
    ours = {LIGHT_TASKS, tasks_at_once(memory_gb)}
    if current is None or ((switched or _chosen(settings) is not None) and current in ours):
        kanban["max_in_progress"] = _tasks_limit(settings, memory_gb)
    kanban.setdefault("auto_decompose", False)
    changed = settings.get("onboarding") != onboarding or settings.get("kanban") != kanban
    settings.update(onboarding=onboarding, kanban=kanban)
    return changed


def read_light_mode(root: Path, *, memory_gb: float | None = None, working: Iterable[object] | None = None) -> dict:
    """Light mode as the screens need it. `working`: the ids of the Agents the screens know are at
    work (the add-on does not see the engine's Sessions); given, the count and how many wait come back."""
    memory = installed_memory_gb() if memory_gb is None else memory_gb
    found: list[dict] = []

    def look(settings: dict) -> bool:
        found.append({"on": light_mode_on(settings, memory), "chosen": _chosen(settings), "tasks_at_once": _tasks_limit(settings, memory)})
        return False  # nothing is written

    _edit_settings(root, look)
    state = found[0] if found else {"on": memory < LIGHT_BELOW_GB, "chosen": None, "tasks_at_once": tasks_at_once(memory)}
    state["memory_gb"] = memory
    state["agents_at_once"] = LIGHT_AGENTS if state["on"] else None
    if working is not None:
        state["at_work"] = agents_at_work(working)
        state["waiting"] = max(0, state["at_work"] - LIGHT_AGENTS) if state["on"] else 0
    return state


def write_light_mode(root: Path, on: bool | None, *, memory_gb: float | None = None) -> bool:
    """Switch light mode on or off, or give it back to the PC's memory (None). The limit of Tasks
    follows at once, unless the Owner set one by hand. False when nothing changed."""
    if on is not None and not isinstance(on, bool):
        raise ValueError("light mode is on, off, or left to the PC's memory")
    memory = installed_memory_gb() if memory_gb is None else memory_gb

    def change(settings: dict) -> bool:
        before = copy.deepcopy(settings)
        section = _section(settings, _LIGHT_SECTION)
        if on is None:
            section.pop(_LIGHT_KEY, None)
        else:
            section[_LIGHT_KEY] = on
        if section:
            settings[_LIGHT_SECTION] = section
        else:
            settings.pop(_LIGHT_SECTION, None)
        _company_settings(settings, memory_gb=memory, switched=True)
        return settings != before

    return _edit_settings(root, change)


def write_company_settings(root: Path, *, memory_gb: float) -> bool:
    """Write the Company's own settings into the first Agent's folder. False when nothing changed."""
    return _edit_settings(root, lambda settings: _company_settings(settings, memory_gb=memory_gb))


def _allow_web_api(settings: dict) -> bool:
    plugins = settings.get("plugins") if isinstance(settings.get("plugins"), dict) else {}
    enabled = plugins.get("enabled") if isinstance(plugins.get("enabled"), list) else []
    if ADDON_NAME in enabled:
        return False
    settings["plugins"] = {**plugins, "enabled": [*enabled, ADDON_NAME]}
    return True


# ── an Agent's email ──────────────────────────────────────────────────────────

EMAIL_APP = "agentmail"
# What an Agent may do with its inbox: read it, send, and reply. AgentMail offers some fifty tools
# more (deleting, drafts that send themselves later, a calendar that sends invitations, accounts at
# other services as the inbox); each of those is a send or a deletion nobody asked for.
_EMAIL_TOOLS = (
    "list_inboxes", "get_inbox", "list_threads", "get_thread", "search_threads", "list_messages",
    "get_message", "search_messages", "get_attachment", "send_message", "reply_to_message",
)
# Only the key's NAME is written. Hermes fills in the value from the Agent's own key file when it
# connects, so the key is in no settings file and is never in the Agent's terminal.
_EMAIL_CONNECTION = {
    "url": "https://mcp.agentmail.to/mcp",
    "headers": {"x-api-key": "${AGENTMAIL_API_KEY}"},
    "tools": {"include": list(_EMAIL_TOOLS)},
}


def email_connected(settings: dict) -> bool:
    """Whether these settings give the Agent its email, exactly as JoyBot gives it."""
    return _section(settings, "mcp_servers").get(EMAIL_APP) == _EMAIL_CONNECTION


def _email_settings(settings: dict, *, connected: bool) -> bool:
    """Give the Agent AgentMail as a connected app, or take it away. The Owner's other connected
    apps are left as they are. True when something changed."""
    apps = _section(settings, "mcp_servers")
    before = apps.get(EMAIL_APP)
    wanted = copy.deepcopy(_EMAIL_CONNECTION) if connected else None
    if before == wanted:
        return False
    if wanted is None:
        apps.pop(EMAIL_APP, None)
    else:
        apps[EMAIL_APP] = wanted
    if apps:
        settings["mcp_servers"] = apps
    else:
        settings.pop("mcp_servers", None)
    return True


def write_email(home: Path, *, connected: bool) -> bool:
    return _edit_settings(home, lambda settings: _email_settings(settings, connected=connected))


def read_email(home: Path) -> bool:
    """Whether that Agent's own settings give it its email."""
    found: list[bool] = []

    def look(settings: dict) -> bool:
        found.append(email_connected(settings))
        return False  # nothing is written

    _edit_settings(home, look)
    return bool(found and found[0])


# ── the folders an Agent trusts for skills (stage 4, phase 6) ──────────────────
# `library.py` says which Workspace folders each Agent may trust; this writes them into the engine's
# `skills.trusted_project_dirs`. Entries written here are kept in `joybot.library_trusted` and taken out when no
# longer wanted. Of the others, a folder the Owner trusted by hand is never touched, except a Workspace's folder or
# a folder in one (`held`): that is the Library's to trust, for its Members, so one put there by anything else (the
# engine's `skills trust`, a program) is taken out (brief 196, review 191's finding 9).

_TRUST_SECTION = "joybot"
_TRUST_KEY = "library_trusted"


@dataclass
class TrustReport:
    changed: list[str] = field(default_factory=list)
    failed: list[dict[str, str]] = field(default_factory=list)
    taken: dict[str, list[str]] = field(default_factory=dict)
    """For each Agent, the entries taken out that the Library had not written (`held`)."""


def _same_place(path: object) -> str:
    return os.path.normcase(os.path.normpath(path)) if isinstance(path, str) else repr(path)


def library_trust(settings: dict, folders: Iterable[str], *, held: Callable[[str], bool] | None = None,
                  taken: list[str] | None = None) -> bool:
    """Make the folders the Library trusts for this Agent exactly `folders`. True when anything changed.

    `held`: whether an entry is the Library's to trust (a Workspace's folder, or a folder in one, however it is
    spelled): one that is not in `folders` is taken out even when the Library did not write it, and put in `taken`."""
    before = copy.deepcopy(settings)
    skills = _section(settings, "skills")
    listed = skills.get("trusted_project_dirs")
    listed = [listed] if isinstance(listed, str) else list(listed) if isinstance(listed, list) else []
    own = _section(settings, _TRUST_SECTION)
    ours = {_same_place(p) for p in own.get(_TRUST_KEY, []) if isinstance(p, str)} if isinstance(own.get(_TRUST_KEY), list) else set()
    wanted: dict[str, str] = {}
    for folder in folders:
        wanted.setdefault(_same_place(folder), folder)
    already = {_same_place(p) for p in listed}
    foreign = [p for p in listed if _same_place(p) not in ours and _same_place(p) not in wanted
               and (not isinstance(p, str) or (held is not None and held(p)))] if held is not None else []
    if taken is not None:
        taken.extend(str(p) for p in foreign)
    kept = [p for p in listed if (_same_place(p) not in ours or _same_place(p) in wanted) and p not in foreign]
    kept_places = {_same_place(p) for p in kept}
    kept += [folder for place, folder in wanted.items() if place not in kept_places]
    # Ours: what was ours and is still wanted, and what is written now. A folder the Owner listed first stays his.
    now_ours = [folder for place, folder in wanted.items() if place in ours or place not in already]
    if kept or "trusted_project_dirs" in skills:
        skills["trusted_project_dirs"] = kept
        settings["skills"] = skills
    if now_ours:
        own[_TRUST_KEY] = now_ours
    else:
        own.pop(_TRUST_KEY, None)
    if own:
        settings[_TRUST_SECTION] = own
    else:
        settings.pop(_TRUST_SECTION, None)
    return settings != before


def write_library_trust(root: Path, folders_by_agent: dict[str, list[str]]) -> TrustReport:
    """Write every Agent's Library trust list: `folders_by_agent[agent]`, nothing for an Agent not in it.
    One Agent failing is reported and does not stop the others."""
    return _write_trust(root, folders_by_agent, held=None)


def take_off_held(root: Path, folders_by_agent: dict[str, list[str]], held: Callable[[str], bool]) -> TrustReport:
    """`write_library_trust`, and every entry `held` that is not in an Agent's `folders_by_agent` taken off its list
    whoever wrote it (`library_trust`); `taken` says which."""
    return _write_trust(root, folders_by_agent, held=held)


def _write_trust(root: Path, folders_by_agent: dict[str, list[str]], *, held: Callable[[str], bool] | None) -> TrustReport:
    report = TrustReport()
    for agent, home in agent_homes(root).items():
        folders = folders_by_agent.get(agent, [])
        taken: list[str] = []
        try:
            if _edit_settings(home, lambda settings: library_trust(settings, folders, held=held, taken=taken)):
                report.changed.append(agent)
                if taken:
                    report.taken[agent] = list(dict.fromkeys(taken))
        except Exception as error:  # reported, so one bad folder cannot hide the rest
            report.failed.append({"agent": agent, "reason": type(error).__name__})
            # Fails closed: a list that could not be made right loses the Library's entries, if that
            # can be written. If not, the next session's start tries again (`library.trust_at_start`).
            try:
                _edit_settings(home, lambda settings: library_trust(settings, []))
            except Exception:
                pass
    return report


class SettingsNotAMapping(ValueError):
    """A settings file that is read, but holds a list, one word or a number: the engine reads it as empty."""


def read_settings(home: Path, *, strict: bool = False) -> dict:
    """That folder's settings as they are written, through Hermes's own reader. Its reader hands back an empty
    mapping for a file that holds no mapping; with `strict`, such a file raises `SettingsNotAMapping` instead, for a
    reader that must tell it from an empty file (the Vault's switch, brief 179). The engine's writer already refuses
    such a file (`require_readable_config_before_write`)."""
    found: list[dict] = []

    def look(settings: dict) -> bool:
        found.append(copy.deepcopy(settings))
        return False  # nothing is written

    _edit_settings(home, look)
    settings = found[0] if found else {}
    if strict and not settings:
        _refuse_no_mapping(Path(home))
    return settings


def _refuse_no_mapping(home: Path) -> None:
    from hermes_cli.config import get_config_path
    from hermes_cli.config_backend import read_config_doc
    from hermes_constants import reset_hermes_home_override, set_hermes_home_override

    token = set_hermes_home_override(str(home))
    try:
        try:
            root = read_config_doc(get_config_path())  # the engine's own reader, the one under its raw read
        except FileNotFoundError:
            return
    finally:
        reset_hermes_home_override(token)
    if root is not None and not isinstance(root, dict):
        raise SettingsNotAMapping(type(root).__name__)


def edit_settings(home: Path, edit: Callable[[dict], bool]) -> bool:
    """Apply `edit` to that folder's settings; it says whether anything is to be written."""
    return _edit_settings(home, edit)


_KEPT_AS_WRITTEN = {("compression", "in_place")}
"""Settings the engine's writer keeps in the file even where the value is its own default (it leaves such a value out)."""


def _edit_settings(home: Path, edit: Callable[[dict], bool]) -> bool:
    """Apply `edit` to that folder's config.yaml through Hermes's own reader and writer."""
    from hermes_cli.config import read_user_config_raw, save_config
    from hermes_constants import reset_hermes_home_override, set_hermes_home_override

    token = set_hermes_home_override(str(home))
    try:
        settings = read_user_config_raw() or {}
        if not edit(settings):
            return False
        save_config(settings, preserve_keys=_KEPT_AS_WRITTEN)
        return True
    finally:
        reset_hermes_home_override(token)
