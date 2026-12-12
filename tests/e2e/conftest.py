"""Browser tests of the built demo site.

They run only when ``SITE_DIR`` points at a built site and Playwright has a
browser installed::

    node site/build.mjs --wheels dist/site-wheels --out _site
    uv run --group e2e playwright install chromium
    SITE_DIR=_site uv run --group e2e pytest tests/e2e

Set ``SCREENSHOTS`` to a folder to keep a screenshot of each test's page.
"""

from __future__ import annotations

import functools
import importlib.util
import os
import socket
import threading
from collections.abc import Iterator
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.e2e

# Without Playwright (it is in the e2e dependency group) there is nothing to collect.
collect_ignore_glob = [] if importlib.util.find_spec("playwright") else ["test_*.py"]


def site_dir() -> Path | None:
    value = os.environ.get("SITE_DIR")
    path = Path(value) if value else None
    return path if path and (path / "index.html").is_file() else None


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    if site_dir() is None:
        skip = pytest.mark.skip(reason="set SITE_DIR to a built demo site to run browser tests")
        for item in items:
            if "e2e" in item.nodeid:
                item.add_marker(skip)


class QuietHandler(SimpleHTTPRequestHandler):
    timeout = 10
    """Close a connection the browser opened but never used."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.extensions_map = {
            **self.extensions_map,
            ".mjs": "text/javascript",
            ".wasm": "application/wasm",
        }
        super().__init__(*args, **kwargs)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        """Keep the test output clean."""


class SiteServer(ThreadingHTTPServer):
    """Closes the connections that are still open when it is closed.

    Its handler threads are daemon threads that nobody joins, so without this
    a connection the browser keeps open would be left for the garbage
    collector, and pytest reports the unclosed socket.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.connections: set[socket.socket] = set()
        self.lock = threading.Lock()
        super().__init__(*args, **kwargs)

    def process_request(self, request: Any, client_address: Any) -> None:
        with self.lock:
            self.connections.add(request)
        super().process_request(request, client_address)

    def shutdown_request(self, request: Any) -> None:
        with self.lock:
            self.connections.discard(request)
        super().shutdown_request(request)

    def server_close(self) -> None:
        super().server_close()
        with self.lock:
            leftover, self.connections = self.connections, set()
        for connection in leftover:
            connection.close()


@pytest.fixture(scope="session")
def base_url() -> Iterator[str]:
    root = site_dir()
    assert root is not None
    handler = functools.partial(QuietHandler, directory=str(root))
    server = SiteServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}/"
    server.shutdown()
    server.server_close()
