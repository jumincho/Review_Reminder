"""Generate the pixel artwork from the plumbob sprites.

Writes:

* the web app's favicon,
* the animated forgetting-curve banner at the top of the README, in a light
  and a dark version,
* the sprite data for the demo site.

Run ``python scripts/art.py`` after changing :mod:`ebbinghaus_reviewer.sprites`
or this script, and commit the result. ``python scripts/art.py --check`` fails
when a generated file is out of date (the test suite runs it).
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from ebbinghaus_reviewer import sprites
from ebbinghaus_reviewer.plumbob import Mood

ROOT = Path(__file__).resolve().parent.parent

# The banner is drawn on a grid of big pixels: 320 by 128 of them, 3 SVG units each.
P = 3
COLUMNS, ROWS = 320, 128
LEFT, RIGHT = 34, 302
TOP, BOTTOM = 28, 106
"""The plot area in banner pixels: full recall at TOP, none at BOTTOM."""

MINUTE = 1.0
HOUR = 60 * MINUTE
DAY = 24 * HOUR
SPAN = 60 * DAY
TAU = 2 * MINUTE
"""The time axis is logarithmic in ``1 + t / TAU``, so the first minutes get room too."""

FRAMES = 70
SWEEP = 0.75
"""The playhead crosses the plot in FRAMES steps during the first SWEEP of the loop."""
LOOP_SECONDS = 12

LADDER = (10 * MINUTE, DAY, 7 * DAY, 30 * DAY)
AFTER_MASTERY = 180 * DAY
"""Interval used to draw the curve once the ladder is finished."""

SAVINGS = (
    (0.0, 1.0),
    (20 * MINUTE, 0.582),
    (HOUR, 0.442),
    (9 * HOUR, 0.358),
    (DAY, 0.337),
    (2 * DAY, 0.278),
    (6 * DAY, 0.254),
    (31 * DAY, 0.211),
    (SPAN, 0.19),
)
"""Ebbinghaus's own savings measurements (1885), used for the curve without reviews."""


@dataclass(frozen=True)
class Theme:
    name: str
    paper: str
    grid: str
    grid_major: str
    ink: str
    muted: str
    line: str
    ghost: str
    spark: str


THEMES = (
    Theme(
        "light",
        "#EEF4FA",
        "#D9E5F0",
        "#BCD0E3",
        "#1A2B48",
        "#536785",
        "#2350C8",
        "#9FB6CD",
        "#3FBF5A",
    ),
    Theme(
        "dark",
        "#0F1A2B",
        "#182740",
        "#233856",
        "#E6EEF8",
        "#9DB0CA",
        "#8CB1FF",
        "#4A6489",
        "#6FDB8A",
    ),
)

