"""The plumbob as pixel art: one 11 by 19 sprite per mood, drawn as crisp SVG.

Each sprite is a grid of letters. Every letter names a colour in the mood's
palette and a dot is a transparent pixel. The diamond, its facets and its
outline are the same for every mood. Only the face and the colours change.

The web app inlines these sprites, and ``scripts/art.py`` reuses them for the
favicon, the README artwork and the demo site, so the plumbob looks the same
everywhere.
"""

from __future__ import annotations

from collections.abc import Mapping
from html import escape
from types import MappingProxyType

from ebbinghaus_reviewer.plumbob import Mood

__all__ = ["HEIGHT", "PALETTES", "PIXELS", "WIDTH", "paths", "runs", "svg"]

WIDTH = 11
HEIGHT = 19

_DIAMOND = (
    ".....O.....",
    "....OWO....",
    "....OLO....",
    "...OWLMO...",
    "...OWLMO...",
    "..OWLLMMO..",
    "..OLLLMMO..",
    ".OLLLLMMMO.",
    ".OLLLLMMMO.",
    "OLLLLLMMMMO",
    ".OMMMMDDDO.",
    ".OMMMMDDDO.",
    "..OMMMDDO..",
    "..OMMMDDO..",
    "...OMMDO...",
    "...OMDDO...",
    "....OMO....",
    "....ODO....",
    ".....O.....",
)
"""Outline (O), gloss (W) and the light (L), mid (M) and dark (D) facets."""

_FACES: Mapping[Mood, str] = {
    # Eyes, rosy cheeks (P) and a smile.
    Mood.FRESH: """
        ...........
        ...K...K...
        ...K...K...
        ..P.....P..
        ...K...K...
        ....KKK....
    """,
    # Eyes and a straight mouth.
    Mood.DUE: """
        ...........
        ...K...K...
        ...K...K...
        ...........
        ...........
        ....KKK....
    """,
    # Small eyes, a bead of sweat (S) and a frown.
    Mood.FADING: """
        ...........
        ........S..
        ...K...KS..
        ...........
        ....KKK....
        ...K...K...
    """,
}
"""Each face covers rows 6 to 11 of the diamond. Dots leave the diamond as it is."""

_FACE_TOP = 6


def _with_face(face: str) -> tuple[str, ...]:
    rows = [list(row) for row in _DIAMOND]
    for dy, line in enumerate(face.split()):
        for x, pixel in enumerate(line):
            if pixel != ".":
                rows[_FACE_TOP + dy][x] = pixel
    return tuple("".join(row) for row in rows)


PIXELS: Mapping[Mood, tuple[str, ...]] = MappingProxyType(
    {mood: _with_face(face) for mood, face in _FACES.items()}
)
"""The sprite of each mood, one string per row, top to bottom."""

PALETTES: Mapping[Mood, Mapping[str, str]] = MappingProxyType(
    {
        Mood.FRESH: MappingProxyType(
            {
                "O": "#145A2E",
                "W": "#E9FFE9",
                "L": "#7CE38B",
                "M": "#3FBF5A",
                "D": "#23934A",
                "K": "#0E3B20",
                "P": "#FF8FB1",
            }
        ),
        Mood.DUE: MappingProxyType(
            {
                "O": "#7A5306",
                "W": "#FFF8D6",
                "L": "#FFE27A",
                "M": "#F5C02B",
                "D": "#D69A0F",
                "K": "#4A3204",
            }
        ),
        Mood.FADING: MappingProxyType(
            {
                "O": "#6E1416",
                "W": "#FFE3DF",
                "L": "#FF9A8F",
                "M": "#EF4F45",
                "D": "#C02E2B",
                "K": "#3F0A0B",
                "S": "#8FD3FF",
            }
        ),
    }
)
"""The colour of each letter, per mood."""


def runs(mood: Mood) -> dict[str, list[tuple[int, int, int]]]:
    """The sprite as horizontal runs, grouped by colour.

    Returns:
        For each colour, a list of ``(x, y, length)`` runs in reading order.
    """
    palette = PALETTES[mood]
    result: dict[str, list[tuple[int, int, int]]] = {}
    for y, row in enumerate(PIXELS[mood]):
        x = 0
        while x < WIDTH:
            pixel = row[x]
            end = x + 1
            while end < WIDTH and row[end] == pixel:
                end += 1
            if pixel != ".":
                result.setdefault(palette[pixel], []).append((x, y, end - x))
            x = end
    return result


def paths(mood: Mood) -> str:
    """The sprite as ``<path>`` elements in sprite pixels, to place inside another SVG."""
    return "".join(
        f'<path fill="{colour}" d="'
        + "".join(f"M{x} {y}h{length}v1h-{length}z" for x, y, length in spans)
        + '"/>'
        for colour, spans in runs(mood).items()
    )


def svg(
    mood: Mood,
    scale: int = 1,
    *,
    label: str | None = None,
    title: str | None = None,
    css_class: str | None = None,
) -> str:
    """The sprite as a standalone ``<svg>`` element.

    Args:
        mood: Which plumbob to draw.
        scale: Size of one sprite pixel in CSS pixels. Whole numbers keep the
            pixels sharp.
        label: Accessible name. Without one the image is decorative and
            hidden from assistive technology.
        title: Tooltip text.
        css_class: Extra classes after ``plumbob plumbob-<mood>``.

    Raises:
        ValueError: If ``scale`` is less than 1.
    """
    if scale < 1:
        raise ValueError(f"scale must be at least 1, got {scale}")
    classes = f"plumbob plumbob-{mood.value}" + (f" {css_class}" if css_class else "")
    role = f'role="img" aria-label="{escape(label)}"' if label else 'aria-hidden="true"'
    tooltip = f"<title>{escape(title)}</title>" if title else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" class="{escape(classes)}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH * scale}" height="{HEIGHT * scale}" '
        f'shape-rendering="crispEdges" {role}>{tooltip}{paths(mood)}</svg>'
    )
