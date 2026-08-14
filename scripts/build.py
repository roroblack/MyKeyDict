#!/usr/bin/env python3
"""
keyword-vault 빌더 (Obsidian 스타일)

notes/ 의 키워드 마크다운을 파싱해 단일 self-contained HTML(dist/graph.html)을 만든다.
- D3.js 를 인라인 임베드 → CDN/인터넷 불필요. 파일 하나만 있으면 영원히 열림.
- 본문 [[위키링크]] 자동 파싱 → 엣지 생성
- 자동 백링크(이 키워드를 참조하는 노트) 패널

사용법:
    python scripts/build.py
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
import keywords as K

ROOT = Path(__file__).resolve().parent.parent
NOTES = ROOT / "notes"
DIST = ROOT / "dist"
VENDOR = ROOT / "vendor" / "d3.min.js"
# 그래프 렌더링 JS의 원본은 web/graph-2d.js·web/graph-3d.js다(M-Web WEB-004) — 정적 빌드(이 파일)와
# 웹 앱(web/index.html)이 같은 JS를 공유한다. 여기서는 텍스트로 읽어 __DATA__/__REVIEW_LOG__를
# 치환한 뒤 HTML_TEMPLATE/HTML_3D에 그대로 끼워넣는다(이전엔 이 JS가 build.py 안에 문자열로
# 직접 박혀있었다 — 웹 앱이 같은 렌더링 코드를 재사용할 수 있도록 파일로 뺐다).
GRAPH_2D_JS = ROOT / "web" / "graph-2d.js"
GRAPH_3D_JS = ROOT / "web" / "graph-3d.js"
REVIEW_LOG = ROOT / ".review_log.jsonl"
TODAY = datetime.date.today()


def parse_note(path: Path):
    raw = path.read_text(encoding="utf-8")
    split = V.split_frontmatter(raw)
    if split is None:
        print(f"  [skip] frontmatter 없음: {path.relative_to(ROOT)}")
        return None
    fm_str, body = split
    meta = yaml.safe_load(fm_str) or {}
    body = body.strip()
    if "term" not in meta:
        print(f"  [skip] term 없음: {path.relative_to(ROOT)}")
        return None
    parts = path.relative_to(NOTES).parts
    fm_links = [str(x) for x in (meta.get("links") or [])]
    wiki_links = V.WIKILINK_RE.findall(body)
    return {
        "term": str(meta["term"]),
        "aliases": [str(a) for a in (meta.get("aliases") or [])],
        "tags": meta.get("tags") or [],
        "links": fm_links + wiki_links,
        "created": str(meta.get("created", "")),
        "review": meta.get("review") or {},
        "year": parts[0] if parts else "?",
        "week": parts[1] if len(parts) > 1 else "?",
        "body": body,
        "path": str(path.relative_to(ROOT)),
    }


def collect():
    out = []
    for p in V.iter_note_paths(NOTES):
        n = parse_note(p)
        if n:
            out.append(n)
    return out


def daily_review_counts(log_path=REVIEW_LOG):
    """`.review_log.jsonl`(review.py가 append)을 {날짜(YYYY-MM-DD): 그날 복습 횟수}로 집계한다.

    파일이 없으면(아직 이 기능으로 복습을 한 번도 안 함) 빈 dict — 그래프 쪽 히트맵은 "기록 없음"을
    정상 상태로 처리한다(이 로그 도입 이전 복습 기록은 소급 복원 불가, A-4). 손상된 줄 하나가 빌드
    전체를 막지 않도록 줄 단위로 건너뛴다(우리가 직접 만드는 append-only 파일이라 평소엔 안 깨지지만,
    쓰는 도중 강제 종료 같은 예외 상황을 대비).
    """
    log_path = Path(log_path)
    if not log_path.exists():
        return {}
    counts = {}
    for i, line in enumerate(log_path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            print(f"  [경고] {log_path.name}:{i} 손상된 줄 — 건너뜀", file=sys.stderr)
            continue
        date = entry.get("date")
        if date:
            counts[date] = counts.get(date, 0) + 1
    return counts


def build_graph(notes):
    key = {}
    for n in notes:
        key[n["term"].lower()] = n["term"]
        for a in n["aliases"]:
            key[a.lower()] = n["term"]

    nodes, edges, broken = [], [], []
    seen_edge = set()
    backlinks = {n["term"]: [] for n in notes}  # 방향성: 나를 가리키는 노트

    for n in notes:
        for lk in n["links"]:
            target = key.get(lk.lower())
            if target is None:
                broken.append((n["term"], lk))
                continue
            if target == n["term"]:
                continue
            if n["term"] not in backlinks[target]:
                backlinks[target].append(n["term"])
            a, b = sorted([n["term"], target])
            if (a, b) not in seen_edge:
                seen_edge.add((a, b))
                edges.append({"source": a, "target": b})

    for n in notes:
        due = V.days_until_review(n["review"], today=TODAY)
        nodes.append({
            "id": n["term"],
            "tags": n["tags"],
            "tag": n["tags"][0] if n["tags"] else "untagged",
            "week": n["week"], "year": n["year"], "created": n["created"],
            "reps": n["review"].get("reps", 0),
            "ease": n["review"].get("ease", 2.5),
            "lapses": n["review"].get("lapses", 0),
            "due": due, "degree": 0,
            "backlinks": backlinks[n["term"]],
            "body": n["body"], "path": n["path"],
        })

    deg = {}
    for e in edges:
        deg[e["source"]] = deg.get(e["source"], 0) + 1
        deg[e["target"]] = deg.get(e["target"], 0) + 1
    for nd in nodes:
        nd["degree"] = deg.get(nd["id"], 0)

    isolated = [nd["id"] for nd in nodes if nd["degree"] == 0]

    # 연결 성분(클러스터) — union-find. 그래프 UI의 "군집 오오라"·군집 확대 클릭 기능이 소비한다.
    parent = {nd["id"]: nd["id"] for nd in nodes}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for e in edges:
        ra, rb = find(e["source"]), find(e["target"])
        if ra != rb:
            parent[ra] = rb
    comp_id = {}
    for nd in nodes:
        root = find(nd["id"])
        if root not in comp_id:
            comp_id[root] = len(comp_id)
        nd["component"] = comp_id[root]

    return nodes, edges, broken, isolated


def build_keyword_graph(notes):
    """Build a tag-note bipartite graph, excluding tags used by only one note
    and management/admin tags (date-log, retrospective, etc. -- not browsable concepts)."""
    admin = {t.casefold() for t in K.MANAGEMENT_TAGS}
    counts = {}
    for n in notes:
        for tag in {str(t).casefold() for t in (n.get("tags") or [])} - admin:
            counts[tag] = counts.get(tag, 0) + 1
    useful = {tag for tag, count in counts.items() if count >= 2}
    keyword_nodes = [{"id": "keyword:" + tag, "label": tag, "keyword": True,
                      "count": counts[tag], "degree": counts[tag], "tag": tag,
                      "tags": [tag], "backlinks": [], "body": "", "path": "",
                      "year": "", "week": "", "created": "", "reps": 0,
                      "ease": 2.5, "lapses": 0, "due": None}
                     for tag in sorted(useful)]
    keyword_links = []
    for n in notes:
        for tag in sorted({str(t).casefold() for t in (n.get("tags") or [])} & useful):
            keyword_links.append({"source": "keyword:" + tag, "target": n["term"]})
    return keyword_nodes, keyword_links


def render(nodes, edges, review_log=None, keyword_nodes=None, keyword_links=None):
    DIST.mkdir(exist_ok=True)
    if not VENDOR.exists():
        sys.exit(f"D3 번들 없음: {VENDOR}\n  vendor/d3.min.js 를 먼저 받아라.")
    d3src = VENDOR.read_text(encoding="utf-8")
    review_log = daily_review_counts() if review_log is None else review_log
    data = json.dumps({"nodes": nodes, "links": edges,
                       "keywordNodes": keyword_nodes or [], "keywordLinks": keyword_links or []}, ensure_ascii=False)
    # graph-2d.js reads window.MKD_DATA/MKD_REVIEW_LOG directly (no text-placeholder substitution)
    # so the exact same file also loads unmodified in the web app (M-Web WEB-004) -- only this
    # bootstrap line differs between "static build" and "live fetch" data sources.
    # No <script> tags here -- this is spliced into a template spot that's already inside one
    # (nesting <script> tags is invalid HTML and silently breaks the parser, A-6 lesson learned).
    bootstrap = (f'window.MKD_DATA={data};'
                 f'window.MKD_REVIEW_LOG={json.dumps(review_log, ensure_ascii=False)};\n')
    graph_js = bootstrap + GRAPH_2D_JS.read_text(encoding="utf-8")
    html = (HTML_TEMPLATE
            .replace("/*__D3__*/", d3src)
            .replace("__GRAPH_2D_JS__", graph_js)
            .replace("__GEN__", TODAY.isoformat()))
    out = DIST / "graph.html"
    out.write_text(html, encoding="utf-8")
    return out


# vendor/three.min.js 는 THREE 코어만 담고 THREE.Timer(examples/jsm/misc/Timer.js 애드온)가 없다.
# 3d-force-graph.min.js(1.80.0)는 `window.THREE`가 있으면 무조건 그걸 쓰고 없을 때만 자체 내장
# THREE로 대체하는데(코드: `Ak=window.THREE?window.THREE:{...내장 사본...}`), window.THREE가
# "있지만 불완전"한 이 조합에선 감지 로직이 속아 없는 Timer를 그대로 쓰려다 죽는다
# ("Ak.Timer is not a constructor" — 2026-08-10 실사용자 보고로 발견, M1부터 있던 벤더 조합 버그).
# 아래 계약(생성자 인자 없음, update()가 this를 반환해 .getDelta()로 체이닝)은 추측이 아니라
# vendor/3d-force-graph.min.js 의 실제 호출부(`new Ak.Timer`, `this.timer.update().getDelta()`)에서
# 그대로 추출했다(A-2 — API를 지어내지 않는다).
THREE_TIMER_POLYFILL = """
if (window.THREE && !window.THREE.Timer) {
  window.THREE.Timer = class Timer {
    constructor(){ this._prev = performance.now(); this._delta = 0; }
    update(){
      const now = performance.now();
      this._delta = (now - this._prev) / 1000;
      this._prev = now;
      return this;
    }
    getDelta(){ return this._delta; }
  };
}
"""


def render_3d(nodes, edges, review_log=None, keyword_nodes=None, keyword_links=None):
    DIST.mkdir(exist_ok=True)
    vd = ROOT / "vendor"
    parts = []
    for fn in ("three.min.js", "three-spritetext.min.js", "3d-force-graph.min.js"):
        fp = vd / fn
        if not fp.exists():
            sys.exit(f"3D 번들 없음: {fp}\n  vendor/{fn} 를 먼저 받아라.")
        src = fp.read_text(encoding="utf-8")
        parts.append("<script>" + src + "</script>")
        if fn == "three.min.js":
            parts.append("<script>" + THREE_TIMER_POLYFILL + "</script>")
    bundle = "\n".join(parts)
    review_log = daily_review_counts() if review_log is None else review_log
    data = json.dumps({"nodes": nodes, "links": edges,
                       "keywordNodes": keyword_nodes or [], "keywordLinks": keyword_links or []}, ensure_ascii=False)
    bootstrap = (f'window.MKD_DATA={data};'
                 f'window.MKD_REVIEW_LOG={json.dumps(review_log, ensure_ascii=False)};\n')
    graph_js = bootstrap + GRAPH_3D_JS.read_text(encoding="utf-8")
    html = (HTML_3D
            .replace("__FG3D_SCRIPT__", bundle)
            .replace("__GRAPH_3D_JS__", graph_js)
            .replace("__GEN__", TODAY.isoformat()))
    out = DIST / "graph-3d.html"
    out.write_text(html, encoding="utf-8")
    return out


def main():
    if not NOTES.exists():
        sys.exit(f"notes/ 없음: {NOTES}")
    notes = collect()
    if not notes:
        sys.exit("파싱된 노트 없음.")
    nodes, edges, broken, isolated = build_graph(notes)
    keyword_nodes, keyword_links = build_keyword_graph(notes)
    review_log = daily_review_counts()
    out = render(nodes, edges, review_log, keyword_nodes, keyword_links)
    out3d = render_3d(nodes, edges, review_log, keyword_nodes, keyword_links)
    print(f"\n빌드 완료 (단일 파일, 인터넷 불필요)")
    print(f"  2D → {out.relative_to(ROOT)}  ({out.stat().st_size//1024}KB)")
    print(f"  3D → {out3d.relative_to(ROOT)}  ({out3d.stat().st_size//1024}KB)")
    print(f"  노드 {len(nodes)} / 엣지 {len(edges)}")
    print(f"  keyword nodes {len(keyword_nodes)} / links {len(keyword_links)}")
    llm_node = next((n for n in keyword_nodes if n["id"] == "keyword:llm"), None)
    if llm_node:
        print(f"  llm keyword links {llm_node['count']}")
    overdue = [n['id'] for n in nodes if n['due'] is not None and n['due'] < 0]
    if overdue:
        print(f"  복습 연체 {len(overdue)}: {', '.join(overdue)}")
    if isolated:
        print(f"  [경고] 고립 노드 {len(isolated)}: {', '.join(isolated)}")
    if broken:
        print(f"  [경고] 깨진 링크 {len(broken)}:")
        for src, lk in broken:
            print(f"     {src} → '{lk}'")


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Keyword Vault</title>
<style>
  :root {
    --bg:#f7f7f4; --bg2:#efefea; --panel:#ffffff; --line:#e3e3dc;
    --ink:#2c2c2e; --muted:#8c8c86; --accent:#7c4ddb; --accent-dim:#c3aee8;
    --overdue:#cf3b30; --soon:#b8821a; --ok:#3f9142;
    --mono:ui-monospace,"SF Mono","Cascadia Code",Menlo,monospace;
  }
  *{box-sizing:border-box;}
  body{margin:0;background:var(--bg);color:var(--ink);
    font-family:-apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;
    overflow:hidden;}
  #app{display:grid;grid-template-columns:1fr 330px;height:100vh;}
  svg{width:100%;height:100vh;display:block;cursor:grab;background:
    radial-gradient(circle at 42% 38%, #ffffff 0%, var(--bg) 72%);}
  svg:active{cursor:grabbing;}
  .link{stroke:#cdcdc5;stroke-width:1.2px;transition:stroke .15s,opacity .15s;}
  .link.hot{stroke:var(--accent);stroke-width:1.8px;}
  .node circle{stroke:var(--bg);stroke-width:2px;cursor:pointer;
    transition:r .15s ease;}
  .node circle.hot{filter:drop-shadow(0 0 6px var(--accent));}
  .node text{font-size:11px;fill:var(--muted);pointer-events:none;
    font-family:var(--mono);transition:fill .15s;}
  .node text.hot{fill:var(--ink);}
  .node.dim{opacity:.2;}
  .link.dim{opacity:.12;}
  .aura{cursor:pointer;transition:fill-opacity .15s,stroke-opacity .15s;}
  .aura:hover{fill-opacity:.28 !important;}

  aside{background:var(--panel);border-left:1px solid var(--line);
    padding:18px 16px;overflow-y:auto;}
  .brand{display:flex;flex-wrap:wrap;align-items:center;gap:6px;
    font-family:var(--mono);font-size:13px;letter-spacing:.04em;color:var(--muted);}
  .brand b{color:var(--accent);}
  .brand a{color:var(--muted);text-decoration:none;font-size:11px;
    border:1px solid var(--line);padding:2px 8px;border-radius:6px;}
  .brand a:hover{border-color:var(--accent);color:var(--accent);}
  .stat{display:flex;gap:12px;margin:14px 0;font-size:12px;color:var(--muted);
    font-family:var(--mono);}
  .stat span b{color:var(--ink);}
  input[type=search]{width:100%;background:var(--bg2);border:1px solid var(--line);
    color:var(--ink);padding:9px 11px;border-radius:7px;font-size:13px;margin:6px 0 12px;}
  input[type=search]:focus{outline:none;border-color:var(--accent);}
  input::placeholder{color:var(--muted);}
  .chip{display:inline-block;font-family:var(--mono);font-size:11px;
    border:1px solid var(--line);color:var(--muted);padding:3px 9px;border-radius:20px;
    margin:0 5px 6px 0;cursor:pointer;transition:.12s;}
  .chip:hover{border-color:var(--muted);}
  .chip.on{border-color:var(--accent);color:var(--accent);background:#f1eafb;}
  hr{border:none;border-top:1px solid var(--line);margin:15px 0;}
  #detail h2{font-size:17px;margin:2px 0 4px;color:var(--ink);}
  #detail .meta{font-family:var(--mono);font-size:11px;color:var(--muted);margin-bottom:12px;}
  #detail .md{font-size:13px;line-height:1.65;color:#3d3d3f;}
  #detail .md h2{font-size:12px;color:var(--accent);margin:14px 0 4px;
    font-weight:600;text-transform:uppercase;letter-spacing:.05em;}
  #detail .md code{background:var(--bg2);padding:1px 5px;border-radius:4px;
    font-family:var(--mono);font-size:12px;color:var(--accent);}
  #detail .md a.wl{color:var(--accent);cursor:pointer;text-decoration:none;
    border-bottom:1px dashed var(--accent-dim);}
  #detail .md a.wl:hover{background:#f1eafb;}
  #detail .md ul{padding-left:18px;margin:4px 0;}
  .backlinks{margin-top:16px;}
  .backlinks .h{font-family:var(--mono);font-size:11px;color:var(--muted);
    text-transform:uppercase;letter-spacing:.05em;margin-bottom:6px;}
  .backlinks a{display:block;color:var(--accent);font-size:13px;cursor:pointer;
    padding:3px 0;border-bottom:1px solid var(--line);}
  .backlinks .none{color:var(--muted);font-size:12px;}
  #detail .empty{color:var(--muted);font-size:13px;line-height:1.6;}
  .legend{font-size:11px;color:var(--muted);line-height:1.9;font-family:var(--mono);}
  .dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:7px;
    vertical-align:middle;}
  .due-badge{font-family:var(--mono);font-size:11px;padding:2px 8px;border-radius:5px;}
  .freq-toggle{margin:0;background:none;border:1px solid var(--line);
    color:var(--muted);font-family:var(--mono);font-size:11px;padding:2px 8px;border-radius:6px;
    cursor:pointer;}
  .freq-toggle:hover{border-color:var(--accent);color:var(--accent);}
  .freq-overlay{position:fixed;inset:0;background:rgba(44,44,46,.45);display:none;
    align-items:center;justify-content:center;z-index:50;}
  .freq-overlay.show{display:flex;}
  .freq-panel{background:var(--panel);border-radius:12px;width:min(640px,92vw);
    max-height:82vh;overflow-y:auto;padding:20px 22px;box-shadow:0 12px 40px rgba(0,0,0,.25);}
  .freq-panel h3{margin:0 0 10px;font-size:11px;color:var(--muted);font-family:var(--mono);
    text-transform:uppercase;letter-spacing:.05em;}
  .freq-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;}
  .freq-head b{font-size:15px;}
  .freq-close{cursor:pointer;color:var(--muted);font-family:var(--mono);font-size:16px;
    border:none;background:none;line-height:1;}
  .freq-close:hover{color:var(--ink);}
  .freq-periods{margin-bottom:16px;}
  .cloud{line-height:2.1;margin-bottom:18px;min-height:32px;}
  .cloud span{display:inline-block;margin:0 8px;cursor:pointer;color:var(--accent);
    font-weight:600;transition:opacity .1s;vertical-align:middle;}
  .cloud span:hover{opacity:.6;text-decoration:underline;}
  .cloud .empty{font-size:12px;color:var(--muted);font-weight:400;}
  .heatmap{display:grid;grid-auto-flow:column;grid-template-rows:repeat(7,10px);gap:3px;margin-bottom:6px;}
  .heat-cell{width:10px;height:10px;border-radius:2px;background:var(--accent);opacity:.08;}
  .heat-cell.heat-1{opacity:.32;}
  .heat-cell.heat-2{opacity:.55;}
  .heat-cell.heat-3{opacity:.78;}
  .heat-cell.heat-4{opacity:1;}
  .heat-foot{font-size:11px;color:var(--muted);font-family:var(--mono);margin-bottom:20px;}
  .struggle-row{display:flex;justify-content:space-between;align-items:center;padding:7px 0;
    border-bottom:1px solid var(--line);cursor:pointer;}
  .struggle-row:last-child{border-bottom:none;}
  .struggle-row:hover .struggle-term{text-decoration:underline;color:var(--accent);}
  .struggle-term{font-size:13px;}
  .struggle-badge{font-family:var(--mono);font-size:11px;color:var(--overdue);white-space:nowrap;margin-left:10px;}
</style>
</head>
<body>
<div id="app">
  <svg id="graph"></svg>
  <aside>
    <div class="brand"><b>◈</b> Keyword Vault <button class="freq-toggle" id="freqToggle">빈도</button><button class="freq-toggle" id="graphModeToggle">키워드 중심</button><button class="freq-toggle" id="reviewToggle">복습</button><button class="freq-toggle" id="fitBtn">전체보기</button><button class="freq-toggle" id="settingsToggle">⚙ 설정</button><a href="graph-3d.html">3D ↗</a></div>
    <div class="stat">
      <span>노드 <b id="s-n">0</b></span>
      <span>연결 <b id="s-e">0</b></span>
      <span>연체 <b id="s-o" style="color:var(--overdue)">0</b></span>
    </div>
    <input type="search" id="q" placeholder="키워드 검색… (tag:x, ease<2 등)" autocomplete="off">
    <div id="tagfilters"></div>
    <hr>
    <div id="detail">
      <div class="empty">노드를 클릭하면 정의·연결·백링크가 표시된다.<br>
        본문의 <span style="color:var(--accent)">[[위키링크]]</span> 도 클릭 가능하다.</div>
    </div>
    <hr>
    <div class="legend">
      <div><span class="dot" style="background:var(--overdue)"></span>복습 연체</div>
      <div><span class="dot" style="background:var(--soon)"></span>3일 내 복습</div>
      <div><span class="dot" style="background:var(--ok)"></span>여유</div>
      <div style="margin-top:8px;color:#aaaaa3">생성 __GEN__ · 노드 크기 = 연결 수 · 단일 파일</div>
    </div>
  </aside>
</div>
<div class="freq-overlay" id="freqOverlay">
  <div class="freq-panel">
    <div class="freq-head"><b>빈도 시각화</b><button class="freq-close" id="freqClose">✕</button></div>
    <div class="freq-periods" id="freqPeriods"></div>
    <h3>태그</h3>
    <div class="cloud" id="cloudTags"></div>
    <h3>키워드 (연결 수 기준)</h3>
    <div class="cloud" id="cloudTerms"></div>
  </div>
</div>
<div class="freq-overlay" id="reviewOverlay">
  <div class="freq-panel">
    <div class="freq-head"><b>복습 히트맵</b><button class="freq-close" id="reviewClose">✕</button></div>
    <h3>최근 16주</h3>
    <div class="heatmap" id="heatGrid"></div>
    <div class="heat-foot">누적 <b id="heatTotal">0</b>회 · 이 기록은 <span style="font-family:var(--mono)">.review_log.jsonl</span> 도입 이후만 쌓인다</div>
    <h3>골칫거리 노트 (자꾸 틀리는 것)</h3>
    <div class="cloud" id="struggleList" style="line-height:normal;"></div>
  </div>
</div>
<div class="freq-overlay" id="settingsOverlay">
  <div class="freq-panel">
    <div class="freq-head"><b>⚙ 설정</b><button class="freq-close" id="settingsClose">×</button></div>
    <h3>시작 화면</h3>
    <select id="initialViewSelect" style="font-size:12px;font-family:var(--mono);">
      <option value="fit">전체보기</option>
      <option value="recent">최근 작업 노드</option>
    </select>
    <h3 style="margin-top:20px;">군집 간격</h3>
    <select id="clusterSpacingSelect" style="font-size:12px;font-family:var(--mono);">
      <option value="narrow">좁게</option>
      <option value="normal">보통</option>
      <option value="wide">넓게</option>
    </select>
    <h3 style="margin-top:20px;">고립 노드 <span id="isolatedCount"></span></h3>
    <div class="cloud" id="isolatedList" style="line-height:normal;"></div>
  </div>
</div>
<script>/*__D3__*/</script>
<script>
__GRAPH_2D_JS__
</script>
</body>
</html>"""


