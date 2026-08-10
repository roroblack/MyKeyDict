#!/usr/bin/env python3
"""
DeonLv 임포터 CLI — extract.py(IMP-001/002) + notegen.py(IMP-003)를 오케스트레이션한다.

`--src`(로컬 DeonLv 체크아웃)를 재귀적으로 순회해 글을 찾고, 루트 `index.html`로 범주를
매핑한 뒤, `notes/YYYY/Wnn/*.md`로 임포트한다. 네트워크 접근은 하지 않는다(D-I1, R0-5) —
소스 확보(clone/pull)는 `make import-fetch`로 분리돼 있다.

사용법:
    python scripts/import_deonlv.py --src sources/DeonLv --dry-run   # 미리보기, 파일 안 씀
    python scripts/import_deonlv.py --src sources/DeonLv             # 실제 생성 + 자동 커밋
    python scripts/import_deonlv.py --src sources/DeonLv --overwrite --no-commit
    python scripts/import_deonlv.py --src sources/DeonLv --enrich embed        # Layer 1(범주·링크 보강)
    python scripts/import_deonlv.py --src sources/DeonLv --enrich llm         # Layer 2(term 축약, 옵션)
    python scripts/import_deonlv.py --src sources/DeonLv --enrich both

`--src` 아래를 재귀적으로 찾는다 — 소스가 평평한 디렉터리든(예전 구조) `.blog/<topic>/`
하위폴더든(2026-08 기준 실제 구조, HISTORY 2026-08-06 참조) 상관없이 동작한다.

`--enrich`(M-Import-AI, 옵션 — plan_M-Import-AI 참조): 모델·네트워크가 없으면 조용히 Layer 0으로
강등한다(I-6). **`llm`이 실제로 term을 하나라도 바꾸면 이번 실행은 자동 커밋을 강제로 끈다** —
생성 LLM 출력은 비결정적이라 사람이 검토한 뒤 직접 커밋해야 한다(A-4, RULE §M-Import-AI 원칙).
"""
import sys
from pathlib import Path

import extract as E
import notegen as G
import vault as V
import enrich as EN
from commit import commit

# 파라미터 기본값(하드코딩 아님, extract.py의 DEFAULT_YEAR 와 같은 성격) — CLI 플래그로 바꿀 수 있다.
DEFAULT_REPO_URL = "https://github.com/roroblack/DeonLv"
DEFAULT_BRANCH = "main"


def arg(flag, default=""):
    if flag in sys.argv:
        i = sys.argv.index(flag)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default


def _rel_posix(path, src):
    return path.relative_to(src).as_posix()


def collect_posts(src, *, repo_url=DEFAULT_REPO_URL, branch=DEFAULT_BRANCH, year=E.DEFAULT_YEAR):
    """src 아래 *.html 을 재귀 순회해 post dict 목록을 만든다. 소스는 읽기만 한다.

    반환: (posts, skipped) — skipped 는 [(rel_path, 사유)] (should_skip 필터·읽기 실패).
    """
    src = Path(src)
    index_map = {}
    index_path = src / "index.html"
    if index_path.exists():
        index_map = E.parse_index(index_path.read_text(encoding="utf-8"))
    else:
        print(f"[import] 경고: index.html 없음({index_path}) — 전부 범주 없이 임포트됨", file=sys.stderr)

    posts, skipped = [], []
    for p in sorted(src.rglob("*.html")):
        rel = _rel_posix(p, src)
        if E.should_skip(rel):
            continue  # 중복 변형(_base64/.old)·index.html — 정상 필터, 경고 아님
        try:
            html = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError) as e:
            skipped.append((rel, str(e)))
            print(f"[import] 읽기 실패 — 건너뜀: {rel} ({e})", file=sys.stderr)
            continue
        parsed = E.parse_post(html, rel, year=year)
        posts.append({
            "term": parsed["term"],
            "definition": parsed["definition"],
            "topic": parsed["topic"],
            "category": E.category_of(rel, index_map),  # None이면 index.html 미등재(정상, IMP-002)
            "tags": E.tags_for(rel, index_map),
            "created": parsed["created"],
            "source": "deonlv",
            "origin": parsed["origin"],
            "url": f"{repo_url}/blob/{branch}/{rel}",
        })
    return posts, skipped


