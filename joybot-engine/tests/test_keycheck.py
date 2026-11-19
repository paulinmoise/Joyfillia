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
