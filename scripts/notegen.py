#!/usr/bin/env python3
"""
M-Import 노트 생성기 (IMP-003).

extract.py(IMP-001/002)가 이미 뽑아낸 글 dict들을 받아 `notes/YYYY/Wnn/<slug>.md`를 쓴다.
이 모듈은 소스 디렉터리를 직접 순회하지 않는다 — 그건 CLI(`import_deonlv.py`, IMP-004) 몫이다
(extract.py 와의 관심사 분리를 그대로 따름: "여러 파일을 합쳐 노트를 만드는 오케스트레이션").

입력 post dict 형태(extract.parse_post + extract.tags_for 로 조립):
    {
        "term": str,
        "definition": str,
        "topic": str,             # 같은 topic 끼리 [[]] 링크 (plan §4)
        "tags": [str, ...],       # extract.tags_for() 결과 — 첫 태그가 그래프 노드 색
        "created": "YYYY-MM-DD",
        "source": "deonlv",       # provenance
        "origin": str,            # provenance: 원본 파일명
        "url": str or None,       # provenance: 원본 URL (없으면 frontmatter에 안 씀)
        "aliases": [str, ...],    # 옵션(M-Import-AI IMPAI-003) — 예: LLM이 term을 축약했을 때 원제목 보존
        "ai_links": [str, ...],   # 옵션(M-Import-AI IMPAI-002) — topic 달라도 임베딩 유사도로 찾은 링크
        "status": str,            # 옵션(M-Harvest HARV-004) — "new"면 인박스 스테이징 표시. 없으면 생략
    }

핵심 계약(plan §5-6, H-7):
- **idempotent**: `notes/.../<slug>.md`가 이미 있으면 기본 skip(덮어쓰지 않음) — `overwrite=True`일 때만 덮어씀.
- **dedupe**: 이번 배치 안에서 슬러그가 충돌하면(서로 다른 term이 같은 slug로 뭉개짐) 첫 글만 쓰고
  나머지는 skip + 경고(로그). 병합은 M-Harvest/AI 범위.
- **소스 미수정**: 이 모듈은 notes/ 아래에만 쓴다.
- `plan_notes()`(파일 I/O 없음, 판단만)와 `write_notes()`(실제 쓰기)를 분리해 `--dry-run`이
  같은 판단 로직을 재사용하도록 한다.
"""
import sys
import datetime

try:
    import yaml
except ImportError:
    sys.exit("PyYAML 필요: pip install pyyaml")

import vault as V

NOTES = V.NOTES


def build_links(posts):
    """topic 이 같은 다른 글들의 term 목록 + (있으면) post["ai_links"] 를 합쳐 post 별로 계산한다.

    "같은 주제 토큰을 가진 다른 글 → [[term]]"(plan_M-Import §4). `ai_links`는 M-Import-AI Layer 1
    (임베딩 유사도)이 topic 이 달라도 의미상 가까운 글을 찾아 채워주는 선택적 필드 — 없으면(기존
    호출부는 전부 없음) 동작이 그대로다(하위호환).
    """
    by_topic = {}
    for p in posts:
        by_topic.setdefault(p["topic"], []).append(p["term"])
    result = {}
    for p in posts:
        same_topic = [t for t in by_topic[p["topic"]] if t != p["term"]]
        ai_links = [t for t in (p.get("ai_links") or []) if t != p["term"]]
        seen, merged = set(), []
        for t in same_topic + ai_links:
            if t not in seen:
                seen.add(t)
                merged.append(t)
        result[p["term"]] = merged
    return result


def render_note(post, links):
    """post + links(다른 글의 term 목록) → frontmatter+본문 마크다운 문자열.

    term/definition 을 f-string 으로 직접 조립하지 않고 yaml.safe_dump 를 거친다 —
    new.py 에서 고친 것과 같은 이유(콜론 포함 term에서 YAML mapping 오인 방지, A-4/H-4).
    """
    meta = {
        "term": post["term"],
        "aliases": list(post.get("aliases") or []),
        "created": post["created"],
        "tags": list(post.get("tags") or []),
        "links": list(links),
        "review": {
            "last": post["created"],  # 원글 날짜부터 계산 → 임포트 직후 복습 큐에 들어옴(plan §6)
            "interval": 1,
            "ease": 2.5,
            "reps": 0,
        },
        "source": post.get("source", "deonlv"),
        "origin": post.get("origin", ""),
    }
    if post.get("url"):
        meta["url"] = post["url"]
    if post.get("status"):
        meta["status"] = post["status"]
    fm = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False,
                        default_flow_style=False).strip()
    links_body = "\n".join(f"- [[{l}]]" for l in links) if links else "- (같은 주제 글 없음)"
    return f"""---
{fm}
---

## 정의
{post['definition']}

## 연결
{links_body}
"""


def note_path(post, notes_dir=NOTES):
    """post['created'](ISO 날짜) 의 주차 폴더 아래 <slug(term)>.md 경로."""
    created = datetime.date.fromisoformat(str(post["created"]))
    return V.week_path(created, notes_dir) / f"{V.slug(post['term'])}.md"


def plan_notes(posts, notes_dir=NOTES, *, overwrite=False):
    """파일을 쓰지 않고 무엇을 쓸지만 결정한다 — `--dry-run`과 실제 쓰기가 이 판단을 공유한다.

    반환: {
        "to_write": [(Path, content_str), ...],
        "skipped_dup": [(term, slug, first_term), ...],   # 이번 배치 내 slug 충돌
        "skipped_exists": [(term, Path), ...],            # 이미 있는 노트(overwrite=False일 때만)
    }
    """
    links_by_term = build_links(posts)
    seen_slugs = {}
    to_write, skipped_dup, skipped_exists = [], [], []
    for p in posts:
        s = V.slug(p["term"])
        if s in seen_slugs:
            skipped_dup.append((p["term"], s, seen_slugs[s]))
            continue
        seen_slugs[s] = p["term"]
        path = note_path(p, notes_dir)
        if path.exists() and not overwrite:
            skipped_exists.append((p["term"], path))
            continue
        content = render_note(p, links_by_term.get(p["term"], []))
        to_write.append((path, content))
    return {"to_write": to_write, "skipped_dup": skipped_dup, "skipped_exists": skipped_exists}


def write_notes(posts, notes_dir=NOTES, *, overwrite=False):
    """plan_notes() 대로 실제로 파일을 쓴다.

    반환: (written_paths, plan) — written_paths 는 G1 자동 커밋(IMP-004)이 그대로 쓸 수 있다.
    """
    plan = plan_notes(posts, notes_dir, overwrite=overwrite)
    written = []
    for path, content in plan["to_write"]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        written.append(path)
    for term, s, first in plan["skipped_dup"]:
        print(f"[notegen] slug 충돌 — 건너뜀: '{term}' (slug={s!r}, 이미 '{first}' 사용)",
              file=sys.stderr)
    return written, plan
