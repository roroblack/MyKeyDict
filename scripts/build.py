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
    html = (HTML_TEMPLATE
            .replace("/*__D3__*/", d3src)
            .replace("__DATA__", data)
            .replace("<!--MODE_2D-->", MODE_2D_SCRIPT)
            .replace("__REVIEW_LOG__", json.dumps(review_log, ensure_ascii=False))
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
    html = (HTML_3D
            .replace("__FG3D_SCRIPT__", bundle)
            .replace("__DATA__", data)
            .replace("<!--MODE_3D-->", MODE_3D_SCRIPT)
            .replace("__REVIEW_LOG__", json.dumps(review_log, ensure_ascii=False))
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


MODE_2D_SCRIPT = r"""
let graphMode="notes";
function showKeyword(k){
  const ids=DATA.keywordLinks.filter(l=>(l.source.id||l.source)===k.id).map(l=>l.target.id||l.target);
  document.getElementById("detail").innerHTML=`<h2>${esc(k.label)}</h2><div class="meta">키워드 · 노트 ${ids.length}개</div>`+ids.map(id=>`<div class="backlinks"><a onclick="goNode('${id.replace(/'/g,"\\'")}')">${esc(id)}</a></div>`).join("");
  const nb=new Set(ids); node.classed("dim",n=>n.id!==k.id&&!nb.has(n.id)); node.select("text").classed("hot",n=>n.id===k.id||nb.has(n.id));
}
function toggleGraphMode(){
  graphMode=graphMode==="notes"?"keywords":"notes"; const ls=graphMode==="notes"?DATA.links:DATA.keywordLinks;
  let ns;
  if(graphMode==="notes"){ ns=DATA.nodes; }
  else{
    const linkedNoteIds=new Set(DATA.keywordLinks.map(l=>l.target.id||l.target));
    ns=DATA.keywordNodes.concat(DATA.nodes.filter(n=>linkedNoteIds.has(n.id)));
  }
  sim.stop(); sim.nodes(ns); sim.force("link",d3.forceLink(ls).id(d=>d.id).distance(d=>24+labelSpan(d.source)+labelSpan(d.target)).strength(.4));
  link=link.data(ls).join("line").attr("class","link"); node=node.data(ns).join("g").attr("class","node"); node.selectAll("*").remove();
  const kwSel=node.filter(d=>d.keyword), noteSel=node.filter(d=>!d.keyword);
  kwSel.append("rect").attr("x",d=>-(8+d.count)).attr("y",d=>-(8+d.count)).attr("width",d=>16+d.count*2).attr("height",d=>16+d.count*2).attr("fill","#9c755f").on("click",(e,d)=>{showKeyword(d);e.stopPropagation();});
  kwSel.append("text").attr("x",d=>12+d.count).attr("dy",4).text(d=>d.label);
  noteSel.append("circle").attr("r",d=>6+d.degree*2).attr("fill",d=>palette(d.tag)).attr("stroke",dueColor).attr("stroke-width",2.5).attr("stroke-dasharray",d=>d.degree===0?"3,2":null).on("click",(e,d)=>{select(d);e.stopPropagation();});
  noteSel.append("text").attr("x",d=>9+d.degree*2).attr("dy",4).text(d=>truncLabel(d.id));
  sim.alpha(1).restart(); document.getElementById("graphModeToggle").textContent=graphMode==="notes"?"키워드 중심":"노트 중심";
  document.getElementById("s-n").textContent=ns.length; document.getElementById("s-e").textContent=ls.length;
  auraLayer.style("display",graphMode==="notes"?null:"none");  // 군집은 노트 그래프 개념 — 키워드 모드에선 숨김
}
document.getElementById("graphModeToggle").onclick=toggleGraphMode;
"""
MODE_3D_SCRIPT = r"""
let graphMode="notes";
function showKeyword(k){const ids=DATA.keywordLinks.filter(l=>(l.source.id||l.source)===k.id).map(l=>l.target.id||l.target);document.getElementById("detail").innerHTML=`<h2>${esc(k.label)}</h2><div class="meta">키워드 · 노트 ${ids.length}개</div>`+ids.map(id=>`<div class="backlinks"><a onclick="goNode('${id.replace(/'/g,"\\'")}')">${esc(id)}</a></div>`).join("");}
function toggleGraphMode(){
  graphMode=graphMode==="notes"?"keywords":"notes";
  const ls=graphMode==="notes"?DATA.links:DATA.keywordLinks;
  let ns;
  if(graphMode==="notes"){ ns=DATA.nodes; }
  else{
    const linkedNoteIds=new Set(DATA.keywordLinks.map(l=>l.target.id||l.target));
    ns=DATA.keywordNodes.concat(DATA.nodes.filter(n=>linkedNoteIds.has(n.id)));
  }
  Graph.graphData({nodes:ns,links:ls}).onNodeClick(n=>n.keyword?showKeyword(n):(showDetail(n),focusNode(n)));
  document.getElementById("graphModeToggle").textContent=graphMode==="notes"?"키워드 중심":"노트 중심";
  document.getElementById("s-n").textContent=ns.length;document.getElementById("s-e").textContent=ls.length;
  updateClusterAuraVisibility();
}
document.getElementById("graphModeToggle").onclick=toggleGraphMode;
"""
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
const DATA = __DATA__;
const REVIEW_LOG = __REVIEW_LOG__;  // {"YYYY-MM-DD": 그날 복습 횟수, ...} — .review_log.jsonl 집계(build.py)
const W = Math.max(200, window.innerWidth - 330), H = Math.max(200, window.innerHeight);
const byId = {}; DATA.nodes.forEach(n=>byId[n.id]=n);
const palette = d3.scaleOrdinal(d3.schemeTableau10);
function css(v){return getComputedStyle(document.documentElement).getPropertyValue(v).trim();}
function dueColor(d){
  if(d.due===null) return "#b3b3ac";
  if(d.due<0) return css("--overdue");
  if(d.due<=3) return css("--soon");
  return css("--ok");
}
const svg=d3.select("#graph").attr("viewBox",[0,0,W,H]);
const g=svg.append("g");
const auraLayer=g.append("g").attr("class","auras");  // link/node보다 먼저 append → 항상 뒤에 그려짐
// 최소 줌 0.3은 노드가 늘면서 실제 레이아웃 스케일(수천 단위)보다 훨씬 작아서 아무리 축소해도
// 전체가 안 보이는 문제가 있었다(2026-08-11 사용자 실사용 보고로 발견). 넉넉하게 낮춘다 +
// "전체보기" 버튼(fitToView)이 실제 노드 좌표로 정확히 맞춰준다.
const zoomBehavior=d3.zoom().scaleExtent([0.05,4]).on("zoom",e=>g.attr("transform",e.transform));
svg.call(zoomBehavior);
function truncLabel(s){ return s.length>14 ? s.slice(0,14)+"…" : s; }
// 연결된 두 노드 사이 거리는 라벨 길이에 비례해야 한다 — 고정 거리(130)를 쓰면 라벨이 긴 노드끼리
// 연결됐을 때 텍스트가 서로 겹친다(2026-08-13 사용자 실사용 지적: "연결 안 된 노드 사이만 멀어지고
// 정작 연결된 노드 사이는 그대로라 긴 이름이 안 보임"). 노드 반지름(6+degree*2)만큼의 여백 뒤에
// 라벨(최대 14자, 문자당 약 9px로 실측 — 이전 겹침 계산에서 쓴 값과 동일)이 붙으므로, 두 노드의
// "반지름+라벨" 길이를 합쳐 링크 거리로 쓴다.
function labelSpan(n){ const label=n.keyword?n.label:n.id; return 6+(n.degree||0)*2+Math.min(label.length,14)*9+14; }
// 서로 다른 군집(연결 성분) 사이 거리는 charge(전역 반발력) 크기에 비례한다 — 실측(2026-08-13,
// 73노드/263엣지 실 볼트, fresh 시뮬레이션 400틱): charge -250→군집간 최소거리 294px,
// -350→673px, -520(기존 기본값)→745px, -700→1042px. 라벨 겹침(link.distance가 담당)에는
// 영향이 없었다(모든 값에서 연결쌍 겹침 0/263). 사용자가 "다른 군집 사이 거리가 너무 멀다"고
// 지적(2026-08-13)해서 기본값을 -520→-350으로 낮추고, "군집 간격" 옵션으로 사용자가 직접
// 조절 가능하게 한다(좁게 -250 / 보통 -350 / 넓게 -520).
const CLUSTER_SPACING_KEY="mkd_cluster_spacing";
const CLUSTER_SPACING_CHARGE={narrow:-250,normal:-350,wide:-520};
function currentClusterCharge(){ return CLUSTER_SPACING_CHARGE[localStorage.getItem(CLUSTER_SPACING_KEY)] || CLUSTER_SPACING_CHARGE.normal; }
let sim=d3.forceSimulation(DATA.nodes)
  .force("link",d3.forceLink(DATA.links).id(d=>d.id).distance(d=>24+labelSpan(d.source)+labelSpan(d.target)).strength(.4))
  .force("charge",d3.forceManyBody().strength(currentClusterCharge()))
  .force("center",d3.forceCenter(W/2,H/2))
  .force("collide",d3.forceCollide(d=>26+d.degree*2.4));
let link=g.append("g").selectAll("line").data(DATA.links).join("line").attr("class","link");
let node=g.append("g").selectAll("g").data(DATA.nodes).join("g").attr("class","node")
  .call(d3.drag()
    .on("start",(e,d)=>{if(!e.active)sim.alphaTarget(.3).restart();d.fx=d.x;d.fy=d.y;})
    .on("drag",(e,d)=>{d.fx=e.x;d.fy=e.y;})
    .on("end",(e,d)=>{if(!e.active)sim.alphaTarget(0);d.fx=null;d.fy=null;}));
node.append("circle").attr("r",d=>6+d.degree*2)
  .attr("fill",d=>palette(d.tag)).attr("stroke",dueColor).attr("stroke-width",2.5)
  .attr("stroke-dasharray",d=>d.degree===0?"3,2":null)  // 고립 노드(어느 군집에도 안 속함) 시각 구분
  .on("click",(e,d)=>{select(d);e.stopPropagation();});
node.append("text").attr("x",d=>9+d.degree*2).attr("dy",4).text(d=>truncLabel(d.id));
node.append("title").text(d=>d.id);

// 노드 군집(연결 성분) "오오라" — 사용자 요청(2026-08-13): 축소된 상태에서 군집 전체가 화면에
// 들어와 있으면 클릭해서 그 군집만 확대해서 보고 특징(주요 태그·기간)을 보고 싶다는 요청.
// 고립 노드(성분 크기 1)는 오오라 없음 — 원 자체가 이미 그 노드를 표시하므로 중복.
const auraColor=d3.scaleOrdinal(d3.schemePastel2);
function auraPath(pts){
  if(pts.length>=3){
    const hull=d3.polygonHull(pts);
    if(!hull) return null;
    const c=d3.polygonCentroid(hull);
    const padded=hull.map(([x,y])=>{const dx=x-c[0],dy=y-c[1],len=Math.hypot(dx,dy)||1;return [x+dx/len*26,y+dy/len*26];});
    return "M"+padded.map(p=>p.join(",")).join("L")+"Z";
  }
  if(pts.length===2){
    const [a,b]=pts, dx=b[0]-a[0], dy=b[1]-a[1], len=Math.hypot(dx,dy)||1;
    const nx=-dy/len*26, ny=dx/len*26;
    return `M${a[0]+nx},${a[1]+ny}L${b[0]+nx},${b[1]+ny}A26,26 0 0 1 ${b[0]-nx},${b[1]-ny}L${a[0]-nx},${a[1]-ny}A26,26 0 0 1 ${a[0]+nx},${a[1]+ny}Z`;
  }
  return null;
}
function fitCluster(ns){
  const xs=ns.map(n=>n.x), ys=ns.map(n=>n.y);
  const x0=Math.min(...xs), x1=Math.max(...xs), y0=Math.min(...ys), y1=Math.max(...ys);
  const pad=70;
  const w=Math.max(1,x1-x0+pad*2), h=Math.max(1,y1-y0+pad*2);
  const scale=Math.max(0.05,Math.min(W/w,H/h,4));
  const tx=W/2-scale*(x0+x1)/2, ty=H/2-scale*(y0+y1)/2;
  svg.call(zoomBehavior.transform, d3.zoomIdentity.translate(tx,ty).scale(scale));
}
function showClusterInfo(ns){
  const tagCounts={};
  ns.forEach(n=>{(n.tags||[]).forEach(t=>{tagCounts[t]=(tagCounts[t]||0)+1;});});
  const topTags=Object.entries(tagCounts).sort((a,b)=>b[1]-a[1]).slice(0,5).map(([t,c])=>`${esc(t)}(${c})`).join(", ")||"-";
  const dates=ns.map(n=>n.created).filter(Boolean).sort();
  const dateRange=dates.length?`${dates[0]} ~ ${dates[dates.length-1]}`:"-";
  document.getElementById("detail").innerHTML=`<h2>노드 군집 (${ns.length}개)</h2><div class="meta">주요 태그: ${topTags}<br>기간: ${dateRange}</div>`+ns.map(n=>`<div class="backlinks"><a onclick="goNode('${n.id.replace(/'/g,"\\'")}')">${esc(n.id)}</a></div>`).join("");
}
function onAuraClick(ns){
  const t=d3.zoomTransform(svg.node());
  const xs=ns.map(n=>n.x), ys=ns.map(n=>n.y);
  const x0=Math.min(...xs), x1=Math.max(...xs), y0=Math.min(...ys), y1=Math.max(...ys);
  const sx0=t.applyX(x0), sx1=t.applyX(x1), sy0=t.applyY(y0), sy1=t.applyY(y1);
  const alreadyFits=sx0>=-40 && sx1<=W+40 && sy0>=-40 && sy1<=H+40;
  if(alreadyFits) fitCluster(ns);
  showClusterInfo(ns);
}
const componentGroups=d3.groups(DATA.nodes, n=>n.component).filter(d=>d[1].length>=2);
let aura=auraLayer.selectAll("path").data(componentGroups, d=>d[0]).join("path")
  .attr("class","aura")
  .attr("fill",d=>auraColor(d[0])).attr("fill-opacity",.16)
  .attr("stroke",d=>auraColor(d[0])).attr("stroke-opacity",.35).attr("stroke-width",1.5)
  .on("click",(e,d)=>{onAuraClick(d[1]);e.stopPropagation();});

sim.on("tick",()=>{
  link.attr("x1",d=>d.source.x).attr("y1",d=>d.source.y)
      .attr("x2",d=>d.target.x).attr("y2",d=>d.target.y);
  node.attr("transform",d=>`translate(${d.x},${d.y})`);
  aura.attr("d",d=>auraPath(d[1].map(n=>[n.x,n.y])));
});
document.getElementById("s-n").textContent=DATA.nodes.length;
document.getElementById("s-e").textContent=DATA.links.length;
document.getElementById("s-o").textContent=DATA.nodes.filter(n=>n.due!==null&&n.due<0).length;

// "전체보기" — 현재 노드 좌표(시뮬레이션이 이미 배치한 실제 위치)로 정확히 맞춰서 한 번에 전부 보여준다.
function fitToView(){
  const xs=DATA.nodes.map(n=>n.x), ys=DATA.nodes.map(n=>n.y);
  const x0=Math.min(...xs), x1=Math.max(...xs), y0=Math.min(...ys), y1=Math.max(...ys);
  const pad=60;
  const w=Math.max(1,x1-x0+pad*2), h=Math.max(1,y1-y0+pad*2);
  const scale=Math.max(0.02,Math.min(W/w,H/h,4));
  const tx=W/2-scale*(x0+x1)/2, ty=H/2-scale*(y0+y1)/2;
  svg.call(zoomBehavior.transform, d3.zoomIdentity.translate(tx,ty).scale(scale));
}
document.getElementById("fitBtn").onclick=fitToView;

// 시작 화면 옵션(사용자 요청, 2026-08-13) — localStorage에 저장해 다음 방문에도 유지.
// "최근 작업 노드"는 note.created(frontmatter 생성일) 최댓값 노드를 확대해서 보여준다.
const INITIAL_VIEW_KEY="mkd_initial_view";
const initialViewSelect=document.getElementById("initialViewSelect");
initialViewSelect.value=localStorage.getItem(INITIAL_VIEW_KEY)||"fit";
initialViewSelect.onchange=()=>{localStorage.setItem(INITIAL_VIEW_KEY,initialViewSelect.value);applyInitialView();};
const clusterSpacingSelect=document.getElementById("clusterSpacingSelect");
clusterSpacingSelect.value=localStorage.getItem(CLUSTER_SPACING_KEY)||"normal";
clusterSpacingSelect.onchange=()=>{
  localStorage.setItem(CLUSTER_SPACING_KEY,clusterSpacingSelect.value);
  sim.force("charge",d3.forceManyBody().strength(currentClusterCharge()));
  sim.alpha(1).restart();
};
function applyInitialView(){
  const mode=localStorage.getItem(INITIAL_VIEW_KEY)||"fit";
  if(mode==="recent"){
    const withDate=DATA.nodes.filter(n=>n.created);
    if(withDate.length){
      const recent=withDate.reduce((a,b)=>a.created>b.created?a:b);
      const scale=1.4;
      const tx=W/2-scale*recent.x, ty=H/2-scale*recent.y;
      svg.call(zoomBehavior.transform, d3.zoomIdentity.translate(tx,ty).scale(scale));
      return;
    }
  }
  fitToView();
}
// 물리 레이아웃이 자연스럽게 안정(alpha<alphaMin)된 첫 시점에만 적용 — 이후 드래그로 인한
// 재가열·재안정 때는(namespaced 리스너를 스스로 해제해) 사용자가 옮긴 화면을 되돌리지 않는다.
sim.on("end.initial",()=>{applyInitialView();sim.on("end.initial",null);});

const tags=[...new Set(DATA.nodes.map(n=>n.tag))].sort();
const tf=document.getElementById("tagfilters");
let activeTags=new Set();
const tagChipEls={};
function toggleTag(t){
  activeTags.has(t)?activeTags.delete(t):activeTags.add(t);
  if(tagChipEls[t]) tagChipEls[t].classList.toggle("on");
  applyFilter();
}
tags.forEach(t=>{
  const c=document.createElement("span");c.className="chip";c.textContent=t;
  c.onclick=()=>toggleTag(t);
  tf.appendChild(c);
  tagChipEls[t]=c;
});
function matchesQuery(n,query){
  return query.split(/\s+/).filter(Boolean).every(token=>{
    const tagMatch=token.match(/^tag:(.+)$/i);
    if(tagMatch){
      const value=tagMatch[1].toLowerCase();
      return String(n.tag).toLowerCase()===value||
        (Array.isArray(n.tags)&&n.tags.some(t=>String(t).toLowerCase()===value));
    }
    const numberMatch=token.match(/^(due|ease|lapses|reps|degree)(>=|<=|>|<)(.+)$/i);
    if(numberMatch){
      const value=Number(numberMatch[3]);
      if(!Number.isFinite(value)) return true;
      const field=numberMatch[1].toLowerCase(), op=numberMatch[2], raw=n[field];
      if(raw===null||raw===undefined) return true;  // due 등은 null일 수 있다 — Number(null)===0이라 그냥 두면 0으로 잘못 걸림
      const actual=Number(raw);
      if(!Number.isFinite(actual)) return true;
      if(op===">") return actual>value;
      if(op==="<") return actual<value;
      if(op===">=") return actual>=value;
      return actual<=value;
    }
    return n.id.toLowerCase().includes(token.toLowerCase());
  });
}
function passNode(n){
  const query=document.getElementById("q").value.trim();
  const tagHit=activeTags.size===0||activeTags.has(n.tag);
  return tagHit&&(!query||matchesQuery(n,query));
}
function applyFilter(){ node.classed("dim",d=>!passNode(d)); }
document.getElementById("q").addEventListener("input",applyFilter);

const adj={};
DATA.links.forEach(l=>{
  const s=l.source.id||l.source,t=l.target.id||l.target;
  (adj[s]=adj[s]||new Set()).add(t);(adj[t]=adj[t]||new Set()).add(s);
});
function select(d){showDetail(d);highlight(d);}
function highlight(d){
  const nb=adj[d.id]||new Set();
  node.classed("dim",n=>n.id!==d.id&&!nb.has(n.id));
  node.select("circle").classed("hot",n=>n.id===d.id);
  node.select("text").classed("hot",n=>n.id===d.id||nb.has(n.id));
  link.classed("dim",l=>!(l.source.id===d.id||l.target.id===d.id))
      .classed("hot",l=>l.source.id===d.id||l.target.id===d.id);
}
svg.on("click",()=>{
  node.classed("dim",false);node.select("circle").classed("hot",false);
  node.select("text").classed("hot",false);link.classed("dim",false).classed("hot",false);
  applyFilter();
});
window.goNode=function(term){const d=byId[term];if(d)select(d);};

function esc(s){return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");}
function inline(s){
  return esc(s)
    .replace(/\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/g,(m,t,a)=>
      byId[t]?`<a class="wl" onclick="goNode('${t.replace(/'/g,"\\'")}')">${esc(a||t)}</a>`:esc(a||t))
    .replace(/`([^`]+)`/g,"<code>$1</code>");
}
function mdToHtml(md){
  return md.split("\n").map(line=>{
    if(line.startsWith("## ")) return "<h2>"+esc(line.slice(3))+"</h2>";
    if(line.startsWith("- ")) return "<li>"+inline(line.slice(2))+"</li>";
    if(line.trim()==="") return "";
    return "<p>"+inline(line)+"</p>";
  }).join("").replace(/(<li>.*?<\/li>)+/g,m=>"<ul>"+m+"</ul>");
}
function showDetail(d){
  let badge;
  if(d.due===null) badge=`<span class="due-badge" style="background:#ededea;color:#8c8c86">복습 미설정</span>`;
  else if(d.due<0) badge=`<span class="due-badge" style="background:#fbe6e4;color:var(--overdue)">${-d.due}일 연체</span>`;
  else if(d.due===0) badge=`<span class="due-badge" style="background:#f7eed8;color:var(--soon)">오늘 복습</span>`;
  else badge=`<span class="due-badge" style="background:#e6f3e7;color:var(--ok)">${d.due}일 후</span>`;
  const bl=d.backlinks.length
    ? d.backlinks.map(t=>`<a onclick="goNode('${t.replace(/'/g,"\\'")}')">← ${esc(t)}</a>`).join("")
    : `<div class="none">없음</div>`;
  document.getElementById("detail").innerHTML=
    `<h2>${esc(d.id)}</h2>
     <div class="meta">${d.year}/${d.week} · 연결 ${d.degree} · 복습 ${d.reps}회 · ${badge}</div>
     <div class="md">${mdToHtml(d.body)}</div>
     <div class="backlinks"><div class="h">백링크 (나를 참조)</div>${bl}</div>`;
}

/* ── M3: 빈도 시각화(G3) — 외부 워드클라우드 라이브러리 없이 flex-wrap + font-size 로 구현.
   기간별 집계는 브라우저에서 그때그때 계산한다(plan_M3 D-M3-1). 태그는 1차 태그(n.tag)만 센다
   (D-M3-2 — 기존 사이드바 필터 칩과 같은 의미로 맞춤). 키워드 "빈도"는 degree(연결 수)를 대용으로
   쓴다(D-M3-3 — 노드ID=term 유일이라 문자 그대로의 반복 횟수는 항상 1). */
function periodsFromData(){
  const years=new Set(), months=new Set(), weeks=new Set();
  DATA.nodes.forEach(n=>{
    if(n.year) years.add(n.year);
    if(n.created && n.created.length>=7) months.add(n.created.slice(0,7));
    if(n.year && n.week) weeks.add(n.year+"-"+n.week);
  });
  return [{key:"all",label:"전체"},
    ...[...years].sort().map(y=>({key:"y:"+y,label:y})),
    ...[...months].sort().map(m=>({key:"m:"+m,label:m})),
    ...[...weeks].sort().map(w=>({key:"w:"+w,label:w}))];
}
function nodesForPeriod(key){
  if(key==="all") return DATA.nodes;
  const i=key.indexOf(":"), kind=key.slice(0,i), val=key.slice(i+1);
  if(kind==="y") return DATA.nodes.filter(n=>n.year===val);
  if(kind==="m") return DATA.nodes.filter(n=>n.created&&n.created.slice(0,7)===val);
  if(kind==="w") return DATA.nodes.filter(n=>(n.year+"-"+n.week)===val);
  return DATA.nodes;
}
function countBy(nodes,fn){
  const m=new Map();
  nodes.forEach(n=>{const k=fn(n);if(k==null||k==="")return;m.set(k,(m.get(k)||0)+1);});
  return [...m.entries()].sort((a,b)=>b[1]-a[1]);
}
function sizePx(count,max){ return max?Math.round(12+Math.sqrt(count/max)*22):12; }
function renderCloud(el,entries,onClick){
  el.innerHTML="";
  if(!entries.length){el.innerHTML='<span class="empty">데이터 없음</span>';return;}
  const max=Math.max(...entries.map(e=>e[1]));
  entries.forEach(([label,count])=>{
    const s=document.createElement("span");
    s.textContent=label;s.style.fontSize=sizePx(count,max)+"px";s.title=count+"회";
    s.onclick=()=>{closeFreqPanel();onClick(label);};
    el.appendChild(s);
  });
}
let freqPeriod="all";
function renderFreqPanel(){
  const nodes=nodesForPeriod(freqPeriod);
  renderCloud(document.getElementById("cloudTags"),countBy(nodes,n=>n.tag),toggleTag);
  const kw=nodes.map(n=>[n.id,n.degree]).sort((a,b)=>b[1]-a[1]);
  renderCloud(document.getElementById("cloudTerms"),kw,goNode);
}
function renderFreqPeriods(){
  const box=document.getElementById("freqPeriods");
  box.innerHTML="";
  periodsFromData().forEach(p=>{
    const c=document.createElement("span");
    c.className="chip"+(p.key===freqPeriod?" on":"");
    c.textContent=p.label;
    c.onclick=()=>{freqPeriod=p.key;renderFreqPeriods();renderFreqPanel();};
    box.appendChild(c);
  });
}
function openFreqPanel(){renderFreqPeriods();renderFreqPanel();
  document.getElementById("freqOverlay").classList.add("show");}
function closeFreqPanel(){document.getElementById("freqOverlay").classList.remove("show");}
document.getElementById("freqToggle").onclick=openFreqPanel;
document.getElementById("freqClose").onclick=closeFreqPanel;
document.getElementById("freqOverlay").addEventListener("click",e=>{
  if(e.target.id==="freqOverlay")closeFreqPanel();});

function heatWeeks(weeks){
  // 최근 weeks*7일을 일요일 시작 주 단위로 정렬 — GitHub 기여도 그래프와 같은 배치(열=주, 행=요일).
  const end=new Date();end.setHours(0,0,0,0);
  const start=new Date(end);start.setDate(start.getDate()-(weeks*7-1)-end.getDay());
  const cells=[];
  for(let d=new Date(start);d<=end;d.setDate(d.getDate()+1)){
    const key=d.toISOString().slice(0,10);
    cells.push({date:key,count:REVIEW_LOG[key]||0});
  }
  return cells;
}
function heatLevel(n){ if(n<=0)return 0; if(n===1)return 1; if(n<=3)return 2; if(n<=6)return 3; return 4; }
function renderHeatmap(){
  const el=document.getElementById("heatGrid");
  const cells=heatWeeks(16);
  el.innerHTML="";
  let total=0;
  cells.forEach(c=>{
    total+=c.count;
    const d=document.createElement("div");
    d.className="heat-cell heat-"+heatLevel(c.count);
    d.title=c.date+" — "+c.count+"회 복습";
    el.appendChild(d);
  });
  document.getElementById("heatTotal").textContent=total;
}
function renderStruggling(){
  const el=document.getElementById("struggleList");
  const items=DATA.nodes.filter(n=>(n.lapses||0)>0)
    .sort((a,b)=>(b.lapses-a.lapses)||(a.ease-b.ease));
  el.innerHTML="";
  if(!items.length){
    el.innerHTML='<div class="empty">아직 없음 — 복습에서 0~2점을 준 카드가 여기 쌓인다.</div>';
    return;
  }
  items.slice(0,20).forEach(n=>{
    const row=document.createElement("div");
    row.className="struggle-row";
    const term=document.createElement("span");
    term.className="struggle-term";term.textContent=n.id;
    const badge=document.createElement("span");
    badge.className="struggle-badge";badge.textContent="✕"+n.lapses+" · ease "+n.ease.toFixed(2);
    row.append(term,badge);
    row.onclick=()=>{closeReviewPanel();goNode(n.id);};
    el.appendChild(row);
  });
}
function openReviewPanel(){renderHeatmap();renderStruggling();
  document.getElementById("reviewOverlay").classList.add("show");}
function closeReviewPanel(){document.getElementById("reviewOverlay").classList.remove("show");}
document.getElementById("reviewToggle").onclick=openReviewPanel;
document.getElementById("reviewClose").onclick=closeReviewPanel;
document.getElementById("reviewOverlay").addEventListener("click",e=>{
  if(e.target.id==="reviewOverlay")closeReviewPanel();});
function renderIsolatedNodes(){
  const el=document.getElementById("isolatedList");
  const items=DATA.nodes.filter(n=>n.degree===0).sort((a,b)=>a.id.localeCompare(b.id));
  document.getElementById("isolatedCount").textContent="("+items.length+")";
  el.innerHTML="";
  if(!items.length){el.innerHTML='<span class="empty">고립 노드가 없습니다</span>';return;}
  items.forEach(n=>{
    const row=document.createElement("div"); row.className="struggle-row";
    const term=document.createElement("span"); term.className="struggle-term"; term.textContent=n.id;
    row.appendChild(term); row.onclick=()=>{closeSettingsPanel();goNode(n.id);}; el.appendChild(row);
  });
}
function openSettingsPanel(){renderIsolatedNodes();document.getElementById("settingsOverlay").classList.add("show");}
function closeSettingsPanel(){document.getElementById("settingsOverlay").classList.remove("show");}
document.getElementById("settingsToggle").onclick=openSettingsPanel;
document.getElementById("settingsClose").onclick=closeSettingsPanel;
document.getElementById("settingsOverlay").addEventListener("click",e=>{
  if(e.target.id==="settingsOverlay")closeSettingsPanel();});
document.addEventListener("keydown",e=>{if(e.key==="Escape"){closeFreqPanel();closeReviewPanel();closeSettingsPanel();}});
<!--MODE_2D-->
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
const DATA = __DATA__;
const REVIEW_LOG = __REVIEW_LOG__;  // {"YYYY-MM-DD": 그날 복습 횟수, ...} — .review_log.jsonl 집계(build.py)
const byId = {}; DATA.nodes.forEach(n=>byId[n.id]=n);
const TABLEAU=["#4e79a7","#f28e2b","#e15759","#76b7b2","#59a14f",
               "#edc948","#b07aa1","#ff9da7","#9c755f","#bab0ac"];
const tagColor={}; let _ci=0;
function palette(t){ if(!(t in tagColor)) tagColor[t]=TABLEAU[_ci++%TABLEAU.length]; return tagColor[t]; }

const elem = document.getElementById("graph");
const Graph = ForceGraph3D()(elem)
  .backgroundColor("#f7f7f4")
  .graphData(DATA)
  .nodeId("id")
  .nodeVal(n => 1.5 + n.degree * 1.2)
  .nodeColor(n => n.keyword ? "#9c755f" : palette(n.tag))
  .nodeOpacity(0.9)
  .nodeResolution(10)
  .nodeThreeObjectExtend(true)
  .nodeThreeObject(n => {
    const label = n.keyword ? n.label : (n.id.length > 14 ? n.id.slice(0, 14) + "…" : n.id);
    const s = new SpriteText(label);
    s.color = "#2c2c2e";
    s.backgroundColor = "rgba(247,247,244,0.7)";
    s.padding = 1.2;
    s.borderRadius = 2;
    s.textHeight = 4;
    s.position.set(0, 6 + n.degree, 0);
    return s;
  })
  .linkColor(() => "#c2c2ba")
  .linkOpacity(0.5)
  .linkWidth(0.5)
  .warmupTicks(80)
  .cooldownTicks(60)
  .onNodeClick(n => { showDetail(n); focusNode(n); })
  .onEngineStop(onEngineStopOnce);

// 스크롤 줌아웃 상한. 3d-force-graph 기본 컨트롤은 줌아웃에 한도가 없어서, 계속 굴리면 노드가 전부
// 화면 밖(빈 허공)으로 사라질 때까지 멀어질 수 있었다(2026-08-11 사용자 실사용 보고: "화면축소
// 너무 과하게 됨"). onEngineStop은 3d-force-graph가 실제로 공개하는 콜백(vendor 번들에서 확인,
// 물리 레이아웃의 warmup+cooldown이 완전히 끝난 시점에 정확히 한 번 불림) — 그 시점 이후에나
// Graph.controls()의 실제 카메라 컨트롤이 최종 상태로 안정화된다고 보고 여기서 건다.
// **검증 한계(A-5, 숨기지 않음)**: 이 세션의 브라우저 프리뷰 도구가 이 파일을 열 때 화면이 실제로
// 합성(compositing)되지 않는 상태였다(스크린샷 자체가 "페이지가 프레임을 합성하지 않음"으로 실패) —
// 그 결과 requestAnimationFrame이 전혀 안 불리고, 애니메이션 카메라 이동(zoomToFit 포함)도 전혀
// 적용되지 않아서, onEngineStop이 실제로 불리는지·maxDistance가 실제로 걸리는지를 이 세션에서는
// 끝까지 직접 확인하지 못했다. 코드는 vendor 번들에 실제 존재하는 API(onEngineStop·controls()·
// maxDistance 전부 확인됨)로만 구성했지만, 실제 사용자 브라우저(포그라운드에서 정상적으로 프레임을
// 그리는 상태)에서 재확인이 필요하다.
function applyZoomOutCap(){
  const hypots=DATA.nodes.map(n=>Math.hypot(n.x||0,n.y||0,n.z||0)).filter(h=>h>0);
  if(hypots.length) Graph.controls().maxDistance = Math.max(...hypots)*3;
}
const AURA_PASTELS=["#b8d8ba","#f3c4c4","#c7c5e8","#f3d6a6","#b9dce5","#e2c2d9"];
let clusterAuras=[]; let clusterAurasBuilt=false; let clusterAuraAvgScale=200; let clusterAuraCentroid=new THREE.Vector3();
function createClusterAuras(){
  if(clusterAurasBuilt) return;
  clusterAurasBuilt=true;
  const groups={}; DATA.nodes.filter(n=>n.component!==undefined&&n.component!==null).forEach(n=>{(groups[n.component]||(groups[n.component]=[])).push(n);});
  const hs=DATA.nodes.map(n=>Math.hypot(n.x||0,n.y||0,n.z||0)).filter(h=>h>0);
  clusterAuraAvgScale=hs.length?hs.reduce((a,b)=>a+b,0)/hs.length:200;
  const ns=DATA.nodes.filter(n=>Number.isFinite(n.x)&&Number.isFinite(n.y)&&Number.isFinite(n.z));
  if(ns.length) clusterAuraCentroid.set(ns.reduce((s,n)=>s+n.x,0)/ns.length,ns.reduce((s,n)=>s+n.y,0)/ns.length,ns.reduce((s,n)=>s+n.z,0)/ns.length);
  clusterAuras=Object.entries(groups).filter(([,members])=>members.length>=2).map(([component,members],i)=>{
    const center=new THREE.Vector3(members.reduce((s,n)=>s+(n.x||0),0)/members.length,members.reduce((s,n)=>s+(n.y||0),0)/members.length,members.reduce((s,n)=>s+(n.z||0),0)/members.length);
    const radius=Math.max(...members.map(n=>Math.hypot((n.x||0)-center.x,(n.y||0)-center.y,(n.z||0)-center.z)))+clusterAuraAvgScale*.12;
    const mesh=new THREE.Mesh(new THREE.SphereGeometry(Math.max(radius,clusterAuraAvgScale*.12),24,16),new THREE.MeshBasicMaterial({color:AURA_PASTELS[i%AURA_PASTELS.length],transparent:true,opacity:.13,depthWrite:false}));
    mesh.position.copy(center); mesh.userData={nodes:members,center,radius,component}; Graph.scene().add(mesh); return mesh;
  }); updateClusterAuraVisibility();
}
function updateClusterAuraVisibility(){
  const distance=Graph.camera().position.distanceTo(clusterAuraCentroid), zoomedOut=distance>clusterAuraAvgScale*3;
  clusterAuras.forEach(mesh=>{mesh.visible=graphMode==="notes"&&zoomedOut;});
}
function showClusterInfo3D(ns){
  const counts={}; ns.forEach(n=>(n.tags||[]).forEach(t=>{counts[t]=(counts[t]||0)+1;}));
  const topTags=Object.entries(counts).sort((a,b)=>b[1]-a[1]).slice(0,5).map(([t,c])=>`${esc(String(t))}(${c})`).join(", ")||"-";
  const dates=ns.map(n=>n.created).filter(Boolean).sort(); const dateRange=dates.length?`${dates[0]} ~ ${dates[dates.length-1]}`:"-";
  document.getElementById("detail").innerHTML=`<h2>노드 군집 (${ns.length}개)</h2><div class="meta">주요 태그: ${topTags}<br>기간: ${dateRange}</div>`+ns.map(n=>`<div class="backlinks"><a onclick="goNode('${n.id.replace(/'/g,"\\'")}')">${esc(n.id)}</a></div>`).join("");
}
function fitCluster3D(ns,center,radius){
  const direction=Graph.camera().position.clone().sub(center); if(direction.lengthSq()===0) direction.set(1,1,1); direction.normalize();
  const distance=Math.max(clusterAuraAvgScale*.35,radius*3,80), target=center.clone().add(direction.multiplyScalar(distance));
  Graph.cameraPosition({x:target.x,y:target.y,z:target.z},{x:center.x,y:center.y,z:center.z},1000);
}
function onClusterAuraClick(event){
  const dom=Graph.renderer().domElement, rect=dom.getBoundingClientRect();
  const pointer=new THREE.Vector2((event.clientX-rect.left)/rect.width*2-1,-(event.clientY-rect.top)/rect.height*2+1);
  const raycaster=new THREE.Raycaster(); raycaster.setFromCamera(pointer,Graph.camera());
  // THREE.Raycaster.intersectObjects()는 이 vendor 버전에서 mesh.visible을 확인하지 않는다(실측
  // 확인됨 — 숨겨진 오오라도 그대로 hit에 잡힘). 보이는 것만 넘겨야 숨겨져 있을 때 클릭이 안 통한다.
  const visibleAuras=clusterAuras.filter(m=>m.visible);
  const hit=raycaster.intersectObjects(visibleAuras,false)[0];
  if(hit){const aura=hit.object; fitCluster3D(aura.userData.nodes,aura.userData.center,aura.userData.radius); showClusterInfo3D(aura.userData.nodes); event.preventDefault(); event.stopPropagation();}
}
// OrbitControls의 공개 change 이벤트(three.min.js addEventListener 확인)를 사용해 엔진 정지 후 카메라 이동도 감지한다.
Graph.controls().addEventListener("change",updateClusterAuraVisibility);
Graph.renderer().domElement.addEventListener("click",onClusterAuraClick);
// onEngineStop은 물리 레이아웃이 warmup+cooldown을 끝낼 때마다 불릴 수 있다 — 시작 화면 적용은
// 첫 번째 안정화 때 딱 한 번만(이후엔 사용자가 옮긴 카메라를 되돌리면 안 됨).
let initialViewApplied=false;
function onEngineStopOnce(){
  applyZoomOutCap();
  createClusterAuras();
  if(!initialViewApplied){ initialViewApplied=true; applyInitialView(); }
  updateClusterAuraVisibility();
}

function nodeOf(x){ return typeof x === "object" ? x : byId[x]; }
let activeTags = new Set();
function matchesQuery(n,query){
  return query.split(/\s+/).filter(Boolean).every(token=>{
    const tagMatch=token.match(/^tag:(.+)$/i);
    if(tagMatch){
      const value=tagMatch[1].toLowerCase();
      return String(n.tag).toLowerCase()===value||
        (Array.isArray(n.tags)&&n.tags.some(t=>String(t).toLowerCase()===value));
    }
    const numberMatch=token.match(/^(due|ease|lapses|reps|degree)(>=|<=|>|<)(.+)$/i);
    if(numberMatch){
      const value=Number(numberMatch[3]);
      if(!Number.isFinite(value)) return true;
      const field=numberMatch[1].toLowerCase(), op=numberMatch[2], raw=n[field];
      if(raw===null||raw===undefined) return true;  // due 등은 null일 수 있다 — Number(null)===0이라 그냥 두면 0으로 잘못 걸림
      const actual=Number(raw);
      if(!Number.isFinite(actual)) return true;
      if(op===">") return actual>value;
      if(op==="<") return actual<value;
      if(op===">=") return actual>=value;
      return actual<=value;
    }
    return n.id.toLowerCase().includes(token.toLowerCase());
  });
}
function passNode(n){
  const query=document.getElementById("q").value.trim();
  const tagHit=activeTags.size===0||activeTags.has(n.tag);
  return tagHit&&(!query||matchesQuery(n,query));
}
function applyFilter(){
  Graph.nodeVisibility(passNode)
       .linkVisibility(l => passNode(nodeOf(l.source)) && passNode(nodeOf(l.target)));
}
document.getElementById("q").addEventListener("input", applyFilter);

const tags=[...new Set(DATA.nodes.map(n=>n.tag))].sort();
const tf=document.getElementById("tagfilters");
const tagChipEls={};
function toggleTag(t){
  activeTags.has(t)?activeTags.delete(t):activeTags.add(t);
  if(tagChipEls[t]) tagChipEls[t].classList.toggle("on");
  applyFilter();
}
tags.forEach(t=>{
  const c=document.createElement("span");c.className="chip";c.textContent=t;
  c.onclick=()=>toggleTag(t);
  tf.appendChild(c);
  tagChipEls[t]=c;
});

function focusNode(node){
  // 시야 거리를 그래프 전체 스케일에 비례하게 계산한다. 고정값(예전 dist=90)은 실제 force-layout
  // 좌표 스케일(수백~수천 단위)보다 훨씬 작아서, 클릭하면 카메라가 노드 바로 코앞까지 붙어버리는
  // 문제가 있었다(2026-08-11 사용자 실사용 보고로 발견 — "확대 너무 심하게 됨"). 실측: 노드 원점
  // 거리 평균의 35%가 그 노드의 실제 연결 수(degree)와 얼추 맞는 개수의 이웃을 시야에 담아준다.
  const hypots=DATA.nodes.map(n=>Math.hypot(n.x||0,n.y||0,n.z||0)).filter(h=>h>0);
  const avgScale=hypots.length?hypots.reduce((a,b)=>a+b,0)/hypots.length:200;
  const dist=Math.max(80,avgScale*0.35);
  const r=1+dist/Math.hypot(node.x||1,node.y||1,node.z||1);
  Graph.cameraPosition({x:(node.x||0)*r,y:(node.y||0)*r,z:(node.z||0)*r}, node, 1000);
}

// "전체보기" — zoomToFit은 실제 vendor 번들에 노출된 공개 API(3d-force-graph, 인자: 트랜지션ms,
// 여백px — extraction: `zoomToFit:function(e,t,n)`가 렌더러의 fitToBbox(bbox,t,n)을 그대로 호출,
// 추측 아님). 노드 좌표를 직접 계산할 필요 없이 라이브러리가 실제 바운딩박스로 정확히 맞춰준다.
function fitToView(){ Graph.zoomToFit(1000, 60); }
document.getElementById("fitBtn").onclick=fitToView;

// 시작 화면 옵션(사용자 요청, 2026-08-13) — 2D와 동일한 localStorage 키 공유.
const INITIAL_VIEW_KEY="mkd_initial_view";
const initialViewSelect=document.getElementById("initialViewSelect");
initialViewSelect.value=localStorage.getItem(INITIAL_VIEW_KEY)||"fit";
initialViewSelect.onchange=()=>{localStorage.setItem(INITIAL_VIEW_KEY,initialViewSelect.value);applyInitialView();};
// 군집 간격(사용자 요청, 2026-08-13) — 2D와 동일한 localStorage 키·프리셋 값 공유(정밀 보정은
// 2D 실측 기준, 3D는 좌표 스케일이 달라 근사치 — 3D 재확인 필요, TODO.md 기록).
const CLUSTER_SPACING_KEY="mkd_cluster_spacing";
const CLUSTER_SPACING_CHARGE={narrow:-250,normal:-350,wide:-520};
function currentClusterCharge(){ return CLUSTER_SPACING_CHARGE[localStorage.getItem(CLUSTER_SPACING_KEY)] || CLUSTER_SPACING_CHARGE.normal; }
Graph.d3Force("charge").strength(currentClusterCharge());
const clusterSpacingSelect=document.getElementById("clusterSpacingSelect");
clusterSpacingSelect.value=localStorage.getItem(CLUSTER_SPACING_KEY)||"normal";
clusterSpacingSelect.onchange=()=>{
  localStorage.setItem(CLUSTER_SPACING_KEY,clusterSpacingSelect.value);
  Graph.d3Force("charge").strength(currentClusterCharge());
  Graph.d3ReheatSimulation();
};
function applyInitialView(){
  const mode=localStorage.getItem(INITIAL_VIEW_KEY)||"fit";
  if(mode==="recent"){
    const withDate=DATA.nodes.filter(n=>n.created);
    if(withDate.length){
      focusNode(withDate.reduce((a,b)=>a.created>b.created?a:b));
      return;
    }
  }
  fitToView();
}

document.getElementById("s-n").textContent=DATA.nodes.length;
document.getElementById("s-e").textContent=DATA.links.length;
document.getElementById("s-o").textContent=DATA.nodes.filter(n=>n.due!==null&&n.due<0).length;

window.goNode=function(term){const d=byId[term];if(d){showDetail(d);focusNode(d);}};

function esc(s){return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");}
function inline(s){
  return esc(s)
    .replace(/\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/g,(m,t,a)=>
      byId[t]?`<a class="wl" onclick="goNode('${t.replace(/'/g,"\\'")}')">${esc(a||t)}</a>`:esc(a||t))
    .replace(/`([^`]+)`/g,"<code>$1</code>");
}
function mdToHtml(md){
  return md.split("\n").map(line=>{
    if(line.startsWith("## ")) return "<h2>"+esc(line.slice(3))+"</h2>";
    if(line.startsWith("- ")) return "<li>"+inline(line.slice(2))+"</li>";
    if(line.trim()==="") return "";
    return "<p>"+inline(line)+"</p>";
  }).join("").replace(/(<li>.*?<\/li>)+/g,m=>"<ul>"+m+"</ul>");
}
function showDetail(d){
  let badge;
  if(d.due===null) badge=`<span class="due-badge" style="background:#ededea;color:#8c8c86">복습 미설정</span>`;
  else if(d.due<0) badge=`<span class="due-badge" style="background:#fbe6e4;color:var(--overdue)">${-d.due}일 연체</span>`;
  else if(d.due===0) badge=`<span class="due-badge" style="background:#f7eed8;color:var(--soon)">오늘 복습</span>`;
  else badge=`<span class="due-badge" style="background:#e6f3e7;color:var(--ok)">${d.due}일 후</span>`;
  const bl=d.backlinks.length
    ? d.backlinks.map(t=>`<a onclick="goNode('${t.replace(/'/g,"\\'")}')">← ${esc(t)}</a>`).join("")
    : `<div class="none">없음</div>`;
  document.getElementById("detail").innerHTML=
    `<h2>${esc(d.id)}</h2>
     <div class="meta">${d.year}/${d.week} · 연결 ${d.degree} · 복습 ${d.reps}회 · ${badge}</div>
     <div class="md">${mdToHtml(d.body)}</div>
     <div class="backlinks"><div class="h">백링크 (나를 참조)</div>${bl}</div>`;
}
window.addEventListener("resize", ()=>{ Graph.width(elem.clientWidth).height(elem.clientHeight); });

