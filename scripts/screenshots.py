"""Take the README screenshots of the web app and the demo site.

Starts the web app on a fresh sample collection, opens each page in Chromium
in light and dark mode, and saves the pictures to ``docs/screenshots``. With
``--site`` it also photographs a built demo site::

    uv run --extra web --group e2e playwright install chromium
    ./scripts/build_site.sh _site
    uv run --extra web --group e2e python scripts/screenshots.py --site _site

CI runs it on every push and uploads the result, so the pictures can be
refreshed without a local browser.
"""

from __future__ import annotations

import argparse
import contextlib
import functools
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from collections.abc import Iterator
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Literal

from playwright.sync_api import Browser, Page, ViewportSize, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
Scheme = Literal["light", "dark"]
SCHEMES: tuple[Scheme, ...] = ("light", "dark")
VIEWPORT: ViewportSize = {"width": 1200, "height": 800}

APP_PAGES = {
    "today": "/",
    "review": "/review",
    "item": "/items/6",
}
"""File name and address of each web app page. Item 6 is an FSRS sample with a review history."""


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def wait_until_up(url: str, timeout: float = 30) -> None:
    deadline = time.monotonic() + timeout
    while True:
        try:
            with urllib.request.urlopen(url, timeout=2):
                return
        except OSError:
            if time.monotonic() > deadline:
                raise
            time.sleep(0.2)


@contextlib.contextmanager
def web_app() -> Iterator[str]:
    """The web app on a fresh sample collection, and its base address."""
    with tempfile.TemporaryDirectory() as folder:
        db = str(Path(folder) / "demo.sqlite3")
        command = [sys.executable, "-m", "ebbinghaus_reviewer", "--db", db]
        subprocess.run([*command, "demo"], check=True, capture_output=True)
        port = free_port()
        server = subprocess.Popen(
            [*command, "serve", "--port", str(port)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            base = f"http://127.0.0.1:{port}"
            wait_until_up(f"{base}/healthz")
            yield base
        finally:
            server.terminate()
            server.wait(timeout=10)


class SiteHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.extensions_map = {
            **self.extensions_map,
            ".mjs": "text/javascript",
            ".wasm": "application/wasm",
        }
        super().__init__(*args, **kwargs)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        """Keep the output clean."""


@contextlib.contextmanager
def static_site(folder: Path) -> Iterator[str]:
    """A built demo site served over HTTP, and its base address."""
    handler = functools.partial(SiteHandler, directory=str(folder))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/"
    finally:
        server.shutdown()
        server.server_close()


def open_page(browser: Browser, scheme: Scheme) -> Page:
    context = browser.new_context(
        color_scheme=scheme,
        reduced_motion="reduce",
        viewport=VIEWPORT,
        device_scale_factor=2,
    )
    return context.new_page()


def shoot_app(browser: Browser, base: str, out: Path) -> None:
    for scheme in SCHEMES:
        page = open_page(browser, scheme)
        for name, path in APP_PAGES.items():
            page.goto(base + path)
            page.wait_for_load_state("networkidle")
            page.screenshot(path=out / f"{name}-{scheme}.png")
            sys.stdout.write(f"saved {name}-{scheme}.png" + "\n")
        page.context.close()


def shoot_site(browser: Browser, base: str, out: Path) -> None:
    for scheme in SCHEMES:
        page = open_page(browser, scheme)
        page.goto(base)
        page.wait_for_load_state("networkidle")
        page.screenshot(path=out / f"site-{scheme}.png")
        sys.stdout.write(f"saved site-{scheme}.png" + "\n")
        terminal = page.locator("#terminal")
        terminal.scroll_into_view_if_needed()
        page.get_by_role("button", name="Start the terminal").click()
        page.locator("#term-output").get_by_text("Due now").wait_for(timeout=120_000)
        page.wait_for_timeout(300)
        terminal.screenshot(path=out / f"terminal-{scheme}.png")
        sys.stdout.write(f"saved terminal-{scheme}.png" + "\n")
        page.context.close()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "docs" / "screenshots")
    parser.add_argument("--site", type=Path, help="a built demo site to photograph too")
    args = parser.parse_args(argv)
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        with web_app() as base:
            shoot_app(browser, base, out)
        if args.site:
            with static_site(args.site) as base:
                shoot_site(browser, base, out)
        browser.close()


if __name__ == "__main__":
    main()
