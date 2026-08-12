#!/usr/bin/env python3
"""
복습 큐 (SM-2 간격 반복)

오늘 복습할 키워드를 뽑고, 회상 품질(0-5)을 입력하면
SM-2 로 다음 복습일을 계산해 노트 frontmatter 에 다시 기록한다.

사용법:
    python scripts/review.py            # 오늘 마감 키워드 복습 세션
    python scripts/review.py --list     # 마감 목록만 출력 (기록 안 함)
    python scripts/review.py --all      # 마감 무시하고 전체 복습
    python scripts/review.py --no-commit  # 기록은 하되 자동 커밋 안 함

기본은 복습 기록 후 갱신된 노트를 한 번에 자동 커밋(G1, `review: N cards`).

**복습 히트맵/골칫거리 노트(build.py)를 위한 이력**: frontmatter의 `review.last`는 "가장 최근
복습일" 한 점만 남기고 그 전 기록은 덮어써 사라진다 — 진짜 히트맵(언제 얼마나 복습했는지 누적)을
그리려면 매 복습을 기록하는 로그가 따로 필요하다. `.review_log.jsonl`(append-only, 루트)에
`{date, term, path, quality}` 한 줄씩 남긴다 — 이 파일이 생기기 **이전** 복습 기록은 복원할 수
없다(A-4, 소급 적용 안 됨). `review.lapses`도 같은 이유로 새로 추가 — SM-2는 원래 실패(q<3)해도
ease를 안 건드리기 때문에(아래 sm2() 주석) "얼마나 자주 틀렸는지"를 알 방법이 없었다(Anki의
leech 카운터에 해당).
"""
import sys
import json
import datetime
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("PyYAML 필요: pip install pyyaml")

import vault as V

ROOT = Path(__file__).resolve().parent.parent
NOTES = ROOT / "notes"
REVIEW_LOG = ROOT / ".review_log.jsonl"
TODAY = datetime.date.today()


def load(path):
    raw = path.read_text(encoding="utf-8")
    split = V.split_frontmatter(raw)
    if split is None:
        return None
    fm_str, body = split
    meta = yaml.safe_load(fm_str) or {}
    if "term" not in meta:
        return None
    return {"path": path, "meta": meta, "body": body}


def due_in(meta):
    """V.days_until_review 를 감싼다: 미설정/무효 날짜는 -9999(즉시 마감)로 —
    review.py 는 정렬·마감 판정에 항상 정수가 필요해 None 을 그대로 쓸 수 없다."""
    d = V.days_until_review(meta.get("review"), today=TODAY)
    return -9999 if d is None else d


def sort_key(meta):
    """복습 큐 정렬 키: 마감일에 priority를 반영한다."""
    return due_in(meta) - meta.get("priority", 0)


def review_queue(notes, include_all=False):
    """오늘 마감 큐를 만들고 priority 반영 순서로 정렬한다."""
    queue = notes if include_all else [n for n in notes if due_in(n["meta"]) <= 0]
    return sorted(queue, key=lambda n: sort_key(n["meta"]))


def sm2(r, q):
    """SM-2. q: 0-5 회상 품질. r: 기존 review dict.

    q<3(실패) 분기는 reps/interval만 리셋하고 **ease는 원래부터 안 건드린다**(SM-2 원 알고리즘
    그대로) — 그래서 ease만 봐서는 "이 카드가 얼마나 자주 틀렸는지"를 알 수 없다. `lapses`는
    Anki의 leech 카운터에 해당하는 걸 별도로 센 것 — q<3일 때만 누적, 절대 리셋 안 됨(카드의
    평생 실패 횟수를 그대로 보존).
    """
    ease = float(r.get("ease", 2.5))
    reps = int(r.get("reps", 0))
    interval = int(r.get("interval", 0))
    lapses = int(r.get("lapses", 0))
    if q < 3:
        reps = 0
        interval = 1
        lapses += 1
    else:
        if reps == 0:
            interval = 1
        elif reps == 1:
            interval = 6
        else:
            interval = round(interval * ease)
        reps += 1
        ease = ease + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
        ease = max(1.3, ease)
    return {"last": TODAY.isoformat(), "interval": interval,
            "ease": round(ease, 2), "reps": reps, "lapses": lapses}