/* ── M3: 빈도 시각화(G3) — 2D 템플릿과 동일 로직(plan_M3 D-M3-1~3 참조). */
function periodsFromData(){
  const years=new Set(), months=new Set(), weeks=new Set();
  DATA.nodes.forEach(n=>{
    if(n.year) years.add(n.year);
    if(n.created && n.created.length>=7) months.add(n.created.slice(0,7));
    if(n.year && n.week) weeks.add(n.year+"-"+n.week);
  });
  return [{key:"all",label:"전체"},
    ...[...years].sort().map(y=>({key:"y:"+y,label:y})),
    ...[...months].sort().map(m=>({key:"m:"+m,label:m})),
    ...[...weeks].sort().map(w=>({key:"w:"+w,label:w}))];
}
function nodesForPeriod(key){
  if(key==="all") return DATA.nodes;
  const i=key.indexOf(":"), kind=key.slice(0,i), val=key.slice(i+1);
  if(kind==="y") return DATA.nodes.filter(n=>n.year===val);
  if(kind==="m") return DATA.nodes.filter(n=>n.created&&n.created.slice(0,7)===val);
  if(kind==="w") return DATA.nodes.filter(n=>(n.year+"-"+n.week)===val);
  return DATA.nodes;
}
function countBy(nodes,fn){
  const m=new Map();
  nodes.forEach(n=>{const k=fn(n);if(k==null||k==="")return;m.set(k,(m.get(k)||0)+1);});
  return [...m.entries()].sort((a,b)=>b[1]-a[1]);
}
function sizePx(count,max){ return max?Math.round(12+Math.sqrt(count/max)*22):12; }
function renderCloud(el,entries,onClick){
  el.innerHTML="";
  if(!entries.length){el.innerHTML='<span class="empty">데이터 없음</span>';return;}
  const max=Math.max(...entries.map(e=>e[1]));
  entries.forEach(([label,count])=>{
    const s=document.createElement("span");
    s.textContent=label;s.style.fontSize=sizePx(count,max)+"px";s.title=count+"회";
    s.onclick=()=>{closeFreqPanel();onClick(label);};
    el.appendChild(s);
  });
}
let freqPeriod="all";
function renderFreqPanel(){
  const nodes=nodesForPeriod(freqPeriod);
  renderCloud(document.getElementById("cloudTags"),countBy(nodes,n=>n.tag),toggleTag);
  const kw=nodes.map(n=>[n.id,n.degree]).sort((a,b)=>b[1]-a[1]);
  renderCloud(document.getElementById("cloudTerms"),kw,goNode);
}
function renderFreqPeriods(){
  const box=document.getElementById("freqPeriods");
  box.innerHTML="";
  periodsFromData().forEach(p=>{
    const c=document.createElement("span");
    c.className="chip"+(p.key===freqPeriod?" on":"");
    c.textContent=p.label;
    c.onclick=()=>{freqPeriod=p.key;renderFreqPeriods();renderFreqPanel();};
    box.appendChild(c);
  });
}
function openFreqPanel(){renderFreqPeriods();renderFreqPanel();
  document.getElementById("freqOverlay").classList.add("show");}
