"""vault.py (공용 파싱 헬퍼) 단위 검증.

build.py/review.py/stats.py 세 곳에 흩어져 있던 frontmatter 정규식·`_`파일 skip
규칙·복습 마감일 계산(days_until_review/due_in/due_days 세 벌)을 이 모듈로 모았다.
한 곳만 고치고 나머지 스크립트가 조용히 어긋나는 걸 막기 위한 회귀 테스트(H-4).
"""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import vault as V  # noqa: E402


# ── iter_note_paths ─────────────────────────────────────────────
def test_iter_note_paths_skips_underscore_files(tmp_path):
    (tmp_path / "2026").mkdir()
    (tmp_path / "2026" / "W01").mkdir()
    a = tmp_path / "2026" / "W01" / "attention.md"
    b = tmp_path / "2026" / "W01" / "_index.md"
    a.write_text("x", encoding="utf-8")
    b.write_text("x", encoding="utf-8")
    found = list(V.iter_note_paths(tmp_path))
    assert a in found
    assert b not in found


def test_iter_note_paths_sorted(tmp_path):
    for name in ("zeta", "alpha", "mid"):
        (tmp_path / f"{name}.md").write_text("x", encoding="utf-8")
    found = [p.stem for p in V.iter_note_paths(tmp_path)]
    assert found == sorted(found)


# ── split_frontmatter ────────────────────────────────────────────
def test_split_frontmatter_ok():
    raw = "---\nterm: X\n---\nbody text\n"
    split = V.split_frontmatter(raw)
    assert split is not None
    fm, body = split
    assert "term: X" in fm
    assert body.strip() == "body text"


def test_split_frontmatter_missing_delimiters_returns_none():
    assert V.split_frontmatter("no frontmatter here") is None
    assert V.split_frontmatter("") is None


# ── days_until_review ─────────────────────────────────────────────
def test_days_until_review_unset_is_none():
    assert V.days_until_review({}) is None
    assert V.days_until_review(None) is None


def test_days_until_review_invalid_date_is_none():
    assert V.days_until_review({"last": "not-a-date", "interval": 1}) is None


def test_days_until_review_computes_relative_to_today():
    today = datetime.date(2026, 8, 6)
    # last + interval == today  -> 0일 남음
    r = {"last": "2026-08-01", "interval": 5}
    assert V.days_until_review(r, today=today) == 0
    # 연체(마감 지남) -> 음수
    overdue = {"last": "2026-07-01", "interval": 1}
    assert V.days_until_review(overdue, today=today) < 0
    # 아직 여유 -> 양수
    soon = {"last": "2026-08-05", "interval": 10}
    assert V.days_until_review(soon, today=today) == 9


# ── WIKILINK_RE ─────────────────────────────────────────────────
def test_wikilink_re_plain_and_aliased():
    text = "[[Transformer]] 와 [[Softmax|소프트맥스]] 를 참고."
    assert V.WIKILINK_RE.findall(text) == ["Transformer", "Softmax"]


# ── slug (new.py 와 IMP-003 임포터가 공유 — 회귀) ─────────────────
def test_slug_basic_and_korean():
    assert V.slug("Gradient Descent") == "gradient-descent"
    assert V.slug("어텐션") == "어텐션"


def test_slug_all_special_chars_falls_back_to_untitled():
    assert V.slug("***") == "untitled"


# ── week_path ─────────────────────────────────────────────────
def test_week_path_iso_week_folder(tmp_path):
    # 2026-05-27 은 ISO 기준 2026년 22주차
    d = datetime.date(2026, 5, 27)
    assert V.week_path(d, tmp_path) == tmp_path / "2026" / "W22"
