<div align="center">

[English](README.md) | [한국어](README.ko.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | **繁體中文**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/art/banner-dark.svg">
  <img src="docs/art/banner-light.svg" width="100%" alt="兩個月內的回想率。不溫習的話，會跌至大約 20%。在 10 分鐘、1 日、1 星期及 1 個月時溫習，就會一直保持在 90% 以上。">
</picture>

# Ebbinghaus Reviewer

**記下你學過的內容。在快要忘記之前溫習。**

一個適用於終端機及本機網頁應用程式的間隔重複工具，<br>
以 Ebbinghaus 階梯、FSRS-6 或 SM-2 安排溫習時間。

[![CI](https://github.com/jumincho/ebbinghaus-reviewer/actions/workflows/ci.yml/badge.svg)](https://github.com/jumincho/ebbinghaus-reviewer/actions/workflows/ci.yml)
[![Python 3.11 to 3.15](https://img.shields.io/badge/python-3.11%20to%203.15-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![mypy strict](https://img.shields.io/badge/types-mypy%20strict-2A6DB2)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

### [試用網上示範](https://jumincho.github.io/ebbinghaus-reviewer/)

</div>

## 為甚麼要用

Hermann Ebbinghaus 在 1885 年發現，人學到的東西大部分會在一日之內忘記，而每次在適當的時候溫習，都會令下一次遺忘來得更慢。Ebbinghaus Reviewer 把這個發現變成一種習慣。剛學完一樣東西，就立即把它記錄下來。到你快要忘記的時候，它會再拿出來讓你溫習。你為自己記得多少評分，下一次的間隔便會隨之拉長。每個條目都附有一個《模擬市民》（The Sims）風格的 **Plumbob**（頭頂上的菱形水晶），一眼便看得出它的狀態。記憶仍然清晰時是綠色，到期後轉為黃色，快將忘記時變成紅色。

## 在瀏覽器中試用

[示範網站](https://jumincho.github.io/ebbinghaus-reviewer/)毋須安裝，所有資料都只會保存在你的瀏覽器內。

* **遺忘曲線。** 拖動橫跨兩個月的時間軸，比較每種策略在有溫習和沒有溫習時的回想率。
* **試玩區。** 溫習一個範例集合，把時間快進，看看 Plumbob 如何轉變。
* **真正的命令列。** 真正的 `ebbinghaus` 套件透過 [Pyodide](https://pyodide.org/) 在網頁中執行，連互動式溫習也包括在內。

<p align="center">
  <a href="https://jumincho.github.io/ebbinghaus-reviewer/#terminal">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/terminal-dark.png">
      <img src="docs/screenshots/terminal-light.png" width="88%" alt="示範網站的終端機在瀏覽器中執行 ebbinghaus demo 及 ebbinghaus due">
    </picture>
  </a>
</p>

## 功能

* **三種排程器，每個條目各自選擇。** 固定的 *Ebbinghaus 階梯*（10 分鐘、1 日、1 星期、1 個月，之後即視為已掌握），Anki 採用的現代記憶模型 **FSRS-6**（已對照其參考實作驗證），或經典的 *SM-2*。
* **每個條目都有 Plumbob。** 記憶清晰時是開心的綠色，到期後轉為黃色，回想率跌至 80% 以下時變成擔心的紅色。今日頁面及 `stats` 會顯示整個集合的 Plumbob。
* **以終端機為先。** 提供 `add`、`due`、互動式的 `review`、`agenda`、`stats`、`show`、`edit`、`restart` 等指令，並以易讀的 Rich 表格顯示結果。
* **本機網頁應用程式。** 設有儀表板、在你嘗試回想之前會隱藏筆記的溫習介面、附有溫習紀錄及遺忘曲線圖表的條目頁面，以及日程表。毋須 JavaScript 亦能運作，並支援深色模式。
* **你的資料由你掌握。** 所有資料都儲存在用戶資料目錄中的一個 SQLite 檔案內，並支援附有版本號的 JSON 匯出。匯入時會先完整檢查整個檔案，確認無誤後才加入任何內容。
* **為長遠維護而打造。** 排程規則均為純函數，並經過基於屬性的測試。資料庫 schema 設有版本號並透過遷移升級，類型註解通過 mypy 嚴格模式檢查，CI 涵蓋 Python 3.11 至 3.15。

## 安裝

需要 Python 3.11 或以上版本。使用 [uv](https://docs.astral.sh/uv/)：

```bash
uv tool install "ebbinghaus-reviewer[web] @ git+https://github.com/jumincho/ebbinghaus-reviewer"
```

或使用 pip：

```bash
pip install "ebbinghaus-reviewer[web] @ git+https://github.com/jumincho/ebbinghaus-reviewer"
```

如只需要命令列，可略去 `[web]`。

## 快速開始

```bash
ebbinghaus demo      # 載入範例集合，先探索一下
ebbinghaus due       # 現在要溫習甚麼？
ebbinghaus review    # 開始溫習
ebbinghaus serve     # 網頁應用程式位於 http://127.0.0.1:8000
```

`demo` 指令只能在空集合上執行，除非加上 `--force`。加上 `--db demo.sqlite3` 便可在另一個檔案中試用。

## 命令列

在範例集合上的一次操作：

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

| 指令 | 用途 |
| --- | --- |
| `ebbinghaus add TITLE [-n NOTES] [-s SUBJECT] [--strategy ladder\|fsrs\|sm2] [--studied WHEN]` | 記錄學過的內容。可用 `--studied "2h ago"` 補記較早前的學習。 |
| `ebbinghaus due [-s SUBJECT] [--limit N]` | 列出現時到期的條目，逾期最久的排在最前。 |
| `ebbinghaus review [ID] [-s SUBJECT] [--limit N]` | 逐一溫習到期條目，每項以 a、h、g 或 e 評分。 |
| `ebbinghaus grade ID {again,hard,good,easy}` | 毋須經過互動提示，直接記錄一次溫習。 |
| `ebbinghaus list [-s SUBJECT] [--active]` | 列出所有條目及其排程。 |
| `ebbinghaus show ID` | 顯示單一條目及其完整溫習紀錄。 |
| `ebbinghaus agenda [--days N] [-s SUBJECT]` | 按日列出即將進行的溫習。逾期的條目會算在今日。 |
| `ebbinghaus stats` | 顯示總數、到期數量、連續溫習日數、30 日回想率及整個集合的 Plumbob。 |
| `ebbinghaus edit ID [--title TITLE] [-n NOTES] [-s SUBJECT \| --clear-subject]` | 修改條目的文字，排程維持不變。 |
| `ebbinghaus restart ID [--strategy ladder\|fsrs\|sm2]` | 讓條目的排程從頭開始，並可同時切換策略。 |
| `ebbinghaus delete ID [-y]` | 刪除條目及其紀錄。 |
| `ebbinghaus export [-o FILE]`, `ebbinghaus import FILE` | 以 JSON 格式備份或還原集合。 |
| `ebbinghaus demo [--force]` | 載入範例集合。加上 `--force` 時，即使集合並非空的亦會加入。 |
| `ebbinghaus serve [--host HOST] [--port PORT]` | 執行網頁應用程式（需要 `web` 可選依賴）。 |

每個指令都有 `--help`。集合儲存在你所用平台的用戶資料目錄中，例如 Linux 上的 `~/.local/share/ebbinghaus-reviewer/`。如要使用多個集合，可透過 `--db` 或 `EBBINGHAUS_DB` 環境變數指向另一個檔案。若檔案載有其他程式的資料庫，它會拒絕開啟，絕不會修改該檔案。

## 網頁應用程式

`ebbinghaus serve` 會啟動一個本機網頁應用程式，與命令列共用同一個 SQLite 檔案，因此你可以在終端機記錄、在瀏覽器溫習。

* **今日**（*Today*）：整個集合的 Plumbob、統計數字、到期條目及快速新增表格。
* **溫習**（*Review*）：每次顯示一張卡片，筆記在你打開之前會一直隱藏。
* **條目**（*Items*）及**條目頁面**：排程、紀錄、遺忘曲線，以及編輯、重新開始和刪除。
* **日程表**（*Agenda*）：未來每一日會出現的溫習。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/today-dark.png">
    <img src="docs/screenshots/today-light.png" width="49%" alt="今日頁面，顯示整個集合的 Plumbob、統計數字及待溫習的條目">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/review-dark.png">
    <img src="docs/screenshots/review-light.png" width="49%" alt="溫習頁面，顯示條目的 Plumbob 及四個評分按鈕">
  </picture>
</p>
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/item-dark.png">
    <img src="docs/screenshots/item-light.png" width="80%" alt="條目頁面，顯示 Plumbob、FSRS 記憶狀態及遺忘曲線圖表">
  </picture>
</p>

此應用程式是為你自己的電腦而設。它監聽 `127.0.0.1`，沒有帳戶系統，並會拒絕其他網站提交給它的表格。切勿把它暴露在你不信任的網絡上。

## 排程運作方式

| | Ebbinghaus 階梯（預設） | FSRS-6 | SM-2 |
| --- | --- | --- | --- |
| **概念** | 固定間隔：10 分鐘、1 日、1 星期、1 個月 | 當模型估算的回想率跌至 90% 時溫習 | 按容易度因子（ease factor）拉長間隔 |
| **重來**（*again*） | 返回第一級 | 穩定度下降，難度上升 | 1 日，容易度因子不變 |
| **困難**（*hard*） | 重複目前這一級 | 小幅增長 | 通過，容易度因子減 0.14 |
| **良好**（*good*） | 上升一級 | 正常增長 | 通過，容易度因子不變 |
| **簡單**（*easy*） | 上升兩級 | 大幅增長，難度下降 | 通過，容易度因子加 0.10 |
| **終點** | 完成 1 個月那一級後即視為已掌握 | 沒有 | 沒有 |

FSRS 條目各自帶有記憶模型，所以其估算回想率依循 FSRS 的冪律曲線。階梯及 SM-2 條目則使用指數曲線，在到期時剛好降至 90%。無論是哪一種，當估算值跌至 80% 以下時，Plumbob 都會變成紅色。[`docs/algorithm.md`](docs/algorithm.md) 載有公式、計算示例及參考文獻，[`docs/architecture.md`](docs/architecture.md) 則說明分層結構、資料模型、示範網站及測試。

## 項目結構

```text
ebbinghaus-reviewer/
├── src/ebbinghaus_reviewer/
│   ├── scheduling.py     # 評分，以及階梯、FSRS 及 SM-2 排程器（純函數）
│   ├── fsrs.py           # FSRS-6 記憶模型
│   ├── retention.py      # 遺忘曲線及回想率估算
│   ├── plumbob.py        # 《模擬市民》風格的 Plumbob：fresh、due、fading
│   ├── sprites.py        # 以像素畫呈現的 Plumbob
│   ├── models.py         # Item、Review、Stats、AgendaDay，以及條目文字的規則
│   ├── storage.py        # SQLite 儲存庫，支援 schema 遷移
│   ├── service.py        # Reviewer：CLI 與網頁版共用的使用案例
│   ├── transfer.py       # 附版本號的 JSON 匯出及匯入
│   ├── presentation.py   # CLI 與網頁版共用的顯示標籤
│   ├── cli/              # `ebbinghaus` 指令
│   └── web/              # FastAPI 應用程式、模板、CSS 及字型
├── site/                 # 示範網站：JavaScript 核心、試玩區、Pyodide 終端機
├── tests/                # pytest 及 Hypothesis、黃金測試案例、瀏覽器測試
├── scripts/              # 美術圖像、黃金測試案例、網站建置、截圖、文字檢查
└── docs/                 # 演算法、架構、美術圖像、截圖
```

## 開發

```bash
git clone https://github.com/jumincho/ebbinghaus-reviewer
cd ebbinghaus-reviewer
uv sync --extra web          # 套件、web 可選依賴及開發工具

uv run pytest --cov          # 測試
uv run ruff check .          # 程式碼檢查
uv run ruff format .         # 格式化
uv run mypy                  # 嚴格類型檢查
uv run python scripts/check_text.py
```

示範網站需要 Node 24 或以上版本：

```bash
./scripts/build_site.sh _site          # 建置至 _site
node --test "site/tests/*.test.mjs"    # JavaScript 及 Pyodide 測試
python -m http.server -d _site         # 開啟 http://localhost:8000
```

## 授權條款

[MIT](LICENSE) © 2021 jumincho
