<div align="center">

[English](README.md) | [한국어](README.ko.md) | [日本語](README.ja.md) | **简体中文** | [繁體中文](README.zh-HK.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/art/banner-dark.svg">
  <img src="docs/art/banner-light.svg" width="100%" alt="两个月内的记忆保持率。不复习时会降到约 20%。在 10 分钟、1 天、1 周和 1 个月时各复习一次，就能一直保持在 90% 以上。">
</picture>

# Ebbinghaus Reviewer

**记下你学过的内容。在快要忘记之前复习它。**

适用于终端和本地 Web 应用的间隔重复工具，<br>
可选用 Ebbinghaus 阶梯、FSRS-6 或 SM-2 来安排复习。

[![CI](https://github.com/jumincho/ebbinghaus-reviewer/actions/workflows/ci.yml/badge.svg)](https://github.com/jumincho/ebbinghaus-reviewer/actions/workflows/ci.yml)
[![Python 3.11 to 3.15](https://img.shields.io/badge/python-3.11%20to%203.15-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![mypy strict](https://img.shields.io/badge/types-mypy%20strict-2A6DB2)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

### [试用在线演示](https://jumincho.github.io/ebbinghaus-reviewer/)

</div>

## 为什么

Hermann Ebbinghaus 在 1885 年发现，人学到的东西大多会在一天之内忘掉，而每次在恰当的时机复习，都会让下一次遗忘来得更慢。Ebbinghaus Reviewer 把这个发现变成一种习惯。学完一样东西，就马上把它记下来。在你快要忘记的时候，它会回来让你复习。你给自己记住的程度打个分，下一次的间隔就会变长。每个条目都带有一个《模拟人生》风格的 **Plumbob**（头顶上的菱形水晶），一眼就能看出它的状态：记忆新鲜时是绿色，到期后变成黄色，快要忘记时变成红色。

## 在浏览器中试用

[演示网站](https://jumincho.github.io/ebbinghaus-reviewer/)无需安装，所有数据都只保存在你的浏览器中。

* **遗忘曲线。** 拖动浏览两个月的时间，分别查看每种策略在复习和不复习时的回忆概率。
* **试玩区。** 复习一个示例集合，让时间快进，看看 Plumbob 如何变化。
* **真正的命令行。** 真实的 `ebbinghaus` 包通过 [Pyodide](https://pyodide.org/) 在网页中运行，交互式复习也能用。

<p align="center">
  <a href="https://jumincho.github.io/ebbinghaus-reviewer/#terminal">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/terminal-dark.png">
      <img src="docs/screenshots/terminal-light.png" width="88%" alt="演示网站的终端在浏览器中运行 ebbinghaus demo 和 ebbinghaus due">
    </picture>
  </a>
</p>

## 功能特性

* **三种调度器，可按条目选择。** 固定的 *Ebbinghaus 阶梯*（10 分钟、1 天、1 周、1 个月，之后即为已掌握），**FSRS-6**（Anki 使用的现代记忆模型，已对照其参考实现验证），或经典的 *SM-2*。
* **每个条目都有 Plumbob。** 记忆新鲜时是开心的绿色，到期后变成黄色，回忆概率降到 80% 以下时变成担忧的红色。今日页面和 `stats` 会显示整个集合的 Plumbob。
* **终端优先。** 提供 `add`、`due`、交互式的 `review`、`agenda`、`stats`、`show`、`edit`、`restart` 等命令，并用 Rich 输出易读的表格。
* **本地 Web 应用。** 包括仪表盘、在你尝试回忆之前隐藏笔记的复习界面、带复习历史和遗忘曲线图的条目页面，以及日程页面。无需 JavaScript 即可使用，也支持深色模式。
* **数据归你所有。** 全部数据都保存在用户数据目录下的一个 SQLite 文件中。支持带版本号的 JSON 导出，导入时会先完整检查整个文件，确认无误后才添加内容。
* **为长期维护而构建。** 调度规则均为纯函数，并经过基于属性的测试。数据库 schema 迁移带有版本号，类型检查使用 mypy 严格模式，CI 覆盖 Python 3.11 至 3.15。

## 安装

需要 Python 3.11 或更高版本。使用 [uv](https://docs.astral.sh/uv/)：

```bash
uv tool install "ebbinghaus-reviewer[web] @ git+https://github.com/jumincho/ebbinghaus-reviewer"
```

或者使用 pip：

```bash
pip install "ebbinghaus-reviewer[web] @ git+https://github.com/jumincho/ebbinghaus-reviewer"
```

如果只需要命令行，可以去掉 `[web]`。

## 快速开始

```bash
ebbinghaus demo      # 载入示例集合，先体验一下
ebbinghaus due       # 现在该复习什么？
ebbinghaus review    # 开始复习
ebbinghaus serve     # Web 应用：http://127.0.0.1:8000
```

`demo` 只能在空集合上运行，除非加上 `--force`。传入 `--db demo.sqlite3` 即可在单独的文件中试用。

## 命令行

在示例集合上的一次会话：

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

| 命令 | 作用 |
| --- | --- |
| `ebbinghaus add TITLE [-n NOTES] [-s SUBJECT] [--strategy ladder\|fsrs\|sm2] [--studied WHEN]` | 记录你学过的内容。用 `--studied "2h ago"` 可以补记更早的学习。 |
| `ebbinghaus due [-s SUBJECT] [--limit N]` | 列出当前到期的条目，逾期最久的排在最前。 |
| `ebbinghaus review [ID] [-s SUBJECT] [--limit N]` | 逐个复习到期条目，每个都用 a、h、g 或 e 评分。 |
| `ebbinghaus grade ID {again,hard,good,easy}` | 不经交互式提示，直接记录一次复习。 |
| `ebbinghaus list [-s SUBJECT] [--active]` | 列出所有条目及其复习安排。 |
| `ebbinghaus show ID` | 显示单个条目及其完整的复习历史。 |
| `ebbinghaus agenda [--days N] [-s SUBJECT]` | 按天列出接下来的复习。逾期的条目算在今天。 |
| `ebbinghaus stats` | 显示总数、到期数量、连续复习天数、30 天回忆率和整个集合的 Plumbob。 |
| `ebbinghaus edit ID [--title TITLE] [-n NOTES] [-s SUBJECT \| --clear-subject]` | 修改条目的文字内容，复习安排保持不变。 |
| `ebbinghaus restart ID [--strategy ladder\|fsrs\|sm2]` | 让条目的复习安排从头开始，也可以同时换用另一种策略。 |
| `ebbinghaus delete ID [-y]` | 删除条目及其历史记录。 |
| `ebbinghaus export [-o FILE]`, `ebbinghaus import FILE` | 以 JSON 格式备份或恢复集合。 |
| `ebbinghaus demo [--force]` | 载入示例集合。加上 `--force` 时，即使集合不为空也会添加进去。 |
| `ebbinghaus serve [--host HOST] [--port PORT]` | 运行 Web 应用（需要 `web` 可选依赖）。 |

每个命令都支持 `--help`。集合保存在所用平台的用户数据目录中，例如 Linux 上的 `~/.local/share/ebbinghaus-reviewer/`。如需使用多个集合，可以用 `--db` 或 `EBBINGHAUS_DB` 环境变量指向另一个文件。如果文件里存放的是其他程序的数据库，它会拒绝打开，绝不会修改该文件。

## Web 应用

`ebbinghaus serve` 会基于同一个 SQLite 文件启动一个本地 Web 应用，因此你可以在终端里记录，在浏览器里复习。

* **今日**（Today）：整个集合的 Plumbob、统计信息、到期条目和快速添加表单。
* **复习**（Review）：一次一张卡片，笔记在你展开之前保持隐藏。
* **条目**（Items）和**条目页面**：复习安排、历史记录、遗忘曲线，以及编辑、重新开始和删除。
* **日程**（Agenda）：接下来每一天要复习的内容。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/today-dark.png">
    <img src="docs/screenshots/today-light.png" width="49%" alt="今日页面，显示整个集合的 Plumbob、统计信息和待复习的条目">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/review-dark.png">
    <img src="docs/screenshots/review-light.png" width="49%" alt="复习页面，显示条目的 Plumbob 和四个评分按钮">
  </picture>
</p>
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/item-dark.png">
    <img src="docs/screenshots/item-light.png" width="80%" alt="条目页面，显示条目的 Plumbob、FSRS 记忆状态和遗忘曲线图">
  </picture>
</p>

这个应用是为你自己的电脑设计的。它监听 `127.0.0.1`，没有账户体系，并且会拒绝其他网站提交给它的表单。不要把它暴露在你不信任的网络中。

## 调度原理

| | Ebbinghaus 阶梯（默认） | FSRS-6 | SM-2 |
| --- | --- | --- | --- |
| **思路** | 固定间隔：10 分钟、1 天、1 周、1 个月 | 在模型估算的回忆概率降到 90% 时复习 | 按简易度系数（ease factor）拉长间隔 |
| **again**（重来） | 回到第一级 | 稳定性下降，难度上升 | 1 天，简易度系数不变 |
| **hard**（困难） | 重复当前这一级 | 小幅增长 | 通过，简易度系数减 0.14 |
| **good**（良好） | 上升一级 | 正常增长 | 通过，简易度系数不变 |
| **easy**（简单） | 上升两级 | 大幅增长，难度下降 | 通过，简易度系数加 0.10 |
| **结束** | 通过 1 个月这一级后即为已掌握 | 不会结束 | 不会结束 |

FSRS 条目带有各自的记忆模型，因此估算的回忆概率遵循 FSRS 的幂律曲线。阶梯和 SM-2 条目使用指数曲线，在到期时恰好降到 90%。无论哪种情况，回忆概率低于 80% 时 Plumbob 都会变红。[`docs/algorithm.md`](docs/algorithm.md) 给出了公式、计算示例和参考文献，[`docs/architecture.md`](docs/architecture.md) 则介绍了分层结构、数据模型、演示网站和测试。

## 项目结构

```text
ebbinghaus-reviewer/
├── src/ebbinghaus_reviewer/
│   ├── scheduling.py     # 评分，以及阶梯、FSRS 和 SM-2 调度器（纯函数）
│   ├── fsrs.py           # FSRS-6 记忆模型
│   ├── retention.py      # 遗忘曲线与回忆概率估算
│   ├── plumbob.py        # 《模拟人生》风格的 Plumbob：fresh、due、fading
│   ├── sprites.py        # 像素画版的 Plumbob
│   ├── models.py         # Item、Review、Stats、AgendaDay，以及条目文字的规则
│   ├── storage.py        # SQLite 存储库，支持 schema 迁移
│   ├── service.py        # Reviewer：CLI 与 Web 共用的用例
│   ├── transfer.py       # 带版本号的 JSON 导出与导入
│   ├── presentation.py   # CLI 与 Web 共用的显示标签
│   ├── cli/              # `ebbinghaus` 命令
│   └── web/              # FastAPI 应用、模板、CSS 和字体
├── site/                 # 演示网站：JavaScript 核心、试玩区、Pyodide 终端
├── tests/                # pytest 与 Hypothesis、黄金用例、浏览器测试
├── scripts/              # 图片素材、黄金用例、网站构建、截图、文字检查
└── docs/                 # 算法、架构、图片素材、截图
```

## 开发

```bash
git clone https://github.com/jumincho/ebbinghaus-reviewer
cd ebbinghaus-reviewer
uv sync --extra web          # 安装本包、web 可选依赖和开发工具

uv run pytest --cov          # 测试
uv run ruff check .          # 代码检查
uv run ruff format .         # 格式化
uv run mypy                  # 严格类型检查
uv run python scripts/check_text.py
```

演示网站需要 Node 24 或更高版本：

```bash
./scripts/build_site.sh _site          # 构建到 _site
node --test "site/tests/*.test.mjs"    # JavaScript 与 Pyodide 测试
python -m http.server -d _site         # 打开 http://localhost:8000
```

## 许可证

[MIT](LICENSE) © 2021 jumincho
