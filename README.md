<div align="center">

**English** | [한국어](README.ko.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-HK.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/art/banner-dark.svg">
  <img src="docs/art/banner-light.svg" width="100%" alt="Recall over two months. Without reviews it falls to about 20 percent. Reviewed at 10 minutes, 1 day, 1 week and 1 month, it stays above 90 percent.">
</picture>

# Ebbinghaus Reviewer

**Log what you study. Review it right before you forget it.**

A spaced repetition tool for the terminal and a local web app,<br>
scheduled by the Ebbinghaus ladder, FSRS-6 or SM-2.

[![CI](https://github.com/jumincho/ebbinghaus-reviewer/actions/workflows/ci.yml/badge.svg)](https://github.com/jumincho/ebbinghaus-reviewer/actions/workflows/ci.yml)
[![Python 3.11 to 3.15](https://img.shields.io/badge/python-3.11%20to%203.15-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![mypy strict](https://img.shields.io/badge/types-mypy%20strict-2A6DB2)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

### [Try the live demo](https://jumincho.github.io/ebbinghaus-reviewer/)

</div>

## Why

Hermann Ebbinghaus showed in 1885 that you lose most of what you learn within
a day, and that each review at the right moment makes the next loss slower.
Ebbinghaus Reviewer turns that into a habit. Right after you study something,
log it. It comes back for review just as you are about to forget it, you
grade how well you remembered, and the next gap grows. Every item wears a
Sims-style **plumbob** that tells you how it is doing at a glance: green while
it is fresh, yellow once it is due and red when your memory of it is fading.

## Try it in your browser

The [demo site](https://jumincho.github.io/ebbinghaus-reviewer/) needs no
install and keeps everything in your browser.

* **The forgetting curve.** Drag through two months and watch recall with and
  without reviews, for each strategy.
* **A playground.** Review a sample collection, skip ahead in time and see the
  plumbobs change.
* **The real command line.** The actual `ebbinghaus` package runs in the page
  on [Pyodide](https://pyodide.org/), interactive review included.

<p align="center">
  <a href="https://jumincho.github.io/ebbinghaus-reviewer/#terminal">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/terminal-dark.png">
      <img src="docs/screenshots/terminal-light.png" width="88%" alt="The demo site's terminal running ebbinghaus demo and ebbinghaus due in the browser">
    </picture>
  </a>
</p>

## Features

* **Three schedulers, chosen per item.** The fixed *Ebbinghaus ladder*
  (10 minutes, 1 day, 1 week, 1 month, then mastered), **FSRS-6**, the modern
  memory model Anki uses, checked against its reference implementation, or
  classic *SM-2*.
* **A plumbob for every item.** Green and happy while fresh, yellow once due,
  red and worried when recall drops below 80%. The Today page and `stats`
  show the plumbob of the whole collection.
* **Terminal first.** `add`, `due`, an interactive `review`, `agenda`, `stats`,
  `show`, `edit`, `restart` and more, with readable Rich tables.
* **A local web app.** A dashboard, a review screen that hides your notes
  until you have tried to recall, item pages with history and a forgetting
  curve chart, and an agenda. It works without JavaScript and in dark mode.
* **Your data stays yours.** One SQLite file in your user data directory, with
  a versioned JSON export and an import that is checked in full before
  anything is added.
* **Built to last.** Pure, property-tested scheduling rules, versioned schema
  migrations, strict mypy, and CI on Python 3.11 to 3.15.

## Install

Python 3.11 or later. With [uv](https://docs.astral.sh/uv/):

```bash
uv tool install "ebbinghaus-reviewer[web] @ git+https://github.com/jumincho/ebbinghaus-reviewer"
```

Or with pip:

```bash
pip install "ebbinghaus-reviewer[web] @ git+https://github.com/jumincho/ebbinghaus-reviewer"
```

Leave out `[web]` if you only want the command line.

## Quickstart

```bash
ebbinghaus demo      # load a sample collection to explore
ebbinghaus due       # what should I review now?
ebbinghaus review    # review it
ebbinghaus serve     # the web app at http://127.0.0.1:8000
```

`demo` only runs on an empty collection unless you add `--force`. Pass
`--db demo.sqlite3` to try it in a separate file.

## Command line

A session on the sample collection:

```text
$ ebbinghaus add "Pythagorean theorem" --notes "a² + b² = c²" --subject Math --strategy fsrs
Added #10 Pythagorean theorem. First review in 2 days.

$ ebbinghaus due
Due now (4)
┏━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━┓
┃ ID ┃ Item                                  ┃ Schedule    ┃ Next review ┃ Recall* ┃
┡━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━┩
│  6 │ Treaty of Westphalia  History         │ FSRS 4 days │ 11 days ago │   ◆ 78% │
│  4 │ FSRS: what stability means  Learning  │ FSRS 2 days │ 2 days ago  │   ◆ 86% │
│    │ science                               │             │             │         │
│  8 │ Korean spelling: 되 vs 돼  Korean     │ ladder 2/4  │ 2 days ago  │   ◆ 73% │
│  2 │ Krebs cycle: the eight intermediates  │ ladder 3/4  │ 1 day ago   │   ◆ 89% │
│    │ in order  Biology                     │             │             │         │
└────┴───────────────────────────────────────┴─────────────┴─────────────┴─────────┘
*estimated probability of recall right now
◆ plumbob: green = fresh, yellow = due, red = fading

$ ebbinghaus review --limit 1
1 to review. Grade each with a, h, g or e. Press s to skip, q to quit.
╭───────────────────────────────── ◆ #6  History ──────────────────────────────────╮
│ Treaty of Westphalia                                                             │
╰───────── 1/1   FSRS, stability 4 days, difficulty 8.3   due 11 days ago ─────────╯
Recall it, then press Enter to see your notes:
╭───────────────────────────────────── Notes ──────────────────────────────────────╮
│ 1648. It ended the Thirty Years' War and is often called the start of the modern │
│ system of sovereign states.                                                      │
╰──────────────────────────────────────────────────────────────────────────────────╯
[a]gain 1 day   [h]ard 10 days   [g]ood 2 weeks   [e]asy 22 days
Grade: g
good: next review in 2 weeks (Sat 26 Dec 07:09).
Reviewed 1 item.

$ ebbinghaus agenda --days 7
Today 2026-12-12
  ◆ overdue  #4 FSRS: what stability means Learning science
  ◆ overdue  #8 Korean spelling: 되 vs 돼 Korean
  ◆ overdue  #2 Krebs cycle: the eight intermediates in order Biology
  ◆   07:14  #9 French: 'être' in the passé simple French
Monday 2026-12-14
  ◆   07:09  #10 Pythagorean theorem Math
...
```

| Command | What it does |
| --- | --- |
| `ebbinghaus add TITLE [-n NOTES] [-s SUBJECT] [--strategy ladder\|fsrs\|sm2] [--studied WHEN]` | Log something you studied. `--studied "2h ago"` backfills. |
| `ebbinghaus due [-s SUBJECT] [--limit N]` | List what is due now, most overdue first. |
| `ebbinghaus review [ID] [-s SUBJECT] [--limit N]` | Review due items one by one, grading each with a, h, g or e. |
| `ebbinghaus grade ID {again,hard,good,easy}` | Record a review without the interactive prompt. |
| `ebbinghaus list [-s SUBJECT] [--active]` | All items and their schedules. |
| `ebbinghaus show ID` | One item with its full review history. |
| `ebbinghaus agenda [--days N] [-s SUBJECT]` | Upcoming reviews day by day. Overdue ones count as today. |
| `ebbinghaus stats` | Totals, due counts, streak, 30-day recall rate and the collection's plumbob. |
| `ebbinghaus edit ID [--title TITLE] [-n NOTES] [-s SUBJECT \| --clear-subject]` | Change an item's text and keep its schedule. |
| `ebbinghaus restart ID [--strategy ladder\|fsrs\|sm2]` | Start an item's schedule over, optionally with another strategy. |
| `ebbinghaus delete ID [-y]` | Delete an item and its history. |
| `ebbinghaus export [-o FILE]`, `ebbinghaus import FILE` | Back up or restore the collection as JSON. |
| `ebbinghaus demo [--force]` | Load the sample collection. `--force` adds it to a collection that is not empty. |
| `ebbinghaus serve [--host HOST] [--port PORT]` | Run the web app (needs the `web` extra). |

Every command has `--help`. The collection lives in your platform's user data
directory, for example `~/.local/share/ebbinghaus-reviewer/` on Linux. Point
`--db` or the `EBBINGHAUS_DB` environment variable at another file to keep
several collections. A file that holds another program's database is refused,
never modified.

## Web app

`ebbinghaus serve` starts a local web app over the same SQLite file, so you
can log in the terminal and review in the browser.

* **Today**: the collection's plumbob, statistics, what is due and a quick add form.
* **Review**: one card at a time, with your notes hidden until you open them.
* **Items** and **item pages**: schedule, history, the forgetting curve, edit, restart and delete.
* **Agenda**: what comes up on each of the next days.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/today-dark.png">
    <img src="docs/screenshots/today-light.png" width="49%" alt="Today page with the collection's plumbob, statistics and the items due for review">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/review-dark.png">
    <img src="docs/screenshots/review-light.png" width="49%" alt="Review page with the item's plumbob and the four grade buttons">
  </picture>
</p>
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/item-dark.png">
    <img src="docs/screenshots/item-light.png" width="80%" alt="Item page with its plumbob, its FSRS memory and the forgetting curve chart">
  </picture>
</p>

The app is meant for your own machine. It listens on `127.0.0.1`, has no
accounts and refuses forms that other websites submit to it. Do not expose it
to a network you do not trust.

## How scheduling works

| | Ebbinghaus ladder (default) | FSRS-6 | SM-2 |
| --- | --- | --- | --- |
| **Idea** | fixed gaps of 10 minutes, 1 day, 1 week, 1 month | review when the modelled recall falls to 90% | grow the gap by an ease factor |
| **again** | back to the first rung | stability drops, difficulty rises | 1 day, ease kept |
| **hard** | repeat the current rung | small growth | pass, ease minus 0.14 |
| **good** | climb one rung | normal growth | pass, ease kept |
| **easy** | climb two rungs | large growth, difficulty falls | pass, ease plus 0.10 |
| **Ends** | mastered after the 1 month rung | never | never |

FSRS items carry their own memory model, so their estimated recall follows
the FSRS power-law curve. Ladder and SM-2 items get an exponential curve that
reaches 90% exactly when they are due. Either way the plumbob turns red below
80%. [`docs/algorithm.md`](docs/algorithm.md) has the formulas, worked
examples and references, and [`docs/architecture.md`](docs/architecture.md)
covers the layers, the data model, the demo site and the tests.

## Project structure

```text
ebbinghaus-reviewer/
├── src/ebbinghaus_reviewer/
│   ├── scheduling.py     # grades and the ladder, FSRS and SM-2 schedulers (pure)
│   ├── fsrs.py           # the FSRS-6 memory model
│   ├── retention.py      # forgetting curves and the recall estimate
│   ├── plumbob.py        # the Sims-style plumbob: fresh, due, fading
│   ├── sprites.py        # the plumbob as pixel art
│   ├── models.py         # Item, Review, Stats, AgendaDay and the rules for item text
│   ├── storage.py        # SQLite repository with schema migrations
│   ├── service.py        # Reviewer: the use cases shared by CLI and web
│   ├── transfer.py       # versioned JSON export and import
│   ├── presentation.py   # labels shared by CLI and web
│   ├── cli/              # the `ebbinghaus` command
│   └── web/              # FastAPI app, templates, CSS and fonts
├── site/                 # the demo site: JavaScript core, playground, Pyodide terminal
├── tests/                # pytest and Hypothesis, golden cases, browser tests
├── scripts/              # artwork, golden cases, site build, screenshots, text check
└── docs/                 # algorithm, architecture, artwork, screenshots
```

## Development

```bash
git clone https://github.com/jumincho/ebbinghaus-reviewer
cd ebbinghaus-reviewer
uv sync --extra web          # the package, the web extra and the dev tools

uv run pytest --cov          # tests
uv run ruff check .          # lint
uv run ruff format .         # format
uv run mypy                  # strict type check
uv run python scripts/check_text.py
```

The demo site needs Node 24 or later:

```bash
./scripts/build_site.sh _site          # build into _site
node --test "site/tests/*.test.mjs"    # JavaScript and Pyodide tests
python -m http.server -d _site         # open http://localhost:8000
```

## License

[MIT](LICENSE) © 2021 jumincho
