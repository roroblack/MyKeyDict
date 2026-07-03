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
TODAY = datetime.date.today()
FM_RE = re.compile(r"^(---\s*\n)(.*?)(\n---\s*\n)(.*)$", re.DOTALL)


def load(path):
    raw = path.read_text(encoding="utf-8")
    m = FM_RE.match(raw)
    if not m:
        return None
    meta = yaml.safe_load(m.group(2)) or {}
    if "term" not in meta:
        return None
    return {"path": path, "meta": meta, "body": m.group(4), "raw": raw}


def due_in(meta):
    r = meta.get("review") or {}
    last = r.get("last")
    if not last:
        return -9999  # 미설정은 즉시 마감
    try:
        last_d = datetime.date.fromisoformat(str(last))
    except ValueError:
        return -9999
    return (last_d + datetime.timedelta(days=int(r.get("interval", 0))) - TODAY).days


def sm2(r, q):
    """SM-2. q: 0-5 회상 품질. r: 기존 review dict."""
    ease = float(r.get("ease", 2.5))
    reps = int(r.get("reps", 0))
    interval = int(r.get("interval", 0))
    if q < 3:
        reps = 0
        interval = 1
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
            "ease": round(ease, 2), "reps": reps}


def write_review(note, new_review):
    meta = note["meta"]
    meta["review"] = new_review
    fm = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False,
                        default_flow_style=False).strip()
    new = f"---\n{fm}\n---\n{note['body']}"
    note["path"].write_text(new, encoding="utf-8")


def collect():
    out = []
    for p in sorted(NOTES.rglob("*.md")):
        if p.name.startswith("_"):
            continue
        n = load(p)
        if n:
            out.append(n)
    return out


def main():
    args = set(sys.argv[1:])
    notes = collect()
    if not notes:
        sys.exit("노트 없음.")

    if "--all" in args:
        queue = notes
    else:
        queue = [n for n in notes if due_in(n["meta"]) <= 0]
    queue.sort(key=lambda n: due_in(n["meta"]))

    if not queue:
        print("오늘 복습할 키워드 없음. 모두 일정 내.")
        return

    print(f"복습 대기 {len(queue)}개\n" + "─" * 40)
    for n in queue:
        d = due_in(n["meta"])
        tag = "연체" if d < 0 else "오늘"
        print(f"  [{tag:>2}] {n['meta']['term']}"
              + (f"  ({-d}일 지남)" if d < 0 else ""))

    if "--list" in args:
        return

    print("\n회상 품질 0-5 입력 (q=종료)")
    print("  0 모름  3 어렵게 기억  4 기억  5 즉시\n" + "─" * 40)
    updated = []  # 실제로 기록한 노트(root 기준 상대경로) — 세션 끝에 한 번에 커밋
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
        new = sm2(n["meta"].get("review") or {}, int(ans))
        write_review(n, new)
        updated.append(n["path"].relative_to(ROOT))
        print(f"    다음 복습: {new['interval']}일 후 "
              f"({datetime.date.fromisoformat(new['last']) + datetime.timedelta(days=new['interval'])})  "
              f"ease {new['ease']}")

    print("─" * 40)
    if not updated:
        print("기록된 복습 없음.")
        return
    print(f"{len(updated)}개 복습 기록. build.py 재실행 권장.")
    # G1: 기록은 이미 끝났다. 커밋은 부수효과 — 실패해도 기록은 남는다(D-2).
    do_commit = "--no-commit" not in args
    from commit import commit
    if commit(updated, f"review: {len(updated)} cards", enabled=do_commit):
        print("  커밋됨.")


if __name__ == "__main__":
    main()
