#!/usr/bin/env python3
"""
주/월/연 단위 집계와 복습 상태 요약.
"월단위 보관, 연단위 관리"를 자동 집계 뷰로 제공한다.

사용법:
    python scripts/stats.py            # 전체 요약
    python scripts/stats.py --year 2026
"""
import re
import sys
import datetime
from collections import Counter, defaultdict
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("PyYAML 필요: pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
NOTES = ROOT / "notes"
TODAY = datetime.date.today()
FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def load_all():
    out = []
    for p in sorted(NOTES.rglob("*.md")):
        if p.name.startswith("_"):
            continue
        m = FM_RE.match(p.read_text(encoding="utf-8"))
        if not m:
            continue
        meta = yaml.safe_load(m.group(1)) or {}
        if "term" not in meta:
            continue
        parts = p.relative_to(NOTES).parts
        meta["_year"] = parts[0] if parts else "?"
        meta["_week"] = parts[1] if len(parts) > 1 else "?"
        out.append(meta)
    return out


def due_days(meta):
    r = meta.get("review") or {}
    last = r.get("last")
    if not last:
        return None
    try:
        d = datetime.date.fromisoformat(str(last))
    except ValueError:
        return None
    return (d + datetime.timedelta(days=int(r.get("interval", 0))) - TODAY).days


def bar(n, scale=2):
    return "█" * (n * scale)


def main():
    year_filter = None
    if "--year" in sys.argv:
        year_filter = sys.argv[sys.argv.index("--year") + 1]

    notes = load_all()
    if year_filter:
        notes = [n for n in notes if n["_year"] == year_filter]
    if not notes:
        sys.exit("노트 없음.")

    print(f"\n전체 키워드: {len(notes)}\n")

    # 연 단위
    by_year = Counter(n["_year"] for n in notes)
    print("연 단위")
    for y, c in sorted(by_year.items()):
        print(f"  {y}  {bar(c)} {c}")

    # 월 단위 (created 기준)
    by_month = Counter()
    for n in notes:
        c = str(n.get("created", ""))
        if len(c) >= 7:
            by_month[c[:7]] += 1
    print("\n월 단위 (생성일 기준)")
    for m, c in sorted(by_month.items()):
        print(f"  {m}  {bar(c)} {c}")

    # 주 단위
    by_week = Counter(f"{n['_year']}-{n['_week']}" for n in notes)
    print("\n주 단위")
    for w, c in sorted(by_week.items()):
        print(f"  {w}  {bar(c)} {c}")

    # 태그 분포
    tagc = Counter()
    for n in notes:
        for t in (n.get("tags") or []):
            tagc[t] += 1
    print("\n태그 분포")
    for t, c in tagc.most_common():
        print(f"  {t:<16} {bar(c)} {c}")

    # 복습 상태
    overdue, today_due, soon, ok, unset = [], [], [], [], []
    for n in notes:
        d = due_days(n)
        if d is None:
            unset.append(n["term"])
        elif d < 0:
            overdue.append((n["term"], -d))
        elif d == 0:
            today_due.append(n["term"])
        elif d <= 3:
            soon.append(n["term"])
        else:
            ok.append(n["term"])
    print("\n복습 상태")
    print(f"  연체   {len(overdue):>3}" +
          (("  " + ", ".join(f"{t}(-{d}d)" for t, d in sorted(overdue, key=lambda x: -x[1]))) if overdue else ""))
    print(f"  오늘   {len(today_due):>3}" + (("  " + ", ".join(today_due)) if today_due else ""))
    print(f"  3일내  {len(soon):>3}" + (("  " + ", ".join(soon)) if soon else ""))
    print(f"  여유   {len(ok):>3}")
    print(f"  미설정 {len(unset):>3}" + (("  " + ", ".join(unset)) if unset else ""))
    print()


if __name__ == "__main__":
    main()
