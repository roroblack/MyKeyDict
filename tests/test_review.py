"""review.py 단위 검증 — 복습 큐와 lapses/append_log 동작을 다룬다.

review.py 자체는 오랫동안 테스트 없이 운영돼왔다(입력이 stdin 대화형이라 main() 전체는 여기서
다루지 않는다) — 이번에 건드린 두 조각(sm2()의 lapses 계산, append_log()의 파일 I/O)만 신규로
잠근다.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import review as R  # noqa: E402


# ── sm2(): lapses(leech 카운터) ──────────────────────────────
def test_sm2_lapses_increments_on_fail():
    r = {"ease": 2.5, "reps": 2, "interval": 6, "lapses": 0}
    new = R.sm2(r, 2)  # q<3 = 실패
    assert new["lapses"] == 1
    assert new["reps"] == 0 and new["interval"] == 1  # 기존 동작(리셋) 그대로


def test_sm2_lapses_untouched_on_success():
    r = {"ease": 2.5, "reps": 2, "interval": 6, "lapses": 3}
    new = R.sm2(r, 5)  # q>=3 = 성공
    assert new["lapses"] == 3  # 성공은 lapses를 안 건드림(리셋도 감소도 안 함)


def test_sm2_lapses_defaults_to_zero_for_notes_without_the_field():
    r = {"ease": 2.5, "reps": 1, "interval": 1}  # 옛 노트 — lapses 필드 자체가 없음
    new = R.sm2(r, 4)
    assert new["lapses"] == 0


def test_sm2_lapses_accumulates_across_repeated_failures():
    r = {}
    for _ in range(3):
        r = R.sm2(r, 1)  # 계속 실패
    assert r["lapses"] == 3


def test_sm2_ease_untouched_by_failure():
    """SM-2 원 알고리즘: q<3이면 ease는 안 바뀐다 — lapses를 새로 추가하면서 건드리지 않았는지 회귀 잠금."""
    r = {"ease": 2.7, "reps": 3, "interval": 10, "lapses": 0}
    new = R.sm2(r, 1)
    assert new["ease"] == 2.7


# ── review_queue(): priority 가중 정렬 ────────────────────────
def test_review_queue_defaults_priority_to_zero():
    notes = [{"meta": {"review": {"last": "2026-08-12", "interval": 0}, "term": "old"}},
             {"meta": {"review": {"last": "2026-08-10", "interval": 0}, "term": "new"}}]
    assert [n["meta"]["term"] for n in R.review_queue(notes)] == ["new", "old"]


def test_review_queue_puts_higher_priority_first():
    notes = [{"meta": {"review": {"last": "2026-08-10", "interval": 0},
                         "term": "less-late", "priority": 3}},
             {"meta": {"review": {"last": "2026-08-08", "interval": 0},
                         "term": "more-late", "priority": 0}}]
    assert [n["meta"]["term"] for n in R.review_queue(notes)] == ["less-late", "more-late"]


def test_review_queue_priority_does_not_include_undue_notes():
    notes = [{"meta": {"review": {"last": "2026-08-11", "interval": 0},
                         "term": "due", "priority": 0}},
             {"meta": {"review": {"last": "2026-08-12", "interval": 30},
                         "term": "not-due", "priority": 100}}]
    assert [n["meta"]["term"] for n in R.review_queue(notes)] == ["due"]


# ── append_log(): 복습 히트맵용 append-only 이력 ────────────────
def test_append_log_writes_one_jsonl_line_per_entry(tmp_path):
    log = tmp_path / ".review_log.jsonl"
    R.append_log([{"date": "2026-08-11", "term": "a", "path": "notes/a.md", "quality": 5},
                   {"date": "2026-08-11", "term": "b", "path": "notes/b.md", "quality": 2}], log)
    lines = log.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0])["term"] == "a"
    assert json.loads(lines[1])["quality"] == 2


def test_append_log_appends_without_overwriting_existing_entries(tmp_path):
    log = tmp_path / ".review_log.jsonl"
    R.append_log([{"date": "2026-08-10", "term": "old", "path": "x", "quality": 4}], log)
    R.append_log([{"date": "2026-08-11", "term": "new", "path": "y", "quality": 3}], log)
    lines = log.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert json.loads(lines[0])["term"] == "old"
    assert json.loads(lines[1])["term"] == "new"


def test_append_log_handles_korean_without_escaping(tmp_path):
    log = tmp_path / ".review_log.jsonl"
    R.append_log([{"date": "2026-08-11", "term": "결정 트리", "path": "x", "quality": 5}], log)
    assert "결정 트리" in log.read_text(encoding="utf-8")  # ensure_ascii=False 확인(가독성)
