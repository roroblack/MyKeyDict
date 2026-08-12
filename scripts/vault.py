#!/usr/bin/env python3
"""
공용 vault 파싱 헬퍼.

build.py / review.py / stats.py 세 스크립트가 frontmatter 정규식·term 검증·
`_`파일 skip 규칙·복습 마감일 계산을 각자 거의 동일하게 중복 구현하고 있었다
(예: 마감일 계산이 days_until_review/due_in/due_days 세 벌 — 규칙이 바뀌면
한 곳만 고치고 나머지 둘이 조용히 어긋날 위험). 이 모듈로 모은다(불변식 I-1/I-2).

이 모듈은 노트를 **읽기만** 한다. 쓰기(review.py의 frontmatter 재기록)는 각
호출부가 직접 한다 — 쓰기 포맷(들여쓰기·키 순서)까지 여기서 강제하면 결합이
너무 세진다.
"""
import re
import sys
import datetime
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("PyYAML 필요: pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
NOTES = ROOT / "notes"

# frontmatter 구분자(---) 사이의 YAML 문자열과 본문을 나눈다.
FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)
# 본문 [[위키링크]] (표시 텍스트 `[[Term|표시]]` 형태도 인식, 표시 텍스트는 버림).
WIKILINK_RE = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]+)?\]\]")
# 노트 본문에서 비교에 사용할 정의 섹션.
DEFINITION_RE = re.compile(r"## 정의\s*\n(.*?)(?:\n##|\Z)", re.DOTALL)

_SLUG_STRIP_RE = re.compile(r"[^\w\s-]")
_SLUG_WS_RE = re.compile(r"[\s_]+")


def slug(term):
    """term -> 노트 파일명 slug.

    `new.py`(수동 생성)와 M-Import 노트 생성기(IMP-003)가 반드시 같은 규칙을 써야
    idempotent 판단("같은 term → 같은 파일 경로")이 성립한다 — 두 곳에 따로 두면
    같은 term이 서로 다른 파일명으로 갈라져 노트가 중복 생성될 수 있다.
    """
    s = _SLUG_STRIP_RE.sub("", term.lower())
    s = _SLUG_WS_RE.sub("-", s).strip("-")
    # 전부 특수문자뿐인 term(예: "***")이면 빈 문자열이 나온다 — 빈 파일명 방지.
    return s or "untitled"


def week_path(date, notes_dir=NOTES):
    """date 의 ISO 연/주차 폴더(notes_dir/YYYY/Wnn) Path. 폴더는 만들지 않는다(호출부 책임)."""
    y, w, _ = date.isocalendar()
    return Path(notes_dir) / str(y) / f"W{w:02d}"


def iter_note_paths(notes_dir=NOTES):
    """notes_dir 아래 `_`로 시작하는 파일·폴더가 경로 어디에도 없는 *.md 를 경로순으로 순회한다.

    `_`로 시작하는 파일(파생 산출물 `_index.md`)이나 **폴더**(G5 스테이징 `notes/_inbox/`)는
    키워드 노트가 아니므로 제외한다 — build/review/stats 공통 규칙(I-1).

    처음엔 `p.name.startswith("_")`만 봐서(파일명만) `_inbox/*.md`가 안 걸러지는 실버그가 있었다
    — 파일명 자체는 `_`로 안 시작하니까(예: `_inbox/my-note.md`) 통과해버렸다. 실 vault로 M-Harvest
    첫 실행에서 그래프 노드가 73→100으로 튀는 걸 보고 발견(2026-08-11, H-1이 실제로 잡아낸 사례).
    """
    notes_dir = Path(notes_dir)
    for p in sorted(notes_dir.rglob("*.md")):
        rel_parts = p.relative_to(notes_dir).parts
        if any(part.startswith("_") for part in rel_parts):
            continue
        yield p


def split_frontmatter(raw):
    """raw 텍스트를 (frontmatter_yaml_str, body_str) 로 나눈다.

    `---` 구분자를 못 찾으면 None. yaml.safe_load 는 호출부가 한다(에러 메시지를
    "frontmatter 없음"과 "term 없음"으로 다르게 내는 스크립트가 있어 term 검증까지
    여기서 강제하지 않는다).
    """
    m = FM_RE.match(raw)
    if not m:
        return None
    return m.group(1), m.group(2)


def extract_definition(body):
    """본문에서 ``## 정의`` 섹션 본문을 추출한다.

    형식이 다른 손글씨 노트도 안전하게 건너뛸 수 있도록 없으면 빈 문자열을
    반환한다. 임베딩 비교가 필요한 harvest/relink 공통 규칙이다.
    """
    m = DEFINITION_RE.search(body)
    return m.group(1).strip() if m else ""


def days_until_review(review, today=None):
    """review dict({last, interval, ...}) -> 오늘 기준 남은 일수.

    `last` 가 없거나 날짜 형식이 아니면 None(호출부가 "미설정"으로 처리).
    `today` 를 안 주면 호출 시점의 오늘 날짜를 쓴다 — 한 프로세스 실행 동안
    일관된 값이 필요하면 호출부가 자신의 TODAY 상수를 넘긴다.
    """
    r = review or {}
    last = r.get("last")
    if not last:
        return None
    try:
        last_d = datetime.date.fromisoformat(str(last))
    except ValueError:
        return None
    today = today or datetime.date.today()
    return (last_d + datetime.timedelta(days=int(r.get("interval", 0))) - today).days