HTML_3D = r"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Keyword Vault · 3D</title>
<style>
  :root {
    --bg:#f7f7f4; --bg2:#efefea; --panel:#ffffff; --line:#e3e3dc;
    --ink:#2c2c2e; --muted:#8c8c86; --accent:#7c4ddb; --accent-dim:#c3aee8;
    --overdue:#cf3b30; --soon:#b8821a; --ok:#3f9142;
    --mono:ui-monospace,"SF Mono","Cascadia Code",Menlo,monospace;
  }
  *{box-sizing:border-box;}
  body{margin:0;background:var(--bg);color:var(--ink);
    font-family:-apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;overflow:hidden;}
  #app{display:grid;grid-template-columns:1fr 330px;height:100vh;}
  #graph{width:100%;height:100vh;}
  aside{background:var(--panel);border-left:1px solid var(--line);padding:18px 16px;overflow-y:auto;}
  .brand{display:flex;flex-wrap:wrap;align-items:center;gap:6px;
    font-family:var(--mono);font-size:13px;letter-spacing:.04em;color:var(--muted);}
  .brand b{color:var(--accent);}
  .brand a{color:var(--muted);text-decoration:none;font-size:11px;
    border:1px solid var(--line);padding:2px 8px;border-radius:6px;}
  .brand a:hover{border-color:var(--accent);color:var(--accent);}
  .stat{display:flex;gap:12px;margin:14px 0;font-size:12px;color:var(--muted);font-family:var(--mono);}
  .stat span b{color:var(--ink);}
  input[type=search]{width:100%;background:var(--bg2);border:1px solid var(--line);
    color:var(--ink);padding:9px 11px;border-radius:7px;font-size:13px;margin:6px 0 12px;}
  input[type=search]:focus{outline:none;border-color:var(--accent);}
  input::placeholder{color:var(--muted);}
  .chip{display:inline-block;font-family:var(--mono);font-size:11px;
    border:1px solid var(--line);color:var(--muted);padding:3px 9px;border-radius:20px;
    margin:0 5px 6px 0;cursor:pointer;transition:.12s;}
  .chip:hover{border-color:var(--muted);}
  .chip.on{border-color:var(--accent);color:var(--accent);background:#f1eafb;}
  .hint{font-size:11px;color:var(--muted);line-height:1.7;margin:2px 0 4px;}
  hr{border:none;border-top:1px solid var(--line);margin:15px 0;}
  #detail h2{font-size:17px;margin:2px 0 4px;color:var(--ink);}
  #detail .meta{font-family:var(--mono);font-size:11px;color:var(--muted);margin-bottom:12px;}
  #detail .md{font-size:13px;line-height:1.65;color:#3d3d3f;}
  #detail .md h2{font-size:12px;color:var(--accent);margin:14px 0 4px;
    font-weight:600;text-transform:uppercase;letter-spacing:.05em;}
  #detail .md code{background:var(--bg2);padding:1px 5px;border-radius:4px;
    font-family:var(--mono);font-size:12px;color:var(--accent);}
  #detail .md a.wl{color:var(--accent);cursor:pointer;text-decoration:none;
    border-bottom:1px dashed var(--accent-dim);}
  #detail .md a.wl:hover{background:#f1eafb;}
  #detail .md ul{padding-left:18px;margin:4px 0;}
  .backlinks{margin-top:16px;}
  .backlinks .h{font-family:var(--mono);font-size:11px;color:var(--muted);
    text-transform:uppercase;letter-spacing:.05em;margin-bottom:6px;}
  .backlinks a{display:block;color:var(--accent);font-size:13px;cursor:pointer;
    padding:3px 0;border-bottom:1px solid var(--line);}
  .backlinks .none{color:var(--muted);font-size:12px;}
  #detail .empty{color:var(--muted);font-size:13px;line-height:1.6;}
  .legend{font-size:11px;color:var(--muted);line-height:1.9;font-family:var(--mono);margin-top:14px;}
  .dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:7px;vertical-align:middle;}
  .due-badge{font-family:var(--mono);font-size:11px;padding:2px 8px;border-radius:5px;}
  .freq-toggle{margin:0;background:none;border:1px solid var(--line);
    color:var(--muted);font-family:var(--mono);font-size:11px;padding:2px 8px;border-radius:6px;
    cursor:pointer;}
  .freq-toggle:hover{border-color:var(--accent);color:var(--accent);}
  .freq-overlay{position:fixed;inset:0;background:rgba(44,44,46,.45);display:none;
    align-items:center;justify-content:center;z-index:50;}
  .freq-overlay.show{display:flex;}
  .freq-panel{background:var(--panel);border-radius:12px;width:min(640px,92vw);
    max-height:82vh;overflow-y:auto;padding:20px 22px;box-shadow:0 12px 40px rgba(0,0,0,.25);}
  .freq-panel h3{margin:0 0 10px;font-size:11px;color:var(--muted);font-family:var(--mono);
    text-transform:uppercase;letter-spacing:.05em;}
  .freq-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;}
  .freq-head b{font-size:15px;}
  .freq-close{cursor:pointer;color:var(--muted);font-family:var(--mono);font-size:16px;
    border:none;background:none;line-height:1;}
  .freq-close:hover{color:var(--ink);}
  .freq-periods{margin-bottom:16px;}
  .cloud{line-height:2.1;margin-bottom:18px;min-height:32px;}
  .cloud span{display:inline-block;margin:0 8px;cursor:pointer;color:var(--accent);
    font-weight:600;transition:opacity .1s;vertical-align:middle;}
  .cloud span:hover{opacity:.6;text-decoration:underline;}
  .cloud .empty{font-size:12px;color:var(--muted);font-weight:400;}
  .heatmap{display:grid;grid-auto-flow:column;grid-template-rows:repeat(7,10px);gap:3px;margin-bottom:6px;}
  .heat-cell{width:10px;height:10px;border-radius:2px;background:var(--accent);opacity:.08;}
  .heat-cell.heat-1{opacity:.32;}
  .heat-cell.heat-2{opacity:.55;}
  .heat-cell.heat-3{opacity:.78;}
  .heat-cell.heat-4{opacity:1;}
  .heat-foot{font-size:11px;color:var(--muted);font-family:var(--mono);margin-bottom:20px;}
  .struggle-row{display:flex;justify-content:space-between;align-items:center;padding:7px 0;
    border-bottom:1px solid var(--line);cursor:pointer;}
  .struggle-row:last-child{border-bottom:none;}
  .struggle-row:hover .struggle-term{text-decoration:underline;color:var(--accent);}
  .struggle-term{font-size:13px;}
  .struggle-badge{font-family:var(--mono);font-size:11px;color:var(--overdue);white-space:nowrap;margin-left:10px;}