# M-Import-AI Layer 1(IMPAI-002) 파라미터. 실 vault(65글, sources/DeonLv, 2026-08-10)로 실측해
# 정한 값 — plan_M-Import-AI §검증 참조(추측 아님, A-2).
CATEGORY_SIM_THRESHOLD = 0.55
# 0.71 이상 상위 20쌍은 육안 확인 결과 전부 의미 있는 연결(예: 같은 날짜의 학습노트/회고 짝,
# 같은 개념(PCA·검증 등)을 다루는 글끼리). 반면 0.60~0.61 구간만 봐도 61쌍이 몰려있고 태반이
# "둘 다 ML 관련 부트캠프 글"이라는 정도의 억지 매칭(예: "Matplotlib·Seaborn" <-> "MySQL DBMS
# 입문" 0.610) — 정밀도 우선으로 0.71에 가깝게 보수적으로 잡는다.
LINK_SIM_THRESHOLD = 0.7


def apply_layer1_embed(posts, embed_provider):
    """임베딩 유사도로 (1) 범주 없는 글에 범주 추론 (2) topic 달라도 의미상 가까운 글 자동 연결.

    결정적 계산(같은 입력 → 같은 임베딩)이라 생성 LLM과 달리 자동 커밋을 막지 않는다(I-6 — 검토
    필수 대상은 "생성"이지 "분류/연결"이 아니다). 모델 로드 실패 시 posts를 그대로 반환(강등).

    범주 추론은 **범주별 centroid(평균 벡터)**와 비교한다 — "가장 비슷한 글 하나"와 비교하는
    최근접이웃 방식은 실측에서 노이즈에 취약했다(예: "NAVER 뉴스 카테고리 분류"가 우연히 유사한
    회고 글 하나 때문에 회고로 오분류됨). centroid는 그 범주의 평균적인 특징과 비교하므로 더
    안정적이었다(실측으로 확인, plan_M-Import-AI §검증).
    """
    summary = {"applied": False, "categorized": 0, "linked": 0}
    if embed_provider is None or not embed_provider.available():
        return summary

    texts = [f"{p['term']} {p['definition']}" for p in posts]
    emb = embed_provider.embed(texts)
    if emb is None:
        return summary
    sims = emb @ emb.T
    n = len(posts)

    categories = sorted({p["category"] for p in posts if p["category"]})
    if categories:
        import numpy as np
        centroids = {}
        for c in categories:
            idx = [i for i, p in enumerate(posts) if p["category"] == c]
            v = emb[idx].mean(axis=0)
            norm = np.linalg.norm(v)
            centroids[c] = v / norm if norm else v
        for i, p in enumerate(posts):
            if p["category"]:
                continue
            best_c = max(categories, key=lambda c: float(np.dot(emb[i], centroids[c])))
            if float(np.dot(emb[i], centroids[best_c])) >= CATEGORY_SIM_THRESHOLD:
                p["category"] = best_c
                p["tags"] = [best_c, p["topic"]]
                summary["categorized"] += 1

    for i in range(n):
        for j in range(i + 1, n):
            if posts[i]["topic"] == posts[j]["topic"]:
                continue  # 이미 topic 링크로 연결됨(notegen.build_links)
            if sims[i][j] >= LINK_SIM_THRESHOLD:
                posts[i].setdefault("ai_links", []).append(posts[j]["term"])
                posts[j].setdefault("ai_links", []).append(posts[i]["term"])
                summary["linked"] += 1

    summary["applied"] = True
    return summary


def apply_layer2_llm(posts, llm_provider):
    """긴 글 제목(term)을 그래프 노드용 짧은 한국어 키워드로 축약. 원제목은 aliases로 보존.

    비결정적 출력이라 이 함수가 뭔가 바꾸면(summary["shortened"]>0) 호출부가 자동 커밋을 강제로
    꺼야 한다(I-6) — 그 판단은 main()이 한다, 여기선 posts만 바꾼다.
    """
    summary = {"applied": False, "shortened": 0}
    if llm_provider is None or not llm_provider.available():
        return summary
    for p in posts:
        short = llm_provider.shorten_term(p["term"])
        if short and short != p["term"]:
            p["aliases"] = [p["term"]]
            p["term"] = short
            summary["shortened"] += 1
    summary["applied"] = True
    return summary


