"""The website's check (stage 7, phase 15). Standard library only.

    python check_site.py            check the site; prints each problem, or one line that all is well
    python check_site.py --build    copy the design kit's tokens into site.css first, then check

What it holds the site to:
- every link resolves to a file of the site (and its anchor, if it names one);
- no page or stylesheet calls anywhere else: no web address, no script, frame or form;
- every dollar amount is one Free and Pro names, and a table marked data-source="free-and-pro"
  equals that page's table row for row;
- no other product is named;
- Privacy and Terms open with the draft line until the Owner accepts them;
- site.css carries the kit's tokens unchanged, and no colour of its own;
- served by the standard library's file server on 127.0.0.1, every page and file answers.

The phases after this one (Home and Prices, D5) add their pages to this folder and pass this check;
they call `check(site)`, never its insides.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import re
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

SITE = Path(__file__).resolve().parent

DRAFT_LINE = "Draft for the Owner to read. Not published."
DRAFTS = ("privacy.html", "terms.html")

# Names that must never appear on the site: the engine and its maker, the engine app's framework,
# and the vendors the design weighed but the Owner has not chosen. Matched as whole words.
OTHER_PRODUCTS = (
    "hermes", "nous research", "nous", "electron", "cloudflare", "hetzner", "paddle", "stripe",
    "postmark", "amazon", "aws", "azure", "pipedream", "composio", "wrangler",
)

TOKENS_BEGIN = "/* The kit's tokens, copied by check_site.py --build from design/kit/src/styles/tokens.css. Do not edit. */"
TOKENS_END = "/* End of the kit's tokens. */"

_MONEY = re.compile(r"\$\d[\d,]*(?:\.\d+)?")
_COLOUR = re.compile(r"#[0-9a-fA-F]{3,8}\b")
_ELSEWHERE = re.compile(r"^\s*(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//|\\\\)")


def _repo_file(relative: str) -> Path:
    """A file of the repository, found upward from here, so the folder can move to its own top folder."""
    for parent in SITE.parents:
        if (parent / relative).is_file():
            return parent / relative
    raise FileNotFoundError(relative)


# Reading pages


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text: list[str] = []
        self.links: list[str] = []
        self.ids: set[str] = set()
        self.tags: set[str] = set()
        self.tables: list[list[list[str]]] = []  # tables marked data-source="free-and-pro"
        self._table: list[list[str]] | None = None
        self._cell: list[str] | None = None
        self._unread = 0  # inside <title> or <style>: not words on the page

    def handle_starttag(self, tag, attrs):
        self.tags.add(tag)
        if tag in ("title", "style"):
            self._unread += 1
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        for name in ("href", "src", "action", "srcset", "poster", "data"):
            if attrs.get(name) is not None:
                self.links.append(attrs[name])
        if tag == "table" and attrs.get("data-source") == "free-and-pro":
            self._table = []
        elif tag == "tr" and self._table is not None:
            self._table.append([])
        elif tag in ("td", "th") and self._table is not None:
            self._cell = []

    def handle_endtag(self, tag):
        if tag in ("title", "style") and self._unread:
            self._unread -= 1
        if tag in ("td", "th") and self._cell is not None and self._table:
            self._table[-1].append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "table" and self._table is not None:
            self.tables.append(self._table)
            self._table = None

    def handle_data(self, data):
        if self._unread:
            return
        self.text.append(data)
        if self._cell is not None:
            self._cell.append(data)


def _read(html: str) -> _Page:
    page = _Page()
    page.feed(html)
    page.close()
    return page


def page_text(html: str) -> str:
    """A page's words, with its spaces folded."""
    return " ".join(" ".join(_read(html).text).split())


def _pages(root: Path) -> list[Path]:
    return sorted(root.rglob("*.html"))


# Free and Pro


def _cells(line: str) -> list[str]:
    return [" ".join(c.replace("**", "").split()) for c in line.strip().strip("|").split("|")]


def free_and_pro_rows() -> list[list[str]]:
    """The table under "## Free and Pro" in docs/product/free-and-pro.md, header row included."""
    lines = _repo_file("docs/product/free-and-pro.md").read_text(encoding="utf-8").splitlines()
    start = lines.index("## Free and Pro")
    rows: list[list[str]] = []
    for line in lines[start + 1 :]:
        if line.startswith("## "):
            break
        if line.startswith("|") and not set(line) <= set("|-: "):
            rows.append(_cells(line))
    return rows


def _prices() -> set[str]:
    return set(_MONEY.findall(_repo_file("docs/product/free-and-pro.md").read_text(encoding="utf-8")))


# The tokens


def kit_tokens() -> dict[str, str]:
    """Every value of the kit's @theme block, in its order; the switch-offs (`initial`) left out."""
    text = _repo_file("design/kit/src/styles/tokens.css").read_text(encoding="utf-8")
    block = text[text.index("@theme {") : text.index("\n}", text.index("@theme {"))]
    found = re.findall(r"^\s*(--[a-z0-9-]+):\s*([^;]+);", block, flags=re.MULTILINE)
    return {name: value.strip() for name, value in found if value.strip() != "initial" and "*" not in name}


def _token_block() -> str:
    lines = [f"  {name}: {value};" for name, value in kit_tokens().items()]
    return "\n".join([TOKENS_BEGIN, ":root {", *lines, "}", TOKENS_END])