function closeFreqPanel(){document.getElementById("freqOverlay").classList.remove("show");}
document.getElementById("freqToggle").onclick=openFreqPanel;
document.getElementById("freqClose").onclick=closeFreqPanel;
document.getElementById("freqOverlay").addEventListener("click",e=>{
  if(e.target.id==="freqOverlay")closeFreqPanel();});

function heatWeeks(weeks){
  // 최근 weeks*7일을 일요일 시작 주 단위로 정렬 — GitHub 기여도 그래프와 같은 배치(열=주, 행=요일).
  const end=new Date();end.setHours(0,0,0,0);
  const start=new Date(end);start.setDate(start.getDate()-(weeks*7-1)-end.getDay());
  const cells=[];
  for(let d=new Date(start);d<=end;d.setDate(d.getDate()+1)){
    const key=d.toISOString().slice(0,10);
    cells.push({date:key,count:REVIEW_LOG[key]||0});
  }
  return cells;
}
function heatLevel(n){ if(n<=0)return 0; if(n===1)return 1; if(n<=3)return 2; if(n<=6)return 3; return 4; }
function renderHeatmap(){
  const el=document.getElementById("heatGrid");
  const cells=heatWeeks(16);
  el.innerHTML="";
  let total=0;
  cells.forEach(c=>{
    total+=c.count;
    const d=document.createElement("div");
    d.className="heat-cell heat-"+heatLevel(c.count);
    d.title=c.date+" — "+c.count+"회 복습";
    el.appendChild(d);
  });
  document.getElementById("heatTotal").textContent=total;
}
function renderStruggling(){
  const el=document.getElementById("struggleList");
  const items=DATA.nodes.filter(n=>(n.lapses||0)>0)
    .sort((a,b)=>(b.lapses-a.lapses)||(a.ease-b.ease));
  el.innerHTML="";
  if(!items.length){
    el.innerHTML='<div class="empty">아직 없음 — 복습에서 0~2점을 준 카드가 여기 쌓인다.</div>';
    return;
  }
  items.slice(0,20).forEach(n=>{
    const row=document.createElement("div");
    row.className="struggle-row";
    const term=document.createElement("span");
    term.className="struggle-term";term.textContent=n.id;
    const badge=document.createElement("span");
    badge.className="struggle-badge";badge.textContent="✕"+n.lapses+" · ease "+n.ease.toFixed(2);
    row.append(term,badge);
    row.onclick=()=>{closeReviewPanel();goNode(n.id);};
    el.appendChild(row);
  });
}
function openReviewPanel(){renderHeatmap();renderStruggling();
  document.getElementById("reviewOverlay").classList.add("show");}
