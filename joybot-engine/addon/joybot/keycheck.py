"""Asks a model provider whether a key is one it knows, before the key is kept.

The first run takes one key from the Owner. A key with a typing mistake would be saved like any
other, and the Owner would only find out from an error in his first conversation. So the provider is
asked first. The key is sent to the provider it belongs to and nowhere else, and is never written
down or noted here.
"""

from __future__ import annotations

import urllib.error
import urllib.request
from collections.abc import Callable

OPENROUTER_KEY_URL = "https://openrouter.ai/api/v1/key"
"""OpenRouter's own "who is this key" address: it answers only for a key it knows."""

OK, REFUSED, UNCHECKED = "ok", "refused", "unchecked"


def _status(url: str, key: str, timeout_s: float) -> int:
    """The provider's answer as a number, or raises when it cannot be reached."""
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}", "User-Agent": "key-check"})
    try:
        # A fixed https address, never one that was typed in.
        with urllib.request.urlopen(request, timeout=timeout_s) as answer:
            return int(answer.status)
    except urllib.error.HTTPError as refused:
        return int(refused.code)


def check_openrouter(key: object, *, status: Callable[[str, str, float], int] | None = None, timeout_s: float = 12.0) -> str:
    """'ok' when OpenRouter knows the key, 'refused' when it says it does not, and 'unchecked'
    when it could not be asked or gave an answer that says neither."""
    if not isinstance(key, str) or not key.strip():
        return REFUSED
    try:
        answered = (status or _status)(OPENROUTER_KEY_URL, key.strip(), timeout_s)
    except Exception:
        # Offline, a name that does not resolve, a timeout: nothing is known about the key.
        return UNCHECKED
    if 200 <= answered < 300:
        return OK
    if answered in (401, 403):
        return REFUSED
    return UNCHECKED
