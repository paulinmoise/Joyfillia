"""Asks a model provider whether a key is one it knows.

A key with a typing mistake would be saved like any other, and the Owner would only find out from
an error in a conversation. So the provider is asked: before a key is kept, and again whenever the
AI accounts page wants to know whether a kept key still answers. The key is sent to the provider it
belongs to and nowhere else, and is never written down or noted here.
"""

from __future__ import annotations

import hashlib
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass

OK, REFUSED, UNCHECKED = "ok", "refused", "unchecked"


@dataclass(frozen=True)
class Provider:
    name: str
    """As the Owner reads it."""
    key_names: tuple[str, ...]
    """The names the engine reads this provider's key from, the first that is set."""
    url: str
    """A fixed https address of the provider that answers only for a key it knows."""
    how: str = "bearer"
    """How the key is shown to it: 'bearer', 'x-api-key' or 'query'."""
    spend_names: tuple[str, ...] = ()
    """The engine's names for this provider in what was spent."""


OPENROUTER_KEY_URL = "https://openrouter.ai/api/v1/key"

PROVIDERS: dict[str, Provider] = {
    "openrouter": Provider("OpenRouter", ("OPENROUTER_API_KEY",), OPENROUTER_KEY_URL, spend_names=("openrouter",)),
    "anthropic": Provider(
        "Anthropic", ("ANTHROPIC_API_KEY",), "https://api.anthropic.com/v1/models", "x-api-key", spend_names=("anthropic",)
    ),
    "openai-api": Provider(
        "OpenAI", ("OPENAI_API_KEY",), "https://api.openai.com/v1/models", spend_names=("openai", "openai-api")
    ),
    "gemini": Provider(
        "Gemini", ("GOOGLE_API_KEY", "GEMINI_API_KEY"), "https://generativelanguage.googleapis.com/v1beta/models", "query",
        spend_names=("gemini", "google"),
    ),
}

KEY_NAMES: tuple[str, ...] = tuple(dict.fromkeys(name for provider in PROVIDERS.values() for name in provider.key_names))
"""Every name a model key of these providers is kept under. `vault_keys.py` moves these into the Vault, and a
kept key is read back through its secret source (`vault_keys.kept_key`) before the old file."""

Status = Callable[[str, str, float], int]


def _request(provider: Provider, key: str) -> urllib.request.Request:
    headers = {"User-Agent": "key-check", "Accept": "application/json"}
    url = provider.url
    if provider.how == "x-api-key":
        headers.update({"x-api-key": key, "anthropic-version": "2023-06-01"})
    elif provider.how == "query":
        url += "?" + urllib.parse.urlencode({"key": key, "pageSize": "1"})
    else:
        headers["Authorization"] = f"Bearer {key}"
    return urllib.request.Request(url, headers=headers)


def _ask(provider: Provider, key: str, timeout_s: float) -> int:
    """The provider's answer as a number, or raises when it cannot be reached."""
    try:
        # A fixed https address, never one that was typed in.
        with urllib.request.urlopen(_request(provider, key), timeout=timeout_s) as answer:
            return int(answer.status)
    except urllib.error.HTTPError as refused:
        return int(refused.code)


def _status(url: str, key: str, timeout_s: float) -> int:
    """Asks the provider that address belongs to."""
    return _ask(next(provider for provider in PROVIDERS.values() if provider.url == url), key, timeout_s)


def check(provider_id: object, key: object, *, status: Status | None = None, timeout_s: float = 12.0) -> str:
    """'ok' when the provider knows the key, 'refused' when it says it does not, and 'unchecked'
    when it could not be asked or gave an answer that says neither. `status(url, key, timeout)`
    stands in for the asking in tests."""
    provider = PROVIDERS.get(provider_id) if isinstance(provider_id, str) else None
    if provider is None:
        raise LookupError("That provider's keys cannot be checked from here.")
    if not isinstance(key, str) or not key.strip():
        return REFUSED
    key = key.strip()
    try:
        answered = (status or _status)(provider.url, key, timeout_s)
    except Exception:
        # Offline, a name that does not resolve, a timeout: nothing is known about the key.
        return UNCHECKED
    if 200 <= answered < 300:
        return OK
    # A provider that takes the key in the address answers 400 for one it does not know.
    if answered in (401, 403) or (answered == 400 and provider.how == "query"):
        return REFUSED
    return UNCHECKED


def check_openrouter(key: object, *, status: Status | None = None, timeout_s: float = 12.0) -> str:
    return check("openrouter", key, status=status, timeout_s=timeout_s)


# ── a kept key, asked about again ─────────────────────────────────────────────────────────────

_KEPT_S = 15 * 60
_asked: dict[str, tuple[float, str, str]] = {}
"""By provider: when it was asked, a fingerprint of the key it was asked about, and the answer."""


def _print(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8", "replace")).hexdigest()


def state(provider_id: str, key: str | None, *, fresh: bool = False, status: Status | None = None) -> str:
    """'none' when there is no key; else what the provider says of it. The provider is asked at
    most every quarter of an hour for the same key, unless `fresh`."""
    if not key or not key.strip():
        _asked.pop(provider_id, None)
        return "none"
    kept = _asked.get(provider_id)
    if not fresh and kept and kept[1] == _print(key) and time.monotonic() - kept[0] < _KEPT_S and kept[2] != UNCHECKED:
        return kept[2]
    answer = check(provider_id, key, status=status)
    _asked[provider_id] = (time.monotonic(), _print(key), answer)
    return answer
