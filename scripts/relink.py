#!/usr/bin/env python3
"""볼트 전체를 다시 임베딩해 의미상 가까운 노트의 본문 링크를 갱신한다."""
import re
import sys
from pathlib import Path

import numpy as np
import yaml

import vault as V
import enrich as EN
from commit import commit

ROOT = Path(__file__).resolve().parent.parent
NOTES = ROOT / "notes"
START = "<!-- relink:start -->"
END = "<!-- relink:end -->"
MANAGED_RE = re.compile(re.escape(START) + r".*?" + re.escape(END), re.DOTALL)

# Relink-specific calibration on the 73-note vault using KURE-v1 pairwise scores:
# 0.70 resolved 0/20 isolated notes (38 edges), while 0.63 resolved 15/20
# (173 edges, 5 still isolated). 0.63 is the knee: 0.62 adds 34 edges but
# resolves no additional isolated notes. The remaining 5 notes are intentionally
# left isolated because the vault has no close matching topics for them.
RELINK_SIM_THRESHOLD = 0.63


def _note(path):
    raw = path.read_text(encoding="utf-8")
    split = V.split_frontmatter(raw)
    if split is None:
        return None
    meta = yaml.safe_load(split[0]) or {}
    term = meta.get("term")
    if not term:
        return None
    return {"path": path, "raw": raw, "fm": split[0], "body": split[1],
            "meta": meta, "term": str(term),
            "text": f"{term} {V.extract_definition(split[1])}"}


def _manual_links(note):
    """frontmatter와 관리 구간 밖 본문의 기존 링크 term 집합."""
    links = note["meta"].get("links") or []
    result = {str(x) for x in links if isinstance(x, (str, int, float))}
    body = MANAGED_RE.sub("", note["body"])
    result.update(V.WIKILINK_RE.findall(body))
    return result


def _replace_section(body, terms):
    section = ""
    if terms:
        lines = [START, "## 관련 (자동)"]
        lines += [f"- [[{term}]]" for term in terms]
        lines.append(END)
        section = "\n".join(lines)
    match = MANAGED_RE.search(body)
    if match:
        before = body[:match.start()].rstrip("\n")
        after = body[match.end():].lstrip("\n")
        if section:
            new_body = before + "\n\n" + section + "\n" + after
        else:
            new_body = before + ("\n\n" + after if after else "\n")
    else:
        new_body = body.rstrip("\n")
        if section:
            new_body += "\n\n" + section + "\n"
        elif body.endswith("\n"):
            new_body += "\n"
    return new_body


def plan_relink(notes_dir=NOTES, embed_provider=None,
                sim_threshold=RELINK_SIM_THRESHOLD):
    """읽기만 하며 relink가 바꿀 본문을 계산한다."""
    notes = [n for p in V.iter_note_paths(notes_dir) if (n := _note(p)) is not None]
    empty = {"updates": [], "unchanged": [], "pairs": [], "notes": len(notes), "available": False}
    if not notes or embed_provider is None or not embed_provider.available():
        return empty
    embeddings = embed_provider.embed([n["text"] for n in notes])
    if embeddings is None:
        return empty
    empty["available"] = True
    manual = [_manual_links(n) for n in notes]
    desired = [set() for _ in notes]
    sims = embeddings @ embeddings.T
    for i in range(len(notes)):
        for j in range(i + 1, len(notes)):
            a, b = notes[i], notes[j]
            ta, tb = a["meta"].get("topic"), b["meta"].get("topic")
            if ta is not None and tb is not None and ta == tb:
                continue
            if b["term"] in manual[i] or a["term"] in manual[j]:
                continue
            if float(sims[i][j]) >= sim_threshold:
                desired[i].add(b["term"])
                desired[j].add(a["term"])
                empty["pairs"].append((a["term"], b["term"], float(sims[i][j])))
    for n, terms in zip(notes, desired):
        new_body = _replace_section(n["body"], sorted(terms, key=str.casefold))
        # split_frontmatter()의 정규식은 구분자 뒤 공백을 소비할 수 있으므로,
        # frontmatter와 그 사이의 원래 줄바꿈은 raw에서 그대로 보존한다.
        prefix = n["raw"][:-len(n["body"])] if n["body"] else n["raw"]
        new_raw = prefix + new_body
        if new_raw != n["raw"]:
            empty["updates"].append((n["path"], new_raw))
        else:
            empty["unchanged"].append(n["path"])
    return empty


def do_relink(notes_dir=NOTES, embed_provider=None,
              sim_threshold=RELINK_SIM_THRESHOLD):
    """plan_relink 결과를 실제 파일에 반영한다."""
    plan = plan_relink(notes_dir, embed_provider, sim_threshold)
    for path, content in plan["updates"]:
        path.write_text(content, encoding="utf-8")
    return plan


def main():
    dry_run = "--dry-run" in sys.argv
    do_commit = "--no-commit" not in sys.argv
    provider = EN.EmbedProvider()
    plan = plan_relink(NOTES, provider, RELINK_SIM_THRESHOLD)
    if not plan["available"]:
        print("[relink] 임베딩 모델을 사용할 수 없어 종료합니다 — 아무것도 쓰지 않음(I-6).")
        return
    print(f"[relink] 노트 {plan['notes']}개, 새 연결 {len(plan['pairs'])}쌍, "
          f"변경 {len(plan['updates'])}개")
    for a, b, sim in plan["pairs"]:
        print(f"  + {a} <-> {b} ({sim:.3f})")
    if dry_run:
        print("[dry-run] 실제로 파일을 쓰지 않음.")
        return
    for path, content in plan["updates"]:
        path.write_text(content, encoding="utf-8")
    paths = [p.relative_to(ROOT) for p, _ in plan["updates"]]
    if paths and commit(paths, f"relink: {len(paths)} notes updated", enabled=do_commit):
        print("  커밋됨.")


if __name__ == "__main__":
    main()
