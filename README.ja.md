<div align="center">

[English](README.md) | [한국어](README.ko.md) | **日本語** | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-HK.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/art/banner-dark.svg">
  <img src="docs/art/banner-light.svg" width="100%" alt="2 か月間の想起率の推移。復習しないと約 20% まで下がります。10 分後、1 日後、1 週間後、1 か月後に復習すると 90% 以上を保ちます。">
</picture>

# Ebbinghaus Reviewer

**学んだことを記録して、忘れる直前に復習しましょう。**

ターミナルとローカル Web アプリで使える間隔反復ツールです。<br>
スケジュールは Ebbinghaus ラダー、FSRS-6、SM-2 のいずれかで決まります。

[![CI](https://github.com/jumincho/ebbinghaus-reviewer/actions/workflows/ci.yml/badge.svg)](https://github.com/jumincho/ebbinghaus-reviewer/actions/workflows/ci.yml)
[![Python 3.11 to 3.15](https://img.shields.io/badge/python-3.11%20to%203.15-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![mypy strict](https://img.shields.io/badge/types-mypy%20strict-2A6DB2)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

### [ライブデモを試す](https://jumincho.github.io/ebbinghaus-reviewer/)

</div>

## なぜ使うのか

Hermann Ebbinghaus は 1885 年に、学んだことの大半は 1 日以内に忘れてしまうこと、そして適切なタイミングで復習するたびに次に忘れるまでの時間が長くなることを示しました。Ebbinghaus Reviewer は、これを習慣にするためのツールです。何かを学んだら、すぐに記録しましょう。ちょうど忘れかけた頃に、その内容が復習として戻ってきます。どれだけ覚えていたかを評価すると、次の間隔が広がります。すべての項目には Sims 風の**プラムボブ**が付いていて、状態がひと目でわかります。記憶が新しいうちは緑、復習期限が来ると黄色、記憶が薄れてくると赤になります。

## ブラウザーで試す

[デモサイト](https://jumincho.github.io/ebbinghaus-reviewer/) はインストール不要で、データはすべてブラウザー内に保存されます。

* **忘却曲線。** 2 か月分をドラッグしながら、復習した場合としなかった場合の想起率を戦略ごとに比べられます。
* **プレイグラウンド。** サンプルコレクションを復習し、時間を先に進めて、プラムボブがどう変わるかを確かめられます。
* **本物のコマンドライン。** 実際の `ebbinghaus` パッケージが [Pyodide](https://pyodide.org/) を使ってページ内で動きます。対話式の復習も使えます。

<p align="center">
  <a href="https://jumincho.github.io/ebbinghaus-reviewer/#terminal">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/terminal-dark.png">
      <img src="docs/screenshots/terminal-light.png" width="88%" alt="デモサイトのターミナルで ebbinghaus demo と ebbinghaus due をブラウザー上で実行している様子">
    </picture>
  </a>
</p>

## 機能

* **3 種類のスケジューラーを項目ごとに選べます。** 固定の *Ebbinghaus ラダー*（10 分、1 日、1 週間、1 か月の順に進み、その後は習得済み）、Anki が採用している最新の記憶モデルで、リファレンス実装と照合済みの **FSRS-6**、そして従来の *SM-2* です。
* **すべての項目にプラムボブ。** 記憶が新しいうちは笑顔の緑、期限が来ると黄色、想起率が 80% を下回ると心配顔の赤になります。今日ページと `stats` では、コレクション全体のプラムボブを表示します。
* **ターミナルファースト。** `add`、`due`、対話式の `review`、`agenda`、`stats`、`show`、`edit`、`restart` などのコマンドがあり、結果は Rich による読みやすい表で表示されます。
* **ローカル Web アプリ。** ダッシュボード、思い出そうとするまでメモを隠しておく復習画面、履歴と忘却曲線のグラフを表示する項目ページ、そして予定表を備えています。JavaScript なしでも動作し、ダークモードにも対応しています。
* **データは手元に。** データはすべて、ユーザーデータディレクトリにある 1 つの SQLite ファイルに保存されます。バージョン付きの JSON エクスポートと、項目を追加する前にファイル全体をチェックするインポートも備えています。
* **長く使える設計。** スケジューリングのルールは純粋関数で、プロパティベーステストで検証されています。スキーマのマイグレーションはバージョン管理され、型は mypy の strict モードをパスし、CI は Python 3.11 から 3.15 をカバーしています。

## インストール

Python 3.11 以降が必要です。[uv](https://docs.astral.sh/uv/) を使う場合：

```bash
uv tool install "ebbinghaus-reviewer[web] @ git+https://github.com/jumincho/ebbinghaus-reviewer"
```

pip を使う場合：

```bash
pip install "ebbinghaus-reviewer[web] @ git+https://github.com/jumincho/ebbinghaus-reviewer"
```

コマンドラインだけを使う場合は、`[web]` を省いてください。

## クイックスタート

```bash
ebbinghaus demo      # お試し用のサンプルコレクションを読み込む
ebbinghaus due       # 今、何を復習すべき？
ebbinghaus review    # 復習する
ebbinghaus serve     # http://127.0.0.1:8000 で Web アプリを開く
```

`demo` は、`--force` を付けない限り空のコレクションでのみ実行できます。別のファイルで試すには `--db demo.sqlite3` を指定してください。

## コマンドライン

サンプルコレクションでのセッション例：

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

| コマンド | 説明 |
| --- | --- |
| `ebbinghaus add TITLE [-n NOTES] [-s SUBJECT] [--strategy ladder\|fsrs\|sm2] [--studied WHEN]` | 学んだ内容を記録します。`--studied "2h ago"` で過去の学習をさかのぼって記録できます。 |
| `ebbinghaus due [-s SUBJECT] [--limit N]` | 期限が来ている項目を、期限を大きく過ぎたものから順に一覧表示します。 |
| `ebbinghaus review [ID] [-s SUBJECT] [--limit N]` | 期限が来た項目を 1 つずつ復習し、それぞれを a、h、g、e のいずれかで評価します。 |
| `ebbinghaus grade ID {again,hard,good,easy}` | 対話式のプロンプトを使わずに復習結果を記録します。 |
| `ebbinghaus list [-s SUBJECT] [--active]` | すべての項目とそのスケジュールを表示します。 |
| `ebbinghaus show ID` | 1 つの項目を、すべての復習履歴とともに表示します。 |
| `ebbinghaus agenda [--days N] [-s SUBJECT]` | 今後の復習予定を日ごとに表示します。期限を過ぎた項目は今日の分に含めます。 |
| `ebbinghaus stats` | 合計数、期限が来た項目数、連続復習日数、30 日間の想起率、コレクション全体のプラムボブを表示します。 |
| `ebbinghaus edit ID [--title TITLE] [-n NOTES] [-s SUBJECT \| --clear-subject]` | 項目のテキストを変更します。スケジュールはそのまま保持されます。 |
| `ebbinghaus restart ID [--strategy ladder\|fsrs\|sm2]` | 項目のスケジュールを最初からやり直します。別の戦略に切り替えることもできます。 |
| `ebbinghaus delete ID [-y]` | 項目とその履歴を削除します。 |
| `ebbinghaus export [-o FILE]`, `ebbinghaus import FILE` | コレクションを JSON でバックアップまたは復元します。 |
| `ebbinghaus demo [--force]` | サンプルコレクションを読み込みます。`--force` を付けると、空でないコレクションにも追加します。 |
| `ebbinghaus serve [--host HOST] [--port PORT]` | Web アプリを起動します（`web` extra が必要です）。 |

すべてのコマンドで `--help` を使えます。コレクションは、プラットフォームごとのユーザーデータディレクトリに保存されます。たとえば Linux では `~/.local/share/ebbinghaus-reviewer/` です。複数のコレクションを使い分けるには、`--db` または環境変数 `EBBINGHAUS_DB` で別のファイルを指定してください。ほかのプログラムのデータベースが入ったファイルは、変更せずに拒否します。

## Web アプリ

`ebbinghaus serve` は、同じ SQLite ファイルを使うローカル Web アプリを起動します。そのため、ターミナルで記録してブラウザーで復習するといった使い方ができます。

* **今日**（*Today*）：コレクション全体のプラムボブ、統計、期限が来た項目、クイック追加フォーム。
* **復習**（*Review*）：カードを 1 枚ずつ表示します。メモは開くまで隠れています。
* **項目一覧**（*Items*）と**項目ページ**：スケジュール、履歴、忘却曲線、編集、やり直し、削除。
* **予定表**（*Agenda*）：この先の数日間に、日ごとに何が予定されているか。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/today-dark.png">
    <img src="docs/screenshots/today-light.png" width="49%" alt="コレクション全体のプラムボブ、統計、復習期限が来た項目を表示した今日ページ">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/review-dark.png">
    <img src="docs/screenshots/review-light.png" width="49%" alt="項目のプラムボブと 4 つの評価ボタンを備えた復習ページ">
  </picture>
</p>
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/item-dark.png">
    <img src="docs/screenshots/item-light.png" width="80%" alt="プラムボブ、FSRS の記憶状態、忘却曲線のグラフを表示した項目ページ">
  </picture>
</p>

このアプリは自分のマシンで使うためのものです。`127.0.0.1` で待ち受け、アカウント機能はなく、ほかの Web サイトから送信されたフォームは拒否します。信頼できないネットワークには公開しないでください。

## スケジューリングの仕組み

| | Ebbinghaus ラダー（デフォルト） | FSRS-6 | SM-2 |
| --- | --- | --- | --- |
| **考え方** | 10 分、1 日、1 週間、1 か月の固定間隔 | モデル上の想起率が 90% まで下がったら復習 | 容易度係数（ease factor）に応じて間隔を伸ばす |
| **again**（もう一度） | 最初の段に戻る | 安定性が下がり、難易度が上がる | 1 日、容易度係数は維持 |
| **hard**（難しい） | 現在の段を繰り返す | 安定性が少し伸びる | 合格扱い、容易度係数を 0.14 下げる |
| **good**（正解） | 1 段上がる | 安定性が通常どおり伸びる | 合格扱い、容易度係数は維持 |
| **easy**（簡単） | 2 段上がる | 安定性が大きく伸び、難易度が下がる | 合格扱い、容易度係数を 0.10 上げる |
| **終わり** | 1 か月の段を終えると習得済み | なし | なし |

FSRS の項目はそれぞれ独自の記憶モデルを持つので、想起率の推定値は FSRS のべき乗則の曲線に従います。ラダーと SM-2 の項目では、期限ちょうどに 90% に達する指数関数的な曲線を使います。どちらの場合も、推定値が 80% を下回るとプラムボブは赤になります。[`docs/algorithm.md`](docs/algorithm.md) には数式、計算例、参考文献があります。[`docs/architecture.md`](docs/architecture.md) では、レイヤー構成、データモデル、デモサイト、テストを説明しています。

## プロジェクト構成

```text
ebbinghaus-reviewer/
├── src/ebbinghaus_reviewer/
│   ├── scheduling.py     # 評価と、ラダー、FSRS、SM-2 の各スケジューラー（純粋関数）
│   ├── fsrs.py           # FSRS-6 の記憶モデル
│   ├── retention.py      # 忘却曲線と想起率の推定
│   ├── plumbob.py        # Sims 風のプラムボブ（fresh、due、fading）
│   ├── sprites.py        # ピクセルアートで描いたプラムボブ
│   ├── models.py         # Item、Review、Stats、AgendaDay と項目テキストのルール
│   ├── storage.py        # スキーママイグレーション付きの SQLite リポジトリ
│   ├── service.py        # Reviewer：CLI と Web で共有するユースケース
│   ├── transfer.py       # バージョン付きの JSON エクスポートとインポート
│   ├── presentation.py   # CLI と Web で共有する表示ラベル
│   ├── cli/              # `ebbinghaus` コマンド
│   └── web/              # FastAPI アプリ、テンプレート、CSS、フォント
├── site/                 # デモサイト：JavaScript のコア、プレイグラウンド、Pyodide ターミナル
├── tests/                # pytest と Hypothesis、ゴールデンケース、ブラウザーテスト
├── scripts/              # アートワーク、ゴールデンケース、サイトのビルド、スクリーンショット、テキストチェック
└── docs/                 # アルゴリズム、アーキテクチャ、アートワーク、スクリーンショット
```

## 開発

```bash
git clone https://github.com/jumincho/ebbinghaus-reviewer
cd ebbinghaus-reviewer
uv sync --extra web          # パッケージ、web extra、開発ツール

uv run pytest --cov          # テスト
uv run ruff check .          # リント
uv run ruff format .         # フォーマット
uv run mypy                  # 厳格な型チェック
uv run python scripts/check_text.py
```

デモサイトには Node 24 以降が必要です：

```bash
./scripts/build_site.sh _site          # _site にビルド
node --test "site/tests/*.test.mjs"    # JavaScript と Pyodide のテスト
python -m http.server -d _site         # http://localhost:8000 を開く
```

## ライセンス

[MIT](LICENSE) © 2021 jumincho