def _print_plan(plan, posts):
    no_category = sum(1 for p in posts if len(p["tags"]) < 2)
    print(f"후보 글 {len(posts)}개 → 생성 {len(plan['to_write'])} / "
          f"이미 있음(skip) {len(plan['skipped_exists'])} / slug충돌(skip) {len(plan['skipped_dup'])}")
    if no_category:
        print(f"  (범주 없음 — index.html 미등재, 주제 태그만 부여: {no_category}개, "
              f"HISTORY 2026-08-06 IMP-003 참조)")
    for path, _ in plan["to_write"][:20]:
        print(f"  + {path.relative_to(V.ROOT)}")
    if len(plan["to_write"]) > 20:
        print(f"  ... 외 {len(plan['to_write']) - 20}개")
    for term, s, first in plan["skipped_dup"]:
        print(f"  ! slug충돌: '{term}' (slug={s!r}) — 이미 '{first}' 가 사용 중, 건너뜀")


def main():
    src = arg("--src")
    if not src:
        sys.exit('사용법: python scripts/import_deonlv.py --src <DeonLv 체크아웃 경로> [--dry-run] [--overwrite] [--no-commit] [--enrich embed|llm|both]')
    src_path = Path(src)
    if not src_path.exists():
        sys.exit(f"--src 경로 없음: {src_path}")

    repo_url = arg("--repo-url", DEFAULT_REPO_URL)
    branch = arg("--branch", DEFAULT_BRANCH)
    dry_run = "--dry-run" in sys.argv
    overwrite = "--overwrite" in sys.argv
    do_commit = "--no-commit" not in sys.argv
    enrich_mode = arg("--enrich", "")  # "", "embed", "llm", "both"
    want_embed = enrich_mode in ("embed", "both")
    want_llm = enrich_mode in ("llm", "both")

    posts, _skipped = collect_posts(src_path, repo_url=repo_url, branch=branch)
    if not posts:
        sys.exit(f"임포트할 글 없음: {src_path} 아래 *.html 을 못 찾았거나 전부 필터됨(_base64/.old/index.html).")

    if want_embed:
        r1 = apply_layer1_embed(posts, EN.EmbedProvider())
        if r1["applied"]:
            print(f"[enrich:embed] 범주 추론 {r1['categorized']}건, 자동 링크 {r1['linked']}건")
        else:
            print("[enrich:embed] 사용 불가 — Layer 0 그대로 진행", file=sys.stderr)

    llm_shortened = 0
    if want_llm:
        r2 = apply_layer2_llm(posts, EN.LLMProvider())
        llm_shortened = r2["shortened"]
        if r2["applied"]:
            print(f"[enrich:llm] term 축약 {r2['shortened']}건")
        else:
            print("[enrich:llm] 사용 불가 — Layer 0 그대로 진행", file=sys.stderr)
        if llm_shortened:
            do_commit = False
            print("[enrich:llm] 생성 LLM이 term을 바꿨다 — 이번 실행은 자동 커밋을 끈다. "
                  "결과를 검토한 뒤 직접 커밋해라(I-6).", file=sys.stderr)

    if dry_run:
        plan = G.plan_notes(posts, notes_dir=G.NOTES, overwrite=overwrite)
        print("[dry-run] 실제로 파일을 쓰지 않음.\n")
        _print_plan(plan, posts)
        return

    written, plan = G.write_notes(posts, notes_dir=G.NOTES, overwrite=overwrite)
    _print_plan(plan, posts)

    if not written:
        print("새로 생성된 노트 없음 — 커밋 건너뜀.")
        return

    rel_paths = [p.relative_to(V.ROOT) for p in written]
    if commit(rel_paths, f"import(deonlv): {len(written)} notes", enabled=do_commit):
        print(f"  커밋됨 ({len(written)}개 노트).")
    print("\nbuild.py 재실행 권장 (python scripts/build.py).")


if __name__ == "__main__":
    main()