</style>
</head>
<body>
<div id="app">
  <div id="graph"></div>
  <aside>
    <div class="brand"><b>◈</b> Keyword Vault · 3D <button class="freq-toggle" id="freqToggle">빈도</button><button class="freq-toggle" id="graphModeToggle">키워드 중심</button><button class="freq-toggle" id="reviewToggle">복습</button><button class="freq-toggle" id="fitBtn">전체보기</button><button class="freq-toggle" id="settingsToggle">⚙ 설정</button><a href="graph.html">2D ↗</a></div>
    <div class="stat">
      <span>노드 <b id="s-n">0</b></span>
      <span>연결 <b id="s-e">0</b></span>
      <span>연체 <b id="s-o" style="color:var(--overdue)">0</b></span>
    </div>
    <input type="search" id="q" placeholder="키워드 검색… (tag:x, ease<2 등)" autocomplete="off">
    <div id="tagfilters"></div>
    <div class="hint">드래그 회전 · 스크롤 줌 · 우클릭드래그 이동 · 노드 클릭 포커스</div>
    <hr>
    <div id="detail">
      <div class="empty">노드를 클릭하면 정의·연결·백링크가 표시된다.<br>
        본문의 <span style="color:var(--accent)">[[위키링크]]</span> 도 클릭 가능하다.</div>
    </div>
    <hr>
    <div class="legend">
      <div>노드 색 = 태그(클러스터) · 크기 = 연결 수</div>
      <div style="margin-top:6px">복습 상태는 클릭 시 우측 배지로 표시:</div>
      <div><span class="dot" style="background:var(--overdue)"></span>연체
        <span class="dot" style="background:var(--soon);margin-left:10px"></span>3일 내
        <span class="dot" style="background:var(--ok);margin-left:10px"></span>여유</div>
      <div style="margin-top:8px;color:#aaaaa3">생성 __GEN__</div>
    </div>
  </aside>
