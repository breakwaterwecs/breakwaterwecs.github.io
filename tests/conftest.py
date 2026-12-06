"""Shared fixtures: a local web server for the site and a headless browser.

External requests (map tiles, Google Fonts, GitHub API, Google Forms) are
blocked by default so the tests are fast and do not depend on other sites.
Set ALLOW_NETWORK=1 to let them through.
"""
from __future__ import annotations

import functools
import http.server
import os
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCREENSHOTS = ROOT / "test-results" / "screenshots"

DESKTOP = {"width": 1366, "height": 800}
MOBILE = {"width": 390, "height": 844}


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):  # keep pytest output clean
        pass


@pytest.fixture(scope="session")
def base_url() -> str:
    handler = functools.partial(_QuietHandler, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


@pytest.fixture(scope="session")
def browser():
    pw_api = pytest.importorskip("playwright.sync_api")
    with pw_api.sync_playwright() as p:
        kwargs = {}
        # Optional: use a specific Chromium build (e.g. CHROMIUM_PATH=/opt/pw-browsers/chromium).
        if os.environ.get("CHROMIUM_PATH"):
            kwargs["executable_path"] = os.environ["CHROMIUM_PATH"]
        b = p.chromium.launch(**kwargs)
        yield b
        b.close()


class PageProbe:
    """A page plus the problems seen while it was used."""

    def __init__(self, page, base_url: str):
        self.page = page
        self.base_url = base_url
        self.js_errors: list[str] = []
        self.console_errors: list[str] = []
        self.broken: list[str] = []

        page.on("pageerror", lambda e: self.js_errors.append(str(e)))
        page.on("console", self._on_console)
        page.on("response", self._on_response)
        page.on("requestfailed", self._on_failed)

    def _local(self, url: str) -> bool:
        return url.startswith(self.base_url)

    def _on_console(self, msg):
        # Blocked external requests show up as "Failed to load resource"; those
        # are covered by _on_response/_on_failed for local URLs instead.
        if msg.type == "error" and "Failed to load resource" not in msg.text:
            self.console_errors.append(msg.text)

    def _on_response(self, resp):
        if self._local(resp.url) and resp.status >= 400:
            self.broken.append(f"{resp.status} {resp.url}")

    def _on_failed(self, req):
        if self._local(req.url):
            self.broken.append(f"failed {req.url}: {req.failure}")

    def goto(self, path: str):
        self.page.goto(f"{self.base_url}/{path}", wait_until="load")
        return self.page

    def assert_clean(self):
        problems = self.js_errors + self.console_errors + self.broken
        assert not problems, "Problems on page:\n  " + "\n  ".join(problems)


def _make_probe(browser, base_url, viewport):
    context = browser.new_context(viewport=viewport)
    if not os.environ.get("ALLOW_NETWORK"):
        context.route(
            "**/*",
            lambda route: route.continue_()
            if route.request.url.startswith(base_url)
            else route.abort(),
        )
    page = context.new_page()
    return context, PageProbe(page, base_url)


@pytest.fixture
def probe(browser, base_url):
    context, p = _make_probe(browser, base_url, DESKTOP)
    yield p
    context.close()


@pytest.fixture
def mobile_probe(browser, base_url):
    context, p = _make_probe(browser, base_url, MOBILE)
    yield p
    context.close()
