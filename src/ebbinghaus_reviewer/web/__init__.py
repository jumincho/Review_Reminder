"""Optional local web app (install the ``web`` extra).

* :mod:`.app` builds the FastAPI application (:func:`create_app`).
* :mod:`.routes` holds the pages.
* :mod:`.chart` computes the forgetting-curve chart.

The pixel plumbob comes from :mod:`ebbinghaus_reviewer.sprites`.

Importing this package does not import FastAPI. :func:`create_app` is loaded
on first use, so the core library stays light on dependencies.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ebbinghaus_reviewer.web.app import create_app

__all__ = ["create_app"]


def __getattr__(name: str) -> Any:
    if name == "create_app":
        from ebbinghaus_reviewer.web.app import create_app

        return create_app
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
