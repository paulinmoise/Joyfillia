"""Asking the provider about a key before it is kept."""

from __future__ import annotations

import pytest
from conftest import part

keycheck = part("keycheck")


def answering(code):
    asked = []

    def status(url, key, timeout_s):
        asked.append((url, key))
        return code

    return status, asked


def test_a_key_the_provider_knows_is_ok_and_is_sent_only_to_that_provider():
    status, asked = answering(200)

    assert keycheck.check_openrouter("  sk-or-v1-abc  ", status=status) == "ok"
    assert asked == [("https://openrouter.ai/api/v1/key", "sk-or-v1-abc")]


@pytest.mark.parametrize("code", [401, 403])
def test_a_key_the_provider_does_not_know_is_refused(code):
    status, _ = answering(code)

    assert keycheck.check_openrouter("sk-or-v1-wrong", status=status) == "refused"


@pytest.mark.parametrize("code", [429, 500, 503, 302])
def test_an_answer_that_says_neither_leaves_the_key_unchecked(code):
    status, _ = answering(code)

    assert keycheck.check_openrouter("sk-or-v1-abc", status=status) == "unchecked"


def test_a_provider_that_cannot_be_reached_leaves_the_key_unchecked_and_nothing_of_the_key_is_said():
    def offline(url, key, timeout_s):
        raise OSError(f"could not reach {url} with {key}")

    assert keycheck.check_openrouter("sk-or-v1-secret", status=offline) == "unchecked"


@pytest.mark.parametrize("key", ["", "   ", None, 7])
def test_nothing_is_asked_about_an_empty_key(key):
    status, asked = answering(200)

    assert keycheck.check_openrouter(key, status=status) == "refused"
    assert asked == []


# ── the other providers, and a kept key asked about again ────────────────────


@pytest.mark.parametrize(
    ("provider", "url"),
    [
        ("anthropic", "https://api.anthropic.com/v1/models"),
        ("openai-api", "https://api.openai.com/v1/models"),
        ("gemini", "https://generativelanguage.googleapis.com/v1beta/models"),
    ],
)
def test_each_provider_is_asked_at_its_own_fixed_address(provider, url):
    status, asked = answering(200)

    assert keycheck.check(provider, "the-key", status=status) == "ok"
    assert asked == [(url, "the-key")]


def test_a_provider_nobody_here_knows_is_not_asked():
    status, asked = answering(200)

    with pytest.raises(LookupError):
        keycheck.check("someone-else", "the-key", status=status)
    assert asked == []


def test_the_provider_that_takes_the_key_in_the_address_refuses_with_400():
    status, _ = answering(400)

    assert keycheck.check("gemini", "wrong", status=status) == "refused"
    assert keycheck.check("openai-api", "wrong", status=status) == "unchecked"


def test_how_each_provider_is_shown_the_key():
    bearer = keycheck._request(keycheck.PROVIDERS["openai-api"], "k1")
    own = keycheck._request(keycheck.PROVIDERS["anthropic"], "k2")
    query = keycheck._request(keycheck.PROVIDERS["gemini"], "k 3")

    assert bearer.get_header("Authorization") == "Bearer k1" and "k1" not in bearer.full_url
    assert own.get_header("X-api-key") == "k2" and own.get_header("Authorization") is None
    assert query.full_url.endswith("?key=k+3&pageSize=1") and query.get_header("Authorization") is None
    assert all(request.full_url.startswith("https://") for request in (bearer, own, query))


@pytest.fixture
def nothing_asked_yet(monkeypatch):
    monkeypatch.setattr(keycheck, "_asked", {})


def test_no_key_is_no_state_and_nothing_is_asked(nothing_asked_yet):
    status, asked = answering(200)

    assert keycheck.state("openrouter", None, status=status) == "none"
    assert keycheck.state("openrouter", "  ", status=status) == "none"
    assert asked == []


def test_a_kept_key_is_asked_about_once_and_then_remembered(nothing_asked_yet):
    status, asked = answering(200)

    assert keycheck.state("openrouter", "k1", status=status) == "ok"
    assert keycheck.state("openrouter", "k1", status=status) == "ok"
    assert len(asked) == 1


def test_a_changed_key_and_a_fresh_look_are_asked_again(nothing_asked_yet):
    status, asked = answering(401)

    assert keycheck.state("openrouter", "k1", status=status) == "refused"
    assert keycheck.state("openrouter", "k2", status=status) == "refused"
    assert keycheck.state("openrouter", "k2", fresh=True, status=status) == "refused"
    assert len(asked) == 3


def test_a_key_that_could_not_be_checked_is_asked_about_again_next_time(nothing_asked_yet):
    status, asked = answering(503)

    assert keycheck.state("openrouter", "k1", status=status) == "unchecked"
    assert keycheck.state("openrouter", "k1", status=status) == "unchecked"
    assert len(asked) == 2


def test_what_is_remembered_of_a_key_is_not_the_key(nothing_asked_yet):
    status, _ = answering(200)

    keycheck.state("openrouter", "sk-or-v1-secret", status=status)

    assert "sk-or-v1-secret" not in repr(keycheck._asked)
