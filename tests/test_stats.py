"""stats.py 주간 롤업(G2, M2) 단위 검증.

group_by_week/render_rollup/write_rollups 를 합성 데이터로 검증한다.
plan_M2_20260810_1514.md §4-5 의 계약(파생 산출물·매번 덮어씀·복습 상태는 "오늘 기준")을 잠근다.
"""
import sys
import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import stats as S  # noqa: E402


def _note(term, year="2026", week="W22", tags=None, review=None, created="2026-05-27"):
    return {"term": term, "_year": year, "_week": week, "tags": tags or [],
            "created": created, "review": review or {}}


# ── group_by_week ────────────────────────────────────────────
def test_group_by_week_empty():
    assert S.group_by_week([]) == {}


def test_group_by_week_splits_by_year_week():
    notes = [_note("A", week="W22"), _note("B", week="W23"), _note("C", week="W22")]
    groups = S.group_by_week(notes)
    assert set(groups.keys()) == {("2026", "W22"), ("2026", "W23")}
    assert {n["term"] for n in groups[("2026", "W22")]} == {"A", "C"}
    assert len(groups[("2026", "W23")]) == 1


# ── render_rollup ────────────────────────────────────────────
def test_render_rollup_lists_terms_and_tags():
    notes = [_note("Attention", tags=["transformer", "nlp"])]
    out = S.render_rollup("2026", "W22", notes)
    assert "# 2026 W22 롤업" in out
    assert "이번 주 추가 (1개)" in out
    assert "[[Attention]] — transformer, nlp" in out


def test_render_rollup_missing_tags_shows_dash():
    notes = [_note("NoTags", tags=[])]
    out = S.render_rollup("2026", "W22", notes)
    assert "[[NoTags]] — -" in out


def test_render_rollup_empty_week_still_valid():
    out = S.render_rollup("2026", "W99", [])
    assert "이번 주 추가 (0개)" in out
    assert "연체 0" in out


def test_render_rollup_review_status_buckets(monkeypatch):
    monkeypatch.setattr(S, "TODAY", datetime.date(2026, 6, 1))
    notes = [
        _note("Overdue1", review={"last": "2026-05-01", "interval": 1}),   # 훨씬 지남
        _note("DueToday", review={"last": "2026-05-31", "interval": 1}),   # 오늘
        _note("Soon", review={"last": "2026-06-01", "interval": 2}),       # 2일 후(3일내)
        _note("Ok", review={"last": "2026-06-01", "interval": 30}),        # 여유
        _note("Unset", review={}),
    ]
    out = S.render_rollup("2026", "W22", notes)
    assert "연체 1: Overdue1" in out
    assert "오늘 1: DueToday" in out
    assert "3일내 1: Soon" in out
    assert "여유 1" in out
    assert "미설정 1: Unset" in out


# ── write_rollups: 항상 덮어씀 (idempotent-skip 아님) ──────────
def test_write_rollups_creates_index_at_correct_path(tmp_path):
    notes = [_note("A", year="2026", week="W22")]
    written = S.write_rollups(notes, tmp_path)
    assert written == [tmp_path / "2026" / "W22" / "_index.md"]
    assert written[0].exists()


def test_write_rollups_always_overwrites_not_idempotent_skip(tmp_path):
    """new.py/notegen.py 와 달리 _index.md 는 파생 산출물이라 재실행 시 항상 최신 내용으로 덮어써야 한다."""
    S.write_rollups([_note("A", year="2026", week="W22")], tmp_path)
    first = (tmp_path / "2026" / "W22" / "_index.md").read_text(encoding="utf-8")
    assert "[[A]]" in first
    assert "[[B]]" not in first

    S.write_rollups([_note("A", year="2026", week="W22"), _note("B", year="2026", week="W22")], tmp_path)
    second = (tmp_path / "2026" / "W22" / "_index.md").read_text(encoding="utf-8")
    assert "[[A]]" in second and "[[B]]" in second
    assert "이번 주 추가 (2개)" in second


def test_write_rollups_multiple_weeks_produce_separate_files(tmp_path):
    notes = [_note("A", week="W22"), _note("B", week="W23")]
    written = S.write_rollups(notes, tmp_path)
    assert len(written) == 2
    assert (tmp_path / "2026" / "W22" / "_index.md") in written
    assert (tmp_path / "2026" / "W23" / "_index.md") in written


# ── _index.md 는 iter_note_paths(=키워드 노트 취급)에서 제외돼야 함 ──
def test_generated_index_excluded_from_iter_note_paths(tmp_path):
    import vault as V
    S.write_rollups([_note("A", year="2026", week="W22")], tmp_path)
    # 진짜 키워드 노트 하나도 심어서 대조
    note_dir = tmp_path / "2026" / "W22"
    (note_dir / "a.md").write_text("---\nterm: A\n---\nbody", encoding="utf-8")
    found = list(V.iter_note_paths(tmp_path))
    names = [p.name for p in found]
    assert "_index.md" not in names
    assert "a.md" in names
