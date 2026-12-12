<div align="center">

[English](README.md) | **한국어** | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-HK.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/art/banner-dark.svg">
  <img src="docs/art/banner-light.svg" width="100%" alt="두 달 동안의 회상률. 복습하지 않으면 약 20퍼센트까지 떨어집니다. 10분, 1일, 1주, 1개월 뒤에 복습하면 90퍼센트 위로 유지됩니다.">
</picture>

# Ebbinghaus Reviewer

**공부한 내용을 기록하고, 잊어버리기 직전에 복습합니다.**

터미널과 로컬 웹 앱에서 쓰는 간격 반복 도구입니다.<br>
복습 일정은 에빙하우스 사다리, FSRS-6, SM-2 중 하나로 정합니다.

[![CI](https://github.com/jumincho/ebbinghaus-reviewer/actions/workflows/ci.yml/badge.svg)](https://github.com/jumincho/ebbinghaus-reviewer/actions/workflows/ci.yml)
[![Python 3.11 to 3.15](https://img.shields.io/badge/python-3.11%20to%203.15-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![mypy strict](https://img.shields.io/badge/types-mypy%20strict-2A6DB2)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

### [데모 사이트에서 바로 써 보기](https://jumincho.github.io/ebbinghaus-reviewer/)

</div>

## 왜 만들었나요

헤르만 에빙하우스는 1885년에, 사람은 배운 내용의 대부분을 하루 안에 잊어버린다는 사실을 보였습니다.
알맞은 때에 복습할 때마다 그다음 망각이 느려진다는 것도 함께 보였습니다.
Ebbinghaus Reviewer는 이 원리를 습관으로 만들어 줍니다. 무언가를 공부했다면 바로 기록해 둡니다.
그러면 막 잊어버리려 할 때쯤 복습할 차례가 돌아옵니다. 얼마나 잘 기억했는지 평가하면
다음 복습까지의 간격이 늘어납니다. 모든 항목에는 심즈(The Sims)식 **플럼밥**이 붙어 있어
상태를 한눈에 보여 줍니다. 기억이 생생할 때는 초록, 복습할 때가 되면 노랑,
기억이 흐려지고 있으면 빨강입니다.

## 브라우저에서 써 보기

[데모 사이트](https://jumincho.github.io/ebbinghaus-reviewer/)는 설치가 필요 없고,
모든 데이터를 브라우저 안에만 보관합니다.

* **망각 곡선.** 두 달에 걸친 시간을 끌어 넘기며, 전략마다 복습했을 때와 하지 않았을 때의
  회상률을 비교해 볼 수 있습니다.
* **플레이그라운드.** 샘플 컬렉션을 복습하고 시간을 앞으로 건너뛰면서 플럼밥이 바뀌는 모습을
  볼 수 있습니다.
* **진짜 명령줄.** 실제 `ebbinghaus` 패키지가 [Pyodide](https://pyodide.org/) 위에서 페이지 안에
  실행됩니다. 대화형 복습도 그대로 쓸 수 있습니다.

<p align="center">
  <a href="https://jumincho.github.io/ebbinghaus-reviewer/#terminal">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/terminal-dark.png">
      <img src="docs/screenshots/terminal-light.png" width="88%" alt="데모 사이트의 터미널이 브라우저에서 ebbinghaus demo와 ebbinghaus due를 실행하는 모습">
    </picture>
  </a>
</p>

## 기능

* **항목마다 고르는 세 가지 스케줄러.** 고정된 *에빙하우스 사다리*(10분, 1일, 1주, 1개월 뒤에 복습하고
  그다음에는 숙달), Anki가 쓰는 최신 기억 모델로 참조 구현과 대조해 검증한 **FSRS-6**,
  그리고 고전적인 *SM-2* 중에서 고를 수 있습니다.
* **항목마다 플럼밥.** 기억이 생생할 때는 웃는 초록, 복습할 때가 되면 노랑, 회상 확률이 80% 아래로
  떨어지면 걱정하는 빨강입니다. 오늘 페이지와 `stats`에서는 컬렉션 전체의 플럼밥을 보여 줍니다.
* **터미널 우선.** `add`, `due`, 대화형 `review`, `agenda`, `stats`, `show`, `edit`, `restart` 등의
  명령을 쓸 수 있고, 결과는 Rich로 그린 읽기 쉬운 표로 보여 줍니다.
* **로컬 웹 앱.** 대시보드, 직접 떠올려 보기 전까지 메모를 가려 두는 복습 화면, 복습 기록과
  망각 곡선 차트가 있는 항목 페이지, 일정표를 제공합니다. JavaScript 없이도 동작하며
  다크 모드를 지원합니다.
* **데이터는 내 손에.** 데이터는 사용자 데이터 디렉터리에 있는 SQLite 파일 하나에 저장됩니다.
  버전이 지정된 JSON 내보내기를 제공하며, 가져오기는 항목을 하나라도 추가하기 전에 파일 전체를
  먼저 검사합니다.
* **오래 쓸 수 있는 설계.** 스케줄링 규칙은 순수 함수이며 속성 기반 테스트로 검증합니다.
  스키마는 버전별 마이그레이션으로 관리하고, 타입은 mypy strict 검사를 통과하며,
  CI는 Python 3.11부터 3.15까지 검사합니다.

## 설치

Python 3.11 이상이 필요합니다. [uv](https://docs.astral.sh/uv/)로 설치하려면 다음을 실행합니다.

```bash
uv tool install "ebbinghaus-reviewer[web] @ git+https://github.com/jumincho/ebbinghaus-reviewer"
```

pip로 설치할 수도 있습니다.

```bash
pip install "ebbinghaus-reviewer[web] @ git+https://github.com/jumincho/ebbinghaus-reviewer"
```

명령줄만 쓰려면 `[web]`을 빼면 됩니다.

## 빠른 시작

```bash
ebbinghaus demo      # 둘러볼 샘플 컬렉션 불러오기
ebbinghaus due       # 지금 무엇을 복습해야 할까?
ebbinghaus review    # 복습하기
ebbinghaus serve     # 웹 앱: http://127.0.0.1:8000
```

`demo` 명령은 `--force`를 붙이지 않으면 빈 컬렉션에서만 실행됩니다. 별도 파일에서 시험해 보려면
`--db demo.sqlite3`를 지정하면 됩니다.

## 명령줄

샘플 컬렉션에서 진행한 세션 예시입니다.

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

| 명령 | 설명 |
| --- | --- |
| `ebbinghaus add TITLE [-n NOTES] [-s SUBJECT] [--strategy ladder\|fsrs\|sm2] [--studied WHEN]` | 공부한 내용을 기록합니다. `--studied "2h ago"`처럼 지난 학습을 소급해 기록할 수 있습니다. |
| `ebbinghaus due [-s SUBJECT] [--limit N]` | 지금 복습할 항목을 기한이 가장 많이 지난 것부터 보여 줍니다. |
| `ebbinghaus review [ID] [-s SUBJECT] [--limit N]` | 복습할 항목을 하나씩 복습하고, 각 항목을 a, h, g, e 중 하나로 평가합니다. |
| `ebbinghaus grade ID {again,hard,good,easy}` | 대화형 프롬프트 없이 복습 결과를 기록합니다. |
| `ebbinghaus list [-s SUBJECT] [--active]` | 모든 항목과 각 항목의 일정을 보여 줍니다. |
| `ebbinghaus show ID` | 항목 하나를 전체 복습 기록과 함께 보여 줍니다. |
| `ebbinghaus agenda [--days N] [-s SUBJECT]` | 앞으로의 복습을 날짜별로 보여 줍니다. 기한이 지난 항목은 오늘 일정에 포함됩니다. |
| `ebbinghaus stats` | 전체 개수, 복습할 항목 수, 연속 복습 일수, 30일 회상률, 컬렉션 전체의 플럼밥을 보여 줍니다. |
| `ebbinghaus edit ID [--title TITLE] [-n NOTES] [-s SUBJECT \| --clear-subject]` | 항목의 텍스트를 바꿉니다. 일정은 그대로 유지됩니다. |
| `ebbinghaus restart ID [--strategy ladder\|fsrs\|sm2]` | 항목의 일정을 처음부터 다시 시작합니다. 원하면 전략도 바꿀 수 있습니다. |
| `ebbinghaus delete ID [-y]` | 항목과 그 기록을 삭제합니다. |
| `ebbinghaus export [-o FILE]`, `ebbinghaus import FILE` | 컬렉션을 JSON으로 백업하거나 복원합니다. |
| `ebbinghaus demo [--force]` | 샘플 컬렉션을 불러옵니다. `--force`를 붙이면 비어 있지 않은 컬렉션에도 추가합니다. |
| `ebbinghaus serve [--host HOST] [--port PORT]` | 웹 앱을 실행합니다. `web` extra가 필요합니다. |

모든 명령에는 `--help`가 있습니다. 컬렉션은 플랫폼별 사용자 데이터 디렉터리에 저장됩니다.
예를 들어 Linux에서는 `~/.local/share/ebbinghaus-reviewer/`입니다. 여러 컬렉션을 쓰려면
`--db` 옵션이나 `EBBINGHAUS_DB` 환경 변수로 다른 파일을 지정하면 됩니다. 다른 프로그램의
데이터베이스가 담긴 파일은 절대 수정하지 않고 거부합니다.

## 웹 앱

`ebbinghaus serve`는 같은 SQLite 파일을 사용하는 로컬 웹 앱을 실행합니다. 그래서 터미널에서
기록하고 브라우저에서 복습할 수 있습니다.

* **오늘**(*Today*): 컬렉션 전체의 플럼밥, 통계, 복습할 항목, 빠른 추가 폼을 보여 줍니다.
* **복습**(*Review*): 카드를 한 장씩 보여 주며, 메모는 펼치기 전까지 숨겨 둡니다.
* **항목**(*Items*)과 **항목 페이지**: 일정, 기록, 망각 곡선을 보여 주고 편집, 다시 시작, 삭제를 할 수 있습니다.
* **일정표**(*Agenda*): 앞으로 며칠 동안 날마다 복습할 항목을 보여 줍니다.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/today-dark.png">
    <img src="docs/screenshots/today-light.png" width="49%" alt="컬렉션 전체의 플럼밥, 통계, 복습할 항목이 표시된 오늘 페이지">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/review-dark.png">
    <img src="docs/screenshots/review-light.png" width="49%" alt="항목의 플럼밥과 네 가지 평가 버튼이 있는 복습 페이지">
  </picture>
</p>
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/item-dark.png">
    <img src="docs/screenshots/item-light.png" width="80%" alt="플럼밥, FSRS 기억 상태, 망각 곡선 차트가 표시된 항목 페이지">
  </picture>
</p>

이 앱은 자신의 컴퓨터에서 쓰도록 만들어졌습니다. `127.0.0.1`에서 수신 대기하고, 계정 기능이 없으며,
다른 웹사이트가 보내는 폼 제출은 거부합니다. 신뢰할 수 없는 네트워크에는 노출하지 마십시오.

## 스케줄링 방식

| | 에빙하우스 사다리(기본값) | FSRS-6 | SM-2 |
| --- | --- | --- | --- |
| **원리** | 10분, 1일, 1주, 1개월의 고정 간격 | 모델이 계산한 회상 확률이 90%로 떨어질 때 복습 | 용이도 계수만큼 간격을 늘림 |
| **다시**(*again*) | 첫 번째 칸으로 돌아감 | 안정도는 떨어지고 난이도는 오름 | 1일, 용이도 계수 유지 |
| **어려움**(*hard*) | 현재 칸을 반복 | 조금 늘어남 | 통과, 용이도 계수 0.14 감소 |
| **좋음**(*good*) | 한 칸 올라감 | 보통으로 늘어남 | 통과, 용이도 계수 유지 |
| **쉬움**(*easy*) | 두 칸 올라감 | 크게 늘어나고 난이도는 내려감 | 통과, 용이도 계수 0.10 증가 |
| **종료** | 1개월 칸을 지나면 숙달 | 없음 | 없음 |

FSRS 항목은 저마다 기억 모델을 가지고 있어서, 회상 확률 추정치가 FSRS의 거듭제곱 곡선을 따릅니다.
사다리와 SM-2 항목에는 복습 기한이 되는 순간 정확히 90%에 이르는 지수형 곡선을 적용합니다.
어느 쪽이든 추정치가 80% 아래로 떨어지면 플럼밥이 빨강으로 바뀝니다.
[`docs/algorithm.md`](docs/algorithm.md)에는 수식과 계산 예시, 참고 문헌이 있고,
[`docs/architecture.md`](docs/architecture.md)에서는 계층 구조, 데이터 모델, 데모 사이트, 테스트를 설명합니다.

## 프로젝트 구조

```text
ebbinghaus-reviewer/
├── src/ebbinghaus_reviewer/
│   ├── scheduling.py     # 평가와 사다리, FSRS, SM-2 스케줄러(순수 함수)
│   ├── fsrs.py           # FSRS-6 기억 모델
│   ├── retention.py      # 망각 곡선과 회상 확률 추정
│   ├── plumbob.py        # 심즈식 플럼밥(fresh, due, fading)
│   ├── sprites.py        # 픽셀 아트로 그린 플럼밥
│   ├── models.py         # Item, Review, Stats, AgendaDay와 항목 텍스트 규칙
│   ├── storage.py        # 스키마 마이그레이션을 지원하는 SQLite 저장소
│   ├── service.py        # Reviewer: CLI와 웹이 함께 쓰는 유스케이스
│   ├── transfer.py       # 버전이 지정된 JSON 내보내기와 가져오기
│   ├── presentation.py   # CLI와 웹이 함께 쓰는 표시 레이블
│   ├── cli/              # `ebbinghaus` 명령
│   └── web/              # FastAPI 앱, 템플릿, CSS, 폰트
├── site/                 # 데모 사이트: JavaScript 코어, 플레이그라운드, Pyodide 터미널
├── tests/                # pytest와 Hypothesis, 골든 케이스, 브라우저 테스트
├── scripts/              # 아트워크, 골든 케이스, 사이트 빌드, 스크린샷, 텍스트 검사
└── docs/                 # 알고리즘, 아키텍처, 아트워크, 스크린샷
```

## 개발

```bash
git clone https://github.com/jumincho/ebbinghaus-reviewer
cd ebbinghaus-reviewer
uv sync --extra web          # 패키지, web extra, 개발 도구 설치

uv run pytest --cov          # 테스트
uv run ruff check .          # 린트
uv run ruff format .         # 포맷
uv run mypy                  # 엄격한 타입 검사
uv run python scripts/check_text.py
```

데모 사이트에는 Node 24 이상이 필요합니다.

```bash
./scripts/build_site.sh _site          # _site에 빌드
node --test "site/tests/*.test.mjs"    # JavaScript와 Pyodide 테스트
python -m http.server -d _site         # http://localhost:8000 열기
```

## 라이선스

[MIT](LICENSE) © 2021 jumincho
