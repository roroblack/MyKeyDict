#!/usr/bin/env python3
"""
주/월/연 단위 집계와 복습 상태 요약 + 주간 롤업(G2) 생성.
"월단위 보관, 연단위 관리"를 자동 집계 뷰로 제공한다.

사용법:
    python scripts/stats.py            # 전체 요약(콘솔)
    python scripts/stats.py --year 2026
    python scripts/stats.py --rollup   # 주차별 notes/YYYY/Wnn/_index.md 생성 + 자동 커밋
    python scripts/stats.py --rollup --no-commit

`_index.md`는 **파생 산출물**(I-1) — 노트에서 언제든 재생성 가능하다. `dist/graph.html`과 달리
`notes/` 트리 안에 두고 git에 커밋한다(GitHub·Obsidian에서 바로 훑어보는 게 목적, plan_M2 D-M2-1).
`new.py`/`notegen.py`의 idempotent-skip과 달리 **매번 덮어쓴다** — 사용자가 손대는 파일이 아니다.
"""
import sys
import datetime
from collections import Counter
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("PyYAML 필요: pip install pyyaml")

import vault as V
from commit import commit

ROOT = Path(__file__).resolve().parent.parent
NOTES = ROOT / "notes"
TODAY = datetime.date.today()


def load_all():
    out = []
    for p in V.iter_note_paths(NOTES):
        split = V.split_frontmatter(p.read_text(encoding="utf-8"))
        if split is None:
            continue
        meta = yaml.safe_load(split[0]) or {}
        if "term" not in meta:
            continue
        parts = p.relative_to(NOTES).parts
        meta["_year"] = parts[0] if parts else "?"
        meta["_week"] = parts[1] if len(parts) > 1 else "?"
        out.append(meta)
    return out


def due_days(meta):
    return V.days_until_review(meta.get("review"), today=TODAY)


def bar(n, scale=2):
    return "█" * (n * scale)


def _review_buckets(notes):
    """notes(meta dict 목록) -> (overdue, today_due, soon, ok, unset). due_days()와 같은 분류 기준."""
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
    return overdue, today_due, soon, ok, unset


def group_by_week(notes):
    """notes -> {(year, week): [note, ...]}. 폴더 위치(=created 주차, new.py/notegen.py가 그렇게 둠) 기준."""
    groups = {}
    for n in notes:
        groups.setdefault((n["_year"], n["_week"]), []).append(n)
    return groups


def render_rollup(year, week, notes):
    """주차 하나의 노트 목록 -> `_index.md` 내용.

    "이번 주 추가"는 이 주차 폴더에 있는 노트 전부(=created 주차). "복습 상태"는 그 노트들의
    **오늘 기준** 현재 상태다 — "그 주에 실제로 복습한 이력"이 아니다(스키마에 복습 로그가 없어
    범위 밖으로 뺌, plan_M2 §2, A-4).
    """
    ordered = sorted(notes, key=lambda n: (str(n.get("created", "")), n["term"]))
    lines = [
        f"# {year} {week} 롤업",
        "",
        "> 자동 생성된 파생 산출물입니다 — `make rollup`으로 재생성됩니다. 직접 편집하지 마세요.",
        "",
        f"## 이번 주 추가 ({len(ordered)}개)",
    ]
    for n in ordered:
        tags = ", ".join(n.get("tags") or []) or "-"
        lines.append(f"- [[{n['term']}]] — {tags}")

    overdue, today_due, soon, ok, unset = _review_buckets(ordered)
    lines += ["", "## 복습 상태 (오늘 기준)"]
    lines.append(f"- 연체 {len(overdue)}" +
                 ((": " + ", ".join(f"{t}(-{d}d)" for t, d in overdue)) if overdue else ""))
    lines.append(f"- 오늘 {len(today_due)}" + ((": " + ", ".join(today_due)) if today_due else ""))
    lines.append(f"- 3일내 {len(soon)}" + ((": " + ", ".join(soon)) if soon else ""))
    lines.append(f"- 여유 {len(ok)}")
    lines.append(f"- 미설정 {len(unset)}" + ((": " + ", ".join(unset)) if unset else ""))
    lines.append("")
    return "\n".join(lines)


def write_rollups(notes, notes_dir=NOTES):
    """주차별로 묶어 `_index.md`를 (덮어)쓴다. 반환: 쓴 Path 목록(정렬됨)."""
    written = []
    for (year, week), ns in group_by_week(notes).items():
        path = Path(notes_dir) / year / week / "_index.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_rollup(year, week, ns), encoding="utf-8")
        written.append(path)
    return sorted(written)


def main():
    year_filter = None
    if "--year" in sys.argv:
        year_filter = sys.argv[sys.argv.index("--year") + 1]

    notes = load_all()
    if year_filter:
        notes = [n for n in notes if n["_year"] == year_filter]
    if not notes:
        sys.exit("노트 없음.")

    if "--rollup" in sys.argv:
        written = write_rollups(notes, NOTES)
        print(f"롤업 {len(written)}개 주차 갱신:")
        for p in written:
            print(f"  {p.relative_to(ROOT)}")
        do_commit = "--no-commit" not in sys.argv
        rels = [p.relative_to(ROOT) for p in written]
        if commit(rels, f"rollup: {len(written)} weeks", enabled=do_commit):
            print("  커밋됨.")
        return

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
    overdue, today_due, soon, ok, unset = _review_buckets(notes)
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
