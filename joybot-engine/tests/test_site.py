"""The website as files (stage 7, phase 15): the check script, and the pages it checks.

Each rule of the plan's check is tried on a copy of the site with one thing planted wrong.
"""

from __future__ import annotations

import importlib.util
import shutil
from pathlib import Path

import pytest

SITE = Path(__file__).resolve().parents[1] / "online" / "site"


def _load():
    spec = importlib.util.spec_from_file_location("check_site", SITE / "check_site.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check_site = _load()


@pytest.fixture
def site(tmp_path: Path) -> Path:
    """A copy of the real site, to plant a fault in."""
    copy = tmp_path / "site"
    shutil.copytree(SITE, copy, ignore=shutil.ignore_patterns("__pycache__", "*.py"))
    return copy


def _plant(site: Path, name: str, body: str) -> Path:
    page = site / name
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>t</title>'
        f'<link rel="stylesheet" href="{"../" * name.count("/")}site.css"></head><body>' + body + "</body></html>",
        encoding="utf-8",
    )
    return page


def _problems(site: Path) -> list[str]:
    return check_site.check(site, serve=False)


# The real site


def test_the_real_site_passes_every_rule_and_is_served_on_this_computers_own_address():
    assert check_site.check(SITE, serve=True) == []


def test_the_documents_privacy_and_terms_exist_and_home_and_prices_wait_for_their_drawing():
    for name in ("docs/index.html", "privacy.html", "terms.html", "site.css"):
        assert (SITE / name).is_file(), name
    assert not (SITE / "index.html").exists() and not (SITE / "prices.html").exists()


def test_privacy_and_terms_say_at_the_top_that_they_are_drafts():
    for name in ("privacy.html", "terms.html"):
        text = check_site.page_text((SITE / name).read_text(encoding="utf-8"))
        assert text.lstrip().startswith(check_site.DRAFT_LINE), name


def test_privacy_says_what_the_app_does_today_and_what_the_service_will_never_hold():
    text = check_site.page_text((SITE / "privacy.html").read_text(encoding="utf-8"))
    for said in ("no account", "usage statistics", "does not exist yet", "never"):
        assert said in text.lower(), said


# Links


def test_a_link_to_a_page_that_does_not_exist_is_found(site: Path):
    _plant(site, "docs/broken.html", '<a href="prices.html">Prices</a>')
    assert any("docs/broken.html" in p and "prices.html" in p for p in _problems(site))


def test_a_link_to_an_anchor_that_does_not_exist_is_found(site: Path):
    _plant(site, "docs/anchor.html", '<a href="../privacy.html#nowhere">x</a>')
    assert any("#nowhere" in p for p in _problems(site))


def test_a_link_out_of_the_site_folder_is_refused(site: Path):
    _plant(site, "docs/out.html", '<a href="../../README.md">x</a>')
    assert any("docs/out.html" in p for p in _problems(site))


def test_a_folder_link_resolves_to_its_index(site: Path):
    _plant(site, "docs/folder.html", '<a href="./">Documents</a> <a href="../docs/">again</a>')
    assert _problems(site) == []


# Nothing from elsewhere


@pytest.mark.parametrize(
    "body",
    [
        '<a href="https://example.test/">x</a>',
        '<img src="//cdn.example.test/a.png" alt="">',
        '<script src="a.js"></script>',
        "<script>1</script>",
        '<iframe src="a.html"></iframe>',
        '<form action="a.html"></form>',
        '<a href="mailto:someone@example.test">x</a>',
        "<p>see http:a</p>",
        '<style>@import "a.css";</style>',
    ],
)
def test_a_page_that_would_call_the_network_is_refused(site: Path, body: str):
    _plant(site, "docs/net.html", body)
    assert any("docs/net.html" in p for p in _problems(site)), body


@pytest.mark.parametrize("rule", ['@import "a.css";', "body { background: url(https://example.test/a.png); }", "body { background: url(//example.test/a.png); }"])
def test_a_stylesheet_that_would_call_the_network_is_refused(site: Path, rule: str):
    css = site / "site.css"
    css.write_text(css.read_text(encoding="utf-8") + "\n" + rule + "\n", encoding="utf-8")
    assert any("site.css" in p for p in _problems(site)), rule


# Prices and limits


def test_the_limits_are_read_from_free_and_pro():
    rows = check_site.free_and_pro_rows()
    assert ["Workspaces", "3", "no limit"] in rows
    assert ["Live links open at once", "1", "25"] in rows


def test_a_limits_table_that_differs_from_free_and_pro_is_refused(site: Path):
    page = site / "docs" / "free-and-pro.html"
    html = page.read_text(encoding="utf-8")
    assert "<td>3</td>" in html
    page.write_text(html.replace("<td>3</td>", "<td>4</td>", 1), encoding="utf-8")
    assert any("free-and-pro" in p for p in _problems(site))


def test_a_price_that_free_and_pro_does_not_name_is_refused(site: Path):
    _plant(site, "docs/price.html", "<p>Pro costs $8.99 a month.</p>")
    assert any("$8.99" in p for p in _problems(site))


def test_a_price_that_free_and_pro_names_is_allowed(site: Path):
    _plant(site, "docs/price.html", "<p>Pro costs $9.99 a month, or $199 once.</p>")
    assert _problems(site) == []


# Names


@pytest.mark.parametrize("name", ["Hermes", "nous research", "Electron", "Stripe", "Cloudflare"])
def test_another_product_named_on_a_page_is_refused(site: Path, name: str):
    _plant(site, "docs/name.html", f"<p>Built with {name}.</p>")
    assert any("docs/name.html" in p for p in _problems(site)), name


def test_a_word_that_only_contains_a_name_is_not_a_name(site: Path):
    _plant(site, "docs/name.html", "<p>A stripey cloud.</p>")
    assert _problems(site) == []


# The tokens


def test_the_tokens_in_site_css_are_the_kits(site: Path):
    tokens = check_site.kit_tokens()
    assert tokens["--color-canvas"] == "#eae4da"
    css = (site / "site.css").read_text(encoding="utf-8")
    (site / "site.css").write_text(css.replace("--color-canvas: #eae4da;", "--color-canvas: #ffffff;"), encoding="utf-8")
    assert any("tokens" in p for p in _problems(site))
    check_site.build(site)
    assert _problems(site) == []


def test_a_colour_outside_the_tokens_is_refused(site: Path):
    css = site / "site.css"
    css.write_text(css.read_text(encoding="utf-8") + "\nh1 { color: #123456; }\n", encoding="utf-8")
    assert any("#123456" in p for p in _problems(site))


# Serving


def test_serving_finds_a_file_that_does_not_answer(site: Path):
    problems = check_site.served(site, ["docs/index.html", "gone.html"])
    assert len(problems) == 1 and "gone.html" in problems[0]
