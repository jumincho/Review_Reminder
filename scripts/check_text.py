"""Keep the project's writing plain: no em or en dashes, middle dots or arrows.

The repository's prose joins sentences with full stops, not with dashes,
middle dots or semicolons. This script fails on any of these characters in a
tracked text file, and on a semicolon in the running text of a Markdown
file (code is left alone).

Run it with ``python scripts/check_text.py``. It prints each offending line
and exits with status 1 if there is one.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

BANNED = {
    "\N{EM DASH}": "em dash",
    "\N{EN DASH}": "en dash",
    "\N{MIDDLE DOT}": "middle dot",
    "\N{RIGHTWARDS ARROW}": "arrow",
    "\N{KATAKANA MIDDLE DOT}": "katakana middle dot",
    "\N{FULLWIDTH SEMICOLON}": "fullwidth semicolon",
}
"""Characters that never appear, in any file."""

SKIPPED = {"LICENSE", "uv.lock", "scripts/check_text.py"}
BINARY = {".png", ".pdf", ".ico", ".woff2", ".whl", ".gif", ".jpg", ".webp"}

_FENCE = re.compile(r"^\s*(```|~~~)")
_INLINE_CODE = re.compile(r"`[^`]*`")
_HTML_ENTITY = re.compile(r"&#?\w+;")
_URL = re.compile(r"https?://\S+")


def tracked_files() -> list[Path]:
    listing = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.split()
    return [ROOT / name for name in listing if name not in SKIPPED]


def markdown_prose(lines: list[str]) -> list[tuple[int, str]]:
    """The lines of a Markdown file outside code blocks, with inline code removed."""
    prose: list[tuple[int, str]] = []
    fenced = False
    for number, line in enumerate(lines, start=1):
        if _FENCE.match(line):
            fenced = not fenced
            continue
        if not fenced:
            text = _URL.sub("", _HTML_ENTITY.sub("", _INLINE_CODE.sub("", line)))
            prose.append((number, text))
    return prose


def problems(path: Path) -> list[str]:
    if path.suffix.lower() in BINARY or not path.is_file():
        return []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        return []
    name = path.relative_to(ROOT).as_posix()
    found = [
        f"{name}:{number}: {label}: {line.strip()}"
        for number, line in enumerate(lines, start=1)
        for char, label in BANNED.items()
        if char in line
    ]
    if path.suffix == ".md":
        found += [
            f"{name}:{number}: semicolon in prose: {lines[number - 1].strip()}"
            for number, text in markdown_prose(lines)
            if ";" in text
        ]
    return found


def main() -> int:
    found = [problem for path in tracked_files() for problem in problems(path)]
    for problem in found:
        print(problem)  # noqa: T201 (a command-line tool)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
