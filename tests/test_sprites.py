"""The pixel plumbob sprites."""

from __future__ import annotations

import re

import pytest

from ebbinghaus_reviewer import sprites
from ebbinghaus_reviewer.plumbob import Mood


@pytest.mark.parametrize("mood", list(Mood))
def test_every_sprite_fills_the_grid_with_known_colours(mood: Mood) -> None:
    rows = sprites.PIXELS[mood]
    assert len(rows) == sprites.HEIGHT
    assert {len(row) for row in rows} == {sprites.WIDTH}
    used = set("".join(rows)) - {"."}
    assert used <= set(sprites.PALETTES[mood])


def test_the_moods_share_the_diamond_and_differ_in_the_face() -> None:
    def shape(mood: Mood) -> list[str]:
        return [re.sub(r"[^.]", "#", row) for row in sprites.PIXELS[mood]]

    fresh, due, fading = (sprites.PIXELS[mood] for mood in Mood)
    assert shape(Mood.FRESH) == shape(Mood.DUE) == shape(Mood.FADING)
    assert fresh != due != fading != fresh
    assert all(row.startswith((".", "O")) for row in fresh)


@pytest.mark.parametrize("mood", list(Mood))
def test_runs_cover_every_visible_pixel_once(mood: Mood) -> None:
    covered = {
        (x + i, y)
        for spans in sprites.runs(mood).values()
        for x, y, length in spans
        for i in range(length)
    }
    visible = {
        (x, y)
        for y, row in enumerate(sprites.PIXELS[mood])
        for x, pixel in enumerate(row)
        if pixel != "."
    }
    assert covered == visible
    assert sum(length for spans in sprites.runs(mood).values() for *_, length in spans) == len(
        visible
    )


def test_svg_is_sized_in_whole_pixels() -> None:
    markup = sprites.svg(Mood.DUE, 3)
    assert 'viewBox="0 0 11 19"' in markup
    assert 'width="33" height="57"' in markup
    assert 'shape-rendering="crispEdges"' in markup
    assert 'class="plumbob plumbob-due"' in markup


def test_an_unlabelled_sprite_is_decorative() -> None:
    assert 'aria-hidden="true"' in sprites.svg(Mood.FRESH)
    assert "role=" not in sprites.svg(Mood.FRESH)


def test_labels_titles_and_classes_are_escaped() -> None:
    markup = sprites.svg(Mood.FADING, label='<b>"x"</b>', title="a & b", css_class='big" onload="x')
    assert 'role="img" aria-label="&lt;b&gt;&quot;x&quot;&lt;/b&gt;"' in markup
    assert "<title>a &amp; b</title>" in markup
    assert 'class="plumbob plumbob-fading big&quot; onload=&quot;x"' in markup


def test_scale_must_be_positive() -> None:
    with pytest.raises(ValueError, match="scale must be at least 1"):
        sprites.svg(Mood.FRESH, 0)