</div>
<div class="freq-overlay" id="freqOverlay">
  <div class="freq-panel">
    <div class="freq-head"><b>빈도 시각화</b><button class="freq-close" id="freqClose">✕</button></div>
    <div class="freq-periods" id="freqPeriods"></div>
    <h3>태그</h3>
    <div class="cloud" id="cloudTags"></div>
    <h3>키워드 (연결 수 기준)</h3>
    <div class="cloud" id="cloudTerms"></div>
  </div>
</div>
<div class="freq-overlay" id="reviewOverlay">
  <div class="freq-panel">
    <div class="freq-head"><b>복습 히트맵</b><button class="freq-close" id="reviewClose">✕</button></div>
    <h3>최근 16주</h3>
    <div class="heatmap" id="heatGrid"></div>
    <div class="heat-foot">누적 <b id="heatTotal">0</b>회 · 이 기록은 <span style="font-family:var(--mono)">.review_log.jsonl</span> 도입 이후만 쌓인다</div>
    <h3>골칫거리 노트 (자꾸 틀리는 것)</h3>
    <div class="cloud" id="struggleList" style="line-height:normal;"></div>
  </div>
</div>
<div class="freq-overlay" id="settingsOverlay">
  <div class="freq-panel">
    <div class="freq-head"><b>⚙ 설정</b><button class="freq-close" id="settingsClose">×</button></div>
    <h3>시작 화면</h3>
    <select id="initialViewSelect" style="font-size:12px;font-family:var(--mono);">
      <option value="fit">전체보기</option>
      <option value="recent">최근 작업 노드</option>
    </select>
    <h3 style="margin-top:20px;">군집 간격</h3>
    <select id="clusterSpacingSelect" style="font-size:12px;font-family:var(--mono);">
      <option value="narrow">좁게</option>
      <option value="normal">보통</option>
      <option value="wide">넓게</option>
    </select>
    <h3 style="margin-top:20px;">고립 노드 <span id="isolatedCount"></span></h3>
    <div class="cloud" id="isolatedList" style="line-height:normal;"></div>
  </div>
</div>
__FG3D_SCRIPT__
<script>
__GRAPH_3D_JS__
</script>
</body>
</html>"""

if __name__ == "__main__":
    main()
