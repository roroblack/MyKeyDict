#!/usr/bin/env python3
"""
키워드 노트 생성 헬퍼.
현재 ISO 연도/주차 폴더(notes/YYYY/Wnn/)에 템플릿을 채워 노트를 만든다.

사용법:
    python scripts/new.py "Gradient Descent"
    python scripts/new.py "Gradient Descent" --tags optimization,math --links Backprop,Loss
"""
import re
import sys
import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTES = ROOT / "notes"
TODAY = datetime.date.today()


def slug(s):
    s = re.sub(r"[^\w\s-]", "", s.lower())
    return re.sub(r"[\s_]+", "-", s).strip("-")


def arg(flag):
    if flag in sys.argv:
        i = sys.argv.index(flag)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return ""


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("--"):
        sys.exit('사용법: python scripts/new.py "Term Name" [--tags a,b] [--links X,Y]')
    term = sys.argv[1]
    tags = [t.strip() for t in arg("--tags").split(",") if t.strip()]
    links = [l.strip() for l in arg("--links").split(",") if l.strip()]

    iso = TODAY.isocalendar()  # (year, week, weekday)
    folder = NOTES / str(iso[0]) / f"W{iso[1]:02d}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{slug(term)}.md"
    if path.exists():
        sys.exit(f"이미 존재: {path.relative_to(ROOT)}")

    def ylist(xs):
        return "[" + ", ".join(xs) + "]"

    content = f"""---
term: {term}
aliases: []
created: {TODAY.isoformat()}
tags: {ylist(tags)}
links: {ylist(links)}
review:
  last: {TODAY.isoformat()}
  interval: 1
  ease: 2.5
  reps: 0
---

## 정의
한 줄 정의.

## 핵심
- 

## 연결
- 
"""
    path.write_text(content, encoding="utf-8")
    print(f"생성: {path.relative_to(ROOT)}")
    print(f"  주차 {iso[0]}-W{iso[1]:02d}  태그 {tags or '-'}  링크 {links or '-'}")


if __name__ == "__main__":
    main()