def append_log(entries, log_path=REVIEW_LOG):
    """복습 기록 한 세션분(entries: [{date,term,path,quality}, ...])을 append-only로 남긴다.

    노트 frontmatter의 review.last는 최신 한 점만 남기고 이전 기록을 덮어쓰므로, "언제 얼마나
    복습했는지" 히트맵(build.py)을 그리려면 이 로그가 유일한 소스다. 한 줄 = 복습 한 번(JSONL).
    """
    log_path = Path(log_path)
    with log_path.open("a", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")


def write_review(note, new_review):
    meta = note["meta"]
    meta["review"] = new_review
    fm = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False,
                        default_flow_style=False).strip()
    new = f"---\n{fm}\n---\n{note['body']}"
    note["path"].write_text(new, encoding="utf-8")


def collect():
    out = []
    for p in V.iter_note_paths(NOTES):
        n = load(p)
        if n:
            out.append(n)
    return out


def main():
    args = set(sys.argv[1:])
    notes = collect()
    if not notes:
        sys.exit("노트 없음.")

    queue = review_queue(notes, include_all="--all" in args)

    if not queue:
        print("오늘 복습할 키워드 없음. 모두 일정 내.")
        return

    print(f"복습 대기 {len(queue)}개\n" + "─" * 40)
    for n in queue:
        d = due_in(n["meta"])
        tag = "연체" if d < 0 else "오늘"
        print(f"  [{tag:>2}] {n['meta']['term']}"
              + (f"  ({-d}일 지남)" if d < 0 else "")
              + (f" · P{n['meta']['priority']}"
                 if n["meta"].get("priority", 0) > 0 else ""))

    if "--list" in args:
        return

    print("\n회상 품질 0-5 입력 (q=종료)")
    print("  0 모름  3 어렵게 기억  4 기억  5 즉시\n" + "─" * 40)
    updated = []  # 실제로 기록한 노트(root 기준 상대경로) — 세션 끝에 한 번에 커밋
    log_entries = []  # 이번 세션 복습 이력(.review_log.jsonl에 append) — 히트맵용
    for n in queue:
        term = n["meta"]["term"]
        quit_early = False
        while True:
            ans = input(f"  {term} → ").strip().lower()
            if ans in ("q", "quit"):
                print("세션 종료.")
                quit_early = True
                break
            if ans in list("012345"):
                break
            print("    0-5 또는 q")
        if quit_early:
            break
        quality = int(ans)
        new = sm2(n["meta"].get("review") or {}, quality)
        write_review(n, new)
        rel_path = n["path"].relative_to(ROOT)
        updated.append(rel_path)
        log_entries.append({"date": TODAY.isoformat(), "term": term,
                             "path": str(rel_path), "quality": quality})
        print(f"    다음 복습: {new['interval']}일 후 "
              f"({datetime.date.fromisoformat(new['last']) + datetime.timedelta(days=new['interval'])})  "
              f"ease {new['ease']}" + (f"  (lapses {new['lapses']})" if new["lapses"] else ""))

    if log_entries:
        append_log(log_entries)
        updated.append(REVIEW_LOG.relative_to(ROOT))

    print("─" * 40)
    if not updated:
        print("기록된 복습 없음.")
        return
    print(f"{len(log_entries)}개 복습 기록. build.py 재실행 권장.")
    # G1: 기록은 이미 끝났다. 커밋은 부수효과 — 실패해도 기록은 남는다(D-2).
    do_commit = "--no-commit" not in args
    from commit import commit
    if commit(updated, f"review: {len(log_entries)} cards", enabled=do_commit):
        print("  커밋됨.")


if __name__ == "__main__":
    main()
