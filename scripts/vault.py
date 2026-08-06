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


def iter_note_paths(notes_dir=NOTES):
    """notes_dir 아래 `_`로 시작하지 않는 *.md 를 경로순으로 순회한다.

    `_`로 시작하는 파일(예: 파생 산출물 `_index.md`, G5 스테이징 `_inbox/`)은
    키워드 노트가 아니므로 제외한다 — build/review/stats 공통 규칙(I-1).
    """
    for p in sorted(Path(notes_dir).rglob("*.md")):
        if not p.name.startswith("_"):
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
