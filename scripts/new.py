#!/usr/bin/env python3
"""
키워드 노트 생성 헬퍼.
현재 ISO 연도/주차 폴더(notes/YYYY/Wnn/)에 템플릿을 채워 노트를 만든다.

사용법:
    python scripts/new.py "Gradient Descent"
    python scripts/new.py "Gradient Descent" --tags optimization,math --links Backprop,Loss
    python scripts/new.py "Gradient Descent" --no-commit   # 노트만 만들고 자동 커밋 안 함

기본은 생성 후 자동 git 커밋(G1). git 저장소가 아니면 노트는 그대로 만들고 커밋만 건너뛴다.
"""
import re
import sys
import datetime
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("PyYAML 필요: pip install pyyaml")

from commit import commit  # scripts/ 가 sys.path[0] 이라 동일 폴더 commit.py 를 import

ROOT = Path(__file__).resolve().parent.parent
NOTES = ROOT / "notes"
TODAY = datetime.date.today()


def slug(s):
    s = re.sub(r"[^\w\s-]", "", s.lower())
    s = re.sub(r"[\s_]+", "-", s).strip("-")
    # 전부 특수문자뿐인 term(예: "***")이면 빈 문자열이 나온다 — 빈 파일명 방지.
    return s or "untitled"


def build_content(term, tags, links):
    """frontmatter + 본문 마크다운을 만든다.

    term/tags/links 를 f-string 으로 직접 박아 넣지 않고 yaml.safe_dump 를 거친다.
    term 에 ": "(콜론+공백) 이 들어가면(예: DeonLv 글 제목 "분석: model.fit()...")
    수동 문자열 조립은 YAML mapping 으로 오인되어 build.py/review.py 가 파싱 실패한다 —
    review.py의 write_review()와 동일하게 safe_dump 로 이스케이프한다.
    """
    meta = {
        "term": term,
        "aliases": [],
        "created": TODAY.isoformat(),
        "tags": tags,
        "links": links,
        "review": {
            "last": TODAY.isoformat(),
            "interval": 1,
            "ease": 2.5,
            "reps": 0,
        },
    }
    fm = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False,
                        default_flow_style=False).strip()
    return f"""---
{fm}
---

## 정의
한 줄 정의.

## 핵심
-

## 연결
-
"""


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

    content = build_content(term, tags, links)
    path.write_text(content, encoding="utf-8")
    print(f"생성: {path.relative_to(ROOT)}")
    print(f"  주차 {iso[0]}-W{iso[1]:02d}  태그 {tags or '-'}  링크 {links or '-'}")

    # G1: 생성은 이미 끝났다(위). 커밋은 부수효과 — 실패해도 노트는 남는다(D-2).
    do_commit = "--no-commit" not in sys.argv
    rel = path.relative_to(ROOT)
    if commit([rel], f"add(W{iso[1]:02d}): {term}", enabled=do_commit):
        print("  커밋됨.")


if __name__ == "__main__":
    main()
