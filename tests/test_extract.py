"""extract.py (DeonLv 추출 코어) 단위 검증 — plan_M-Import §9.1.

합성 픽스처(tests/fixtures/deonlv/)로 parse_post 및 헬퍼를 검증한다.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import extract as E  # noqa: E402

FIX = Path(__file__).resolve().parent / "fixtures" / "deonlv"


def _read(name):
    return (FIX / name).read_text(encoding="utf-8")


# ── should_skip ──────────────────────────────────────────────
def test_should_skip_variants():
    assert E.should_skip("index.html") is True
    assert E.should_skip(".blog/day0527_ml_intro_base64.html") is True
    assert E.should_skip("day0511_mysql_btree.old.html") is True
    assert E.should_skip(".blog/day0527_ml_intro.html") is False


def test_should_skip_editor_backup_files():
    """실제 DeonLv 저장소(IMP-005 검증)에서 발견된 에디터 자동 백업 파일 — 회귀(H-4).

    필터 안 하면 term이 원본과 같아 notegen dedupe가 걸러주긴 하지만, 파일명이
    'backup' < 'html'로 정렬돼 원본보다 먼저 처리되며 원본 대신 채택되는 역효과가 있었다.
    """
    assert E.should_skip(".blog/retro/retrospective_w4.backup_20260525_163146.html") is True
    assert E.should_skip(".blog/retro/retrospective_w4.backup_20260525_1818.html") is True
    assert E.should_skip(".blog/retro/retrospective_w4.html") is False


# ── topic_of ─────────────────────────────────────────────────
def test_topic_of():
    assert E.topic_of("day0527_ml_intro.html") == "ml"
    assert E.topic_of("day0511_mysql_btree.html") == "mysql"
    assert E.topic_of("day0516_0519_team_project.html") == "team"  # 남은 선두 숫자_ 제거
    assert E.topic_of("abstraction.html") == "abstraction"


# ── date_of ──────────────────────────────────────────────────
def test_date_of():
    assert E.date_of("day0527_ml_intro.html", 2026) == __import__("datetime").date(2026, 5, 27)
    assert E.date_of("abstraction.html") is None          # dayMMDD 없음
    assert E.date_of("day9999_x.html") is None            # 유효하지 않은 월/일


# ── parse_post: 풀 메타 ──────────────────────────────────────
def test_parse_post_full():
    d = E.parse_post(_read("day0527_ml_intro.html"), "day0527_ml_intro.html", year=2026)
    # og:title 우선
    assert d["term"] == "파이썬 머신러닝 분석: model.fit() 한 줄은 무엇을 정하는가"
    assert d["topic"] == "ml"
    assert d["created"] == "2026-05-27"
    assert d["origin"] == "day0527_ml_intro.html"
    # description 사용 + 200자 이하로 트림(마침표 경계)
    assert d["definition"].startswith("SK 네트웍스 AI Family 32기")
    assert len(d["definition"]) <= 200
    assert d["definition"].endswith(".")
    # h2 헤딩 수집 + 앵커 '#' 제거
    assert d["headings"][0] == "CH 01 fit(X, y)는 무엇을 정하나"


# ── parse_post: 메타 없음 → title/h1 폴백 ────────────────────
def test_parse_post_fallback_no_meta():
    d = E.parse_post(_read("day0511_mysql_btree_nometa.html"),
                     "day0511_mysql_btree_nometa.html", year=2026)
    assert d["term"] == "MySQL B-Tree 인덱스"          # title 폴백
    assert d["definition"] == "왜 B-Tree인가"           # 첫 h2 폴백
    assert d["topic"] == "mysql"
    assert d["created"] == "2026-05-11"


# ── parse_post: 엔티티 언이스케이프 ──────────────────────────
def test_entity_unescape_in_ogdesc():
    html = ('<html><head><meta property="og:description" content="A &amp; B &mdash; C">'
            '</head><body></body></html>')
    d = E.parse_post(html, "day0101_x.html")
    assert "&amp;" not in d["definition"]
    assert "A & B" in d["definition"]


# ── parse_post: 완전 빈 문서 → 크래시 없이 파일명 폴백 ───────
def test_empty_doc_falls_back_to_filename():
    d = E.parse_post("", "day0101_something.html", year=2026)
    assert d["term"] == "day0101_something"   # 파일명 stem
    assert d["definition"] == "(정의 없음)"
    assert d["topic"] == "something"


# ── parse_index / category_of / tags_for (IMP-002) ────────────
# index.html 은 <li class="retro|day|prac|misc"><span class="tag">라벨</span>
# <a href="파일.html">...</a></li> 구조 — 2026-07 GitHub raw index.html 실물로 확인(A-2).
# 픽스처(index.html)는 그 구조를 그대로 모사한 축소판(회고1·일자2·실습1·기타1).
def test_parse_index_maps_filename_to_category():
    idx = E.parse_index(_read("index.html"))
    assert idx == {
        "retrospective_w1w2.html": "회고",
        "day0511_mysql_btree.html": "일자",
        "day0527_ml_intro.html": "일자",
        "ml_practice01_subway.html": "실습",
        "abstraction.html": "기타",
    }


def test_category_of_known_and_unknown():
    idx = E.parse_index(_read("index.html"))
    assert E.category_of("day0527_ml_intro.html", idx) == "일자"
    # index.html에 없는 파일(예: _base64 변형, 신규 미등록 글) → None, 크래시 없음
    assert E.category_of("day9999_not_in_index.html", idx) is None


def test_tags_for_puts_category_first_then_topic():
    idx = E.parse_index(_read("index.html"))
    assert E.tags_for("day0527_ml_intro.html", idx) == ["일자", "ml"]
    assert E.tags_for("ml_practice01_subway.html", idx) == ["실습", "ml"]


def test_tags_for_falls_back_to_topic_only_when_uncategorized():
    idx = E.parse_index(_read("index.html"))
    assert E.tags_for("day9999_unlisted.html", idx) == ["unlisted"]


def test_parse_index_empty_doc_returns_empty_dict():
    assert E.parse_index("") == {}