# A small pixel font: one string per row, 7 rows, "#" for ink.
GLYPHS: dict[str, tuple[str, ...]] = {
    " ": ("...",) * 7,
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "%": ("##..#", "##..#", "...#.", "..#..", ".#...", "#..##", "#..##"),
    "d": ("....#", "....#", ".##.#", "#..##", "#...#", "#..##", ".##.#"),
    "e": (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    "h": ("#....", "#....", "#.##.", "##..#", "#...#", "#...#", "#...#"),
    "i": ("#", ".", "#", "#", "#", "#", "#"),
    "m": (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#...#", "#...#"),
    "n": (".....", ".....", "#.##.", "##..#", "#...#", "#...#", "#...#"),
    "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    "r": ("....", "....", "#.##", "##..", "#...", "#...", "#..."),
    "s": (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    "t": (".#..", ".#..", "####", ".#..", ".#..", ".#..", "..##"),
    "v": (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "w": (".....", ".....", "#...#", "#...#", "#.#.#", "#.#.#", ".#.#."),
}


def text_width(text: str) -> int:
    return sum(len(GLYPHS[char][0]) + 1 for char in text) - 1


def text_pixels(text: str, x: int, y: int) -> Iterable[tuple[int, int]]:
    """The ink pixels of ``text`` with its top left corner at ``(x, y)``."""
    for char in text:
        glyph = GLYPHS[char]
        for dy, row in enumerate(glyph):
            for dx, pixel in enumerate(row):
                if pixel == "#":
                    yield x + dx, y + dy
        x += len(glyph[0]) + 1


def x_of(t: float) -> float:
    return LEFT + (RIGHT - LEFT) * math.log1p(t / TAU) / math.log1p(SPAN / TAU)


def t_of(x: float) -> float:
    return TAU * math.expm1((x - LEFT) / (RIGHT - LEFT) * math.log1p(SPAN / TAU))


def y_of(recall: float) -> int:
    return round(TOP + (BOTTOM - TOP) * (1 - recall))


def savings(t: float) -> float:
    """Ebbinghaus's savings at ``t``, interpolated on the logarithmic axis."""
    for (t0, r0), (t1, r1) in itertools.pairwise(SAVINGS):
        if t <= t1:
            u0, u1, u = (math.log1p(v / TAU) for v in (t0, t1, t))
            return r0 + (r1 - r0) * (u - u0) / (u1 - u0)
    return SAVINGS[-1][1]


REVIEWS = tuple(sum(LADDER[: i + 1]) for i in range(len(LADDER)))
"""When each review happens: right when it falls due."""


def reviewed(t: float) -> float:
    """Estimated recall with every review on time (90% at each due time)."""
    last, interval = 0.0, LADDER[0]
    for i, moment in enumerate(REVIEWS):
        if t < moment:
            break
        last = moment
        interval = LADDER[i + 1] if i + 1 < len(LADDER) else AFTER_MASTERY
    return float(0.9 ** ((t - last) / interval))


def line_pixels(curve: Callable[[float], float], thickness: int = 2) -> list[tuple[int, int, int]]:
    """A curve as vertical runs ``(x, y, height)``, one per column, without gaps."""
    runs = []
    previous = y_of(curve(0.0))
    for x in range(LEFT, RIGHT + 1):
        y = y_of(curve(t_of(x)))
        top, bottom = min(previous, y), max(previous, y)
        runs.append((x, top, bottom - top + thickness))
        previous = y
    return runs


def rects(cells: Iterable[tuple[int, int, int]], width: int = 1) -> str:
    """Runs ``(x, y, height)`` of banner pixels as SVG path data."""
    return "".join(
        f"M{x * P} {y * P}h{width * P}v{height * P}h{-width * P}z" for x, y, height in cells
    )


def dots(pixels: Iterable[tuple[int, int]]) -> str:
    return rects((x, y, 1) for x, y in pixels)


def sprite(mood: Mood) -> str:
    """The plumbob at banner scale, top left corner at the origin."""
    return "".join(
        f'<path fill="{colour}" d="'
        + "".join(f"M{x * P} {y * P}h{length * P}v{P}h{-length * P}z" for x, y, length in spans)
        + '"/>'
        for colour, spans in sprites.runs(mood).items()
    )


def keyframes(name: str, values: list[str], prop: str) -> str:
    """Discrete keyframes: one value per frame during the sweep, the last one held."""
    lines = [f"@keyframes {name} {{"]
    for frame, value in enumerate(values):
        lines.append(f"{frame * SWEEP * 100 / (len(values) - 1):.3f}%{{{prop}:{value}}}")
    lines.append(f"100%{{{prop}:{values[-1]}}}}}")
    return "".join(lines)


def ladder_mood(x: float) -> Mood:
    upcoming = [moment for moment in REVIEWS if x_of(moment) >= x]
    if upcoming and x_of(upcoming[0]) - x < 4:
        return Mood.DUE
    return Mood.FRESH


def ghost_mood(x: float) -> Mood:
    return Mood.FRESH if t_of(x) < LADDER[0] else Mood.FADING


def banner(theme: Theme) -> str:
    width, height = COLUMNS * P, ROWS * P
    frame_xs = [LEFT + (RIGHT - LEFT) * k / FRAMES for k in range(FRAMES + 1)]

    def rider(
        curve: Callable[[float], float], mood_of: Callable[[float], Mood], name: str
    ) -> tuple[str, str]:
        positions = [
            f"translate({(round(x) - sprites.WIDTH // 2) * P}px,"
            f"{(y_of(curve(t_of(x))) - sprites.HEIGHT - 2) * P}px)"
            for x in frame_xs
        ]
        css = [
            keyframes(f"{name}-move", positions, "transform"),
            f".{name}{{transform:{positions[-1]};"
            f"animation:{name}-move {LOOP_SECONDS}s step-end infinite}}",
        ]
        groups = []
        for mood in Mood:
            shown = ["1" if mood_of(x) is mood else "0" for x in frame_xs]
            if "1" not in shown:
                continue
            css.append(keyframes(f"{name}-{mood.value}", shown, "opacity"))
            css.append(
                f".{name}-{mood.value}{{opacity:{shown[-1]};"
                f"animation:{name}-{mood.value} {LOOP_SECONDS}s step-end infinite}}"
            )
            groups.append(f'<g class="{name}-{mood.value}">{sprite(mood)}</g>')
        return "".join(css), f'<g class="{name}">{"".join(groups)}</g>'

    ladder_css, ladder_rider = rider(reviewed, ladder_mood, "ladder")
    ghost_css, ghost_rider = rider(savings, ghost_mood, "ghost")

    sparks = []
    spark_css = []
    for i, moment in enumerate(REVIEWS):
        x, y = round(x_of(moment)), y_of(1.0)
        ray = [
            (x - 3, y),
            (x + 3, y),
            (x, y - 3),
            (x, y + 3),
            (x - 2, y - 2),
            (x + 2, y - 2),
            (x - 2, y + 2),
            (x + 2, y + 2),
        ]
        at = (x - LEFT) / (RIGHT - LEFT) * SWEEP * 100
        spark_css.append(
            f"@keyframes spark-{i}{{0%,{at:.3f}%{{opacity:0}}{at + 0.3:.3f}%{{opacity:1}}"
            f"{at + 4:.3f}%{{opacity:1}}{at + 4.3:.3f}%,100%{{opacity:0}}}}"
            f".spark-{i}{{opacity:0;animation:spark-{i} {LOOP_SECONDS}s infinite}}"
        )
        sparks.append(f'<path class="spark-{i}" fill="{theme.spark}" d="{dots(ray)}"/>')

    grid_minor = "".join(
        f"M{x * P} {TOP * P - 6 * P}V{BOTTOM * P}" for x in range(LEFT, RIGHT + 1, 8)
    ) + "".join(f"M{LEFT * P} {y * P}H{RIGHT * P}" for y in range(BOTTOM, TOP - 7, -8))
    ticks = [("10m", 10 * MINUTE), ("1h", HOUR), ("1d", DAY), ("1w", 7 * DAY), ("1mo", 30 * DAY)]
    tick_marks = dots((round(x_of(t)), y) for _, t in ticks for y in range(BOTTOM + 2, BOTTOM + 5))
    labels = dots(
        pixel
        for label, t in ticks
        for pixel in text_pixels(label, round(x_of(t)) - text_width(label) // 2, BOTTOM + 7)
    )
    y_labels = dots(
        pixel
        for label, recall in (("100%", 1.0), ("50%", 0.5))
        for pixel in text_pixels(label, LEFT - 3 - text_width(label), y_of(recall) - 3)
    )
    # Each label sits under its curve, where the plumbobs riding above never pass.
    ghost_end = RIGHT - sprites.WIDTH
    ghost_label = dots(
        text_pixels("no review", ghost_end - text_width("no review"), y_of(savings(SPAN)) + 4)
    )
    ladder_x = round(x_of(3 * HOUR))
    ladder_label = dots(text_pixels("reviews on time", ladder_x, y_of(0.9) + 5))
    ghost_line = rects(run for run in line_pixels(savings) if (run[0] - LEFT) % 6 < 4)
    ladder_line = rects(line_pixels(reviewed))
    axis = rects([(LEFT, BOTTOM + 1, 1)], width=RIGHT - LEFT + 1)
    cover_width = (RIGHT - LEFT + 2) * P

    style = (
        "<style>"
        + ladder_css
        + ghost_css
        + "".join(spark_css)
        + f"@keyframes reveal{{0%{{transform:translateX(0)}}{SWEEP * 100}%,100%"
        f"{{transform:translateX({cover_width}px)}}}}"
        f".cover{{transform:translateX({cover_width}px);"
        f"animation:reveal {LOOP_SECONDS}s steps({FRAMES},end) infinite}}"
        f"@keyframes late{{0%,{SWEEP * 100:.0f}%{{opacity:0}}"
        f"{SWEEP * 100 + 2:.0f}%,100%{{opacity:1}}}}"
        f".late{{animation:late {LOOP_SECONDS}s infinite}}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        "</style>"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" shape-rendering="crispEdges" role="img" '
        'aria-label="Recall over two months on a logarithmic time axis. Without reviews it '
        "falls to about 20 percent, as Ebbinghaus measured in 1885. Reviewed at 10 minutes, "
        '1 day, 1 week and 1 month, it never drops below 90 percent.">'
        + style
        + f'<rect width="{width}" height="{height}" fill="{theme.paper}"/>'
        + f'<path fill="{theme.ghost}" d="{ghost_line}"/>'
        + f'<path fill="{theme.line}" d="{ladder_line}"/>'
        + f'<rect class="cover" x="{(LEFT - 1) * P}" y="0" width="{cover_width}" '
        f'height="{(BOTTOM + 1) * P}" fill="{theme.paper}"/>'
        + f'<path stroke="{theme.grid}" stroke-width="1" d="{grid_minor}"/>'
        + f'<path fill="{theme.ink}" d="{axis}{tick_marks}"/>'
        + f'<path fill="{theme.muted}" d="{labels}{y_labels}"/>'
        + f'<path class="late" fill="{theme.muted}" d="{ghost_label}"/>'
        + f'<path class="late" fill="{theme.line}" d="{ladder_label}"/>'
        + "".join(sparks)
        + ghost_rider
        + ladder_rider
        + f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" fill="none" '
        f'stroke="{theme.grid_major}" stroke-width="2"/>' + "</svg>\n"
    )


def favicon() -> str:
    offset = (sprites.HEIGHT - sprites.WIDTH) // 2
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-offset} 0 {sprites.HEIGHT} '
        f'{sprites.HEIGHT}" shape-rendering="crispEdges">{sprites.paths(Mood.FRESH)}</svg>\n'
    )


def site_sprites() -> str:
    data = {
        mood.value: {"pixels": list(sprites.PIXELS[mood]), "palette": dict(sprites.PALETTES[mood])}
        for mood in Mood
    }
    return (
        "// Generated by scripts/art.py from src/ebbinghaus_reviewer/sprites.py. Do not edit.\n"
        f"export const SPRITES = {json.dumps(data, indent=2)};\n"
    )


def outputs() -> dict[Path, str]:
    files = {
        ROOT / "src/ebbinghaus_reviewer/web/static/icon.svg": favicon(),
        ROOT / "site/js/sprites.js": site_sprites(),
    }
    for theme in THEMES:
        files[ROOT / f"docs/art/banner-{theme.name}.svg"] = banner(theme)
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if a file is out of date")
    args = parser.parse_args(argv)
    stale = []
    for path, content in outputs().items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == content:
            continue
        if args.check:
            stale.append(path.relative_to(ROOT).as_posix())
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            print(f"wrote {path.relative_to(ROOT).as_posix()}")  # noqa: T201
    if stale:
        print("out of date, run python scripts/art.py: " + ", ".join(stale))  # noqa: T201
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
