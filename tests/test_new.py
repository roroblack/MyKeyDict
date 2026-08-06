"""new.py (노트 생성 헬퍼) 단위 검증.

발견된 버그 2건에 대한 회귀 테스트(H-4):
1. term에 ": "(콜론+공백)이 있으면 f-string으로 조립한 frontmatter가 YAML mapping으로
   오인되어 build.py/review.py가 파싱 실패했다(예: DeonLv 글 제목
   "파이썬 머신러닝 분석: model.fit() 한 줄은 무엇을 정하는가"). yaml.safe_dump로 고침.
2. term이 특수문자뿐이면(예: "***") slug()가 빈 문자열을 반환해 파일명이 ".md"가 됐다.
"""
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import new as N  # noqa: E402

FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)


def _parse(content):
    m = FM_RE.match(content)
    assert m, "frontmatter 구분자(---)를 못 찾음"
    meta = yaml.safe_load(m.group(1))
    return meta, m.group(2)


# ── slug ─────────────────────────────────────────────────────
def test_slug_basic():
    assert N.slug("Gradient Descent") == "gradient-descent"


def test_slug_all_special_chars_falls_back():
    """전부 특수문자뿐인 term은 빈 파일명 대신 'untitled'로 폴백한다."""
    assert N.slug("***") == "untitled"
    assert N.slug("   ") == "untitled"


def test_slug_korean_preserved():
    assert N.slug("어텐션") == "어텐션"


# ── build_content: YAML 안전성 (회귀) ───────────────────────────
def test_term_with_colon_survives_yaml_roundtrip():
    """term에 ': '가 있어도 안전하게 quote되어 다시 파싱 가능해야 한다."""
    term = "파이썬 머신러닝 분석: model.fit() 한 줄은 무엇을 정하는가"
    content = N.build_content(term, ["ml"], [])
    meta, _ = _parse(content)
    assert meta["term"] == term
    assert meta["tags"] == ["ml"]


def test_term_with_yaml_special_chars_roundtrip():
    """콜론뿐 아니라 대괄호·중괄호 등 YAML flow 특수문자도 안전해야 한다."""
    for term in ["key: value", "[bracketed]", "{braced}", "a, b", "trailing:", "#comment"]:
        content = N.build_content(term, [], [])
        meta, _ = _parse(content)
        assert meta["term"] == term


def test_build_content_tags_links_roundtrip():
    content = N.build_content("Term", ["a", "b"], ["X", "Y"])
    meta, body = _parse(content)
    assert meta["tags"] == ["a", "b"]
    assert meta["links"] == ["X", "Y"]
    assert meta["review"] == {"last": N.TODAY.isoformat(), "interval": 1,
                               "ease": 2.5, "reps": 0}
    assert "## 정의" in body


# ── end-to-end: 실제 파일 생성 후 build.py가 파싱 가능한지 (H-1) ──
def test_generated_note_is_parseable_by_build(tmp_path, monkeypatch):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import build as B  # noqa: E402

    # parse_note()가 내부적으로 path.relative_to(ROOT/NOTES)를 쓰므로
    # 실제 프로젝트 경로가 아닌 tmp_path를 기준으로 삼도록 임시 전환한다.
    monkeypatch.setattr(B, "ROOT", tmp_path)
    monkeypatch.setattr(B, "NOTES", tmp_path / "notes")

    term = "분석: model.fit() 한 줄"
    content = N.build_content(term, ["ml"], [])
    note_dir = tmp_path / "notes" / "2026" / "W99"
    note_dir.mkdir(parents=True)
    note_path = note_dir / "term.md"
    note_path.write_text(content, encoding="utf-8")

    parsed = B.parse_note(note_path)
    assert parsed is not None, "build.py가 콜론 포함 term을 파싱하지 못함(회귀)"
    assert parsed["term"] == term