function closeReviewPanel(){document.getElementById("reviewOverlay").classList.remove("show");}
document.getElementById("reviewToggle").onclick=openReviewPanel;
document.getElementById("reviewClose").onclick=closeReviewPanel;
document.getElementById("reviewOverlay").addEventListener("click",e=>{
  if(e.target.id==="reviewOverlay")closeReviewPanel();});
function renderIsolatedNodes(){
  const el=document.getElementById("isolatedList");
  const items=DATA.nodes.filter(n=>n.degree===0).sort((a,b)=>a.id.localeCompare(b.id));
  document.getElementById("isolatedCount").textContent="("+items.length+")";
  el.innerHTML="";
  if(!items.length){el.innerHTML='<span class="empty">고립 노드가 없습니다</span>';return;}
  items.forEach(n=>{
    const row=document.createElement("div"); row.className="struggle-row";
    const term=document.createElement("span"); term.className="struggle-term"; term.textContent=n.id;
    row.appendChild(term); row.onclick=()=>{closeSettingsPanel();goNode(n.id);}; el.appendChild(row);
  });
}
function openSettingsPanel(){renderIsolatedNodes();document.getElementById("settingsOverlay").classList.add("show");}
function closeSettingsPanel(){document.getElementById("settingsOverlay").classList.remove("show");}
document.getElementById("settingsToggle").onclick=openSettingsPanel;
document.getElementById("settingsClose").onclick=closeSettingsPanel;
document.getElementById("settingsOverlay").addEventListener("click",e=>{
  if(e.target.id==="settingsOverlay")closeSettingsPanel();});
document.addEventListener("keydown",e=>{if(e.key==="Escape"){closeFreqPanel();closeReviewPanel();closeSettingsPanel();}});
<!--MODE_3D-->
</script>
</body>
</html>"""

if __name__ == "__main__":
    main()
