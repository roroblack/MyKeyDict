#!/usr/bin/env python3
"""Backfill concept tags from note titles/definitions, then optionally embeddings."""
import sys
from pathlib import Path

import numpy as np
import yaml

import vault as V
import enrich as EN
from commit import commit

ROOT = Path(__file__).resolve().parent.parent
NOTES = ROOT / "notes"

# Operational/category tags are not useful keyword nodes.
MANAGEMENT_TAGS = {"일자", "회고", "retrospective", "실습", "기타", "team", "data", "analytics"}
ALIASES = {
    "llm": ("대규모 언어 모델",), "transformer": ("트랜스포머",),
    "attention": ("어텐션",), "nlp": ("자연어",), "ml": ("머신러닝",),
    "dl": ("딥러닝",),
}
# 실측: llm seed 5개 뒤 관련 노트가 0.643~0.663, 일반 ML/DL/MySQL은 그 아래로
# 이어져 0.65를 선택했다. llm 하나로만 검증된 값이며 다른 키워드 일반화는 미확인(A-5).
KEYWORD_EMBED_THRESHOLD = 0.65


def _note(path):
    raw = path.read_text(encoding="utf-8")
    split = V.split_frontmatter(raw)
    if split is None:
        return None
    fm, body = split
    meta = yaml.safe_load(fm) or {}
    term = meta.get("term")
    if not term:
        return None
    return {"path": path, "raw": raw, "fm": fm, "body": body, "meta": meta,
            "term": str(term), "definition": V.extract_definition(body),
            "tags": [str(x) for x in (meta.get("tags") or [])]}


def _match(text, phrase):
    text, phrase = text.casefold(), phrase.casefold().strip()
    if not phrase:
        return False
    # Latin abbreviations need boundaries; Korean phrases work as substring.
    if phrase.isascii() and phrase.replace(" ", "").isalnum():
        import re
        return re.search(r"(?<![A-Za-z0-9_])" + re.escape(phrase) + r"(?![A-Za-z0-9_])", text) is not None
    return phrase in text


def _candidates(notes):
    values = {}
    for n in notes:
        for tag in n["tags"]:
            key = tag.casefold()
            if key not in {x.casefold() for x in MANAGEMENT_TAGS}:
                values.setdefault(key, tag.casefold())
    return values


def _aliases(keyword):
    return (keyword,) + tuple(ALIASES.get(keyword, ()))


def _rule_tags(notes, def_min_count):
    vocab = _candidates(notes)
    additions = [set() for _ in notes]
    seeds = {k: set() for k in vocab}
    for i, n in enumerate(notes):
        hay_title = n["term"]
        definition = n["definition"]
        for keyword in vocab:
            aliases = _aliases(keyword)
            title_hit = any(_match(hay_title, a) for a in aliases)
            counts = sum(definition.casefold().count(a.casefold()) for a in aliases)
            if title_hit or counts >= def_min_count:
                if keyword not in {t.casefold() for t in n["tags"]}:
                    additions[i].add(keyword)
                seeds[keyword].add(i)
    return additions, seeds, vocab


def _embed_tags(notes, additions, seeds, vocab, embed_provider, embed_threshold,
                max_embed_additions=8):
    # 실측(2026-08-12, 73노트 실 볼트): llm/react/transformer처럼 좁은 개념은 centroid가
    # 새로 추가하는 노트가 1~4%(1~3개)에 그쳤지만, ml/dl/nlp/numpy처럼 vault 전체가 사실상
    # 다 관련 있는 넓은 우산 개념은 같은 0.65 임계값에서 18~49%(13~36개)를 쓸어담았다 —
    # centroid가 변별력을 잃었다는 신호. mysql(5개)과 numpy(13개) 사이에 자연스러운 gap이
    # 있어 max_embed_additions=8을 기본값으로 삼는다: 이 상한을 넘는 키워드는 embedding
    # 보완을 아예 건너뛰고 규칙 기반 태그만 유지한다(전부 적용하거나 전부 스킵 — 부분 적용은
    # 임의로 상위 N개만 자르는 것이라 오히려 더 자의적).
    if embed_provider is None or not embed_provider.available():
        return
    multi = [k for k, ids in seeds.items() if len(ids) >= 2]
    if not multi:
        return
    vectors = embed_provider.embed([n["term"] + " " + n["definition"] for n in notes])
    if vectors is None:
        return
    vectors = np.asarray(vectors, dtype=float)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    vectors = vectors / np.maximum(norms, 1e-12)
    for keyword in multi:
        centroid = vectors[sorted(seeds[keyword])].mean(axis=0)
        centroid /= max(float(np.linalg.norm(centroid)), 1e-12)
        sims = vectors @ centroid
        candidates = [i for i, score in enumerate(sims)
                     if float(score) >= embed_threshold
                     and keyword not in {t.casefold() for t in notes[i]["tags"]}]
        if len(candidates) > max_embed_additions:
            continue
        for i in candidates:
            additions[i].add(keyword)


def _with_tags(note, additions):
    if not additions:
        return note["raw"]
    tags = list(note["tags"])
    present = {t.casefold() for t in tags}
    tags.extend(t for t in sorted(additions, key=str.casefold) if t.casefold() not in present)
    meta = dict(note["meta"])
    meta["tags"] = tags
    fm = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False).rstrip("\n")
    return "---\n" + fm + "\n---\n" + note["body"]


def plan_backfill(notes_dir=NOTES, embed_provider=None, def_min_count=2,
                  embed_threshold=KEYWORD_EMBED_THRESHOLD, max_embed_additions=8):
    notes = [n for p in V.iter_note_paths(notes_dir) if (n := _note(p)) is not None]
    additions, seeds, vocab = _rule_tags(notes, def_min_count)
    _embed_tags(notes, additions, seeds, vocab, embed_provider, embed_threshold, max_embed_additions)
    updates = []
    for n, add in zip(notes, additions):
        new_raw = _with_tags(n, add)
        if new_raw != n["raw"]:
            updates.append((n["path"], new_raw, sorted(add)))
    return {"notes": len(notes), "updates": updates, "additions": sum(len(a) for a in additions),
            "keywords": vocab, "seeds": seeds}


def do_backfill(notes_dir=NOTES, embed_provider=None, def_min_count=2,
                embed_threshold=KEYWORD_EMBED_THRESHOLD, max_embed_additions=8):
    plan = plan_backfill(notes_dir, embed_provider, def_min_count, embed_threshold, max_embed_additions)
    for path, content, _ in plan["updates"]:
        path.write_text(content, encoding="utf-8")
    return plan


def main():
    dry_run = "--dry-run" in sys.argv
    do_commit = "--no-commit" not in sys.argv
    provider = EN.EmbedProvider()
    plan = plan_backfill(NOTES, provider, 2, KEYWORD_EMBED_THRESHOLD)
    print(f"[keywords] notes={plan['notes']} updates={len(plan['updates'])} additions={plan['additions']}")
    for path, _, tags in plan["updates"]:
        print(f"  + {path.relative_to(ROOT)}: {', '.join(tags)}")
    if dry_run:
        print("[dry-run] files unchanged")
        return
    for path, content, _ in plan["updates"]:
        path.write_text(content, encoding="utf-8")
    paths = [p.relative_to(ROOT) for p, _, _ in plan["updates"]]
    if paths and commit(paths, f"keywords: {plan['additions']} tags backfilled", enabled=do_commit):
        print("  committed")


if __name__ == "__main__":
    main()