def build(root: Path = SITE) -> None:
    """Copy the kit's tokens into site.css, replacing the block between the markers."""
    css_path = root / "site.css"
    css = css_path.read_text(encoding="utf-8")
    if TOKENS_BEGIN in css:
        before = css[: css.index(TOKENS_BEGIN)]
        after = css[css.index(TOKENS_END) + len(TOKENS_END) :]
    else:
        before, after = "", "\n\n" + css
    css_path.write_text(before + _token_block() + after, encoding="utf-8", newline="\n")


# The check


def _names_in(text: str) -> list[str]:
    low = text.lower()
    return [n for n in OTHER_PRODUCTS if re.search(rf"(?<![a-z0-9]){re.escape(n)}(?![a-z0-9])", low)]


def _check_css(root: Path) -> list[str]:
    path = root / "site.css"
    if not path.is_file():
        return ["site.css: missing"]
    css = path.read_text(encoding="utf-8")
    problems = []
    if TOKENS_BEGIN not in css or TOKENS_END not in css:
        problems.append("site.css: the tokens block is missing; run check_site.py --build")
        own = css
    else:
        block = css[css.index(TOKENS_BEGIN) : css.index(TOKENS_END) + len(TOKENS_END)]
        if block != _token_block():
            problems.append("site.css: the tokens differ from the kit's; run check_site.py --build")
        own = css.replace(block, "")
    if re.search(r"@import|https?:|url\(\s*['\"]?\s*(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//)", css):
        problems.append("site.css: calls something outside the site")
    for colour in _COLOUR.findall(re.sub(r"/\*.*?\*/", "", own, flags=re.DOTALL)):
        problems.append(f"site.css: {colour} is not a token")
    if names := _names_in(css):
        problems.append(f"site.css: names another product: {', '.join(names)}")
    return problems


def _target(root: Path, page: Path, link: str) -> tuple[Path | None, str]:
    """The file a relative link reaches inside the site, and its anchor; None if outside the site."""
    path, _, anchor = link.partition("#")
    path = urllib.parse.unquote(path.partition("?")[0])
    target = page if path == "" else (page.parent / path)
    target = target.resolve()
    if not target.is_relative_to(root.resolve()):
        return None, anchor
    if target.is_dir() or path.endswith("/"):
        target = target / "index.html"
    return target, anchor


def check(root: Path = SITE, serve: bool = True) -> list[str]:
    """Every problem with the site in `root`; an empty list when it passes."""
    root = Path(root)
    problems = _check_css(root)
    rows, prices = free_and_pro_rows(), _prices()
    read: dict[Path, _Page] = {}
    for page in _pages(root):
        read[page.resolve()] = _read(page.read_text(encoding="utf-8"))
    for page in _pages(root):
        name = page.relative_to(root).as_posix()
        raw = page.read_text(encoding="utf-8")
        parsed = read[page.resolve()]
        text = " ".join(" ".join(parsed.text).split())
        if re.search(r"https?:|@import", raw, flags=re.IGNORECASE):
            problems.append(f"{name}: names a web address or imports a file")
        for tag in sorted(parsed.tags & {"script", "iframe", "form", "object", "embed", "base"}):
            problems.append(f"{name}: has a <{tag}>")
        for link in parsed.links:
            if _ELSEWHERE.match(link):
                problems.append(f"{name}: links outside the site: {link}")
                continue
            target, anchor = _target(root, page, link)
            if target is None:
                problems.append(f"{name}: links out of the site's folder: {link}")
            elif not target.is_file():
                problems.append(f"{name}: links to a file that does not exist: {link}")
            elif anchor and target.suffix == ".html":
                ids = read[target].ids if target in read else _read(target.read_text(encoding="utf-8")).ids
                if anchor not in ids:
                    problems.append(f"{name}: links to an anchor that does not exist: {link}")
        for amount in _MONEY.findall(text):
            if amount not in prices:
                problems.append(f"{name}: {amount} is not a price in Free and Pro")
        for table in parsed.tables:
            if table != rows:
                problems.append(f"{name}: its table differs from docs/product/free-and-pro.md")
        if names := _names_in(raw):
            problems.append(f"{name}: names another product: {', '.join(names)}")
        if name in DRAFTS and not text.startswith(DRAFT_LINE):
            problems.append(f"{name}: does not open with the draft line")
    if serve and not problems:
        problems += served(root)
    return problems


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):  # nothing about requests is printed
        pass


def served(root: Path, paths: list[str] | None = None) -> list[str]:
    """Serve `root` on 127.0.0.1 and fetch each path (every file of the site by default)."""
    root = Path(root)
    if paths is None:
        paths = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and p.suffix in (".html", ".css", ".png", ".svg", ".webp"))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(root)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    problems = []
    try:
        port = server.server_address[1]
        for path in paths:
            address = f"http://127.0.0.1:{port}/{urllib.parse.quote(path)}"
            try:
                with urllib.request.urlopen(address, timeout=5) as answer:
                    if answer.status != 200:
                        problems.append(f"{path}: answered {answer.status} when served")
            except (urllib.error.URLError, OSError) as error:
                problems.append(f"{path}: did not answer when served ({getattr(error, 'code', error)})")
    finally:
        server.shutdown()
        server.server_close()
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the website's files.")
    parser.add_argument("--build", action="store_true", help="copy the kit's tokens into site.css first")
    args = parser.parse_args(argv)
    if args.build:
        build(SITE)
    problems = check(SITE)
    for problem in problems:
        print(problem)
    if problems:
        print(f"{len(problems)} problem(s).")
        return 1
    pages = _pages(SITE)
    links = sum(len(_read(p.read_text(encoding="utf-8")).links) for p in pages)
    print(f"The site passes: {len(pages)} pages, {links} links, all inside the site; served on 127.0.0.1, every file answered.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
