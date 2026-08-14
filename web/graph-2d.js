const DATA = window.MKD_DATA;
const REVIEW_LOG = window.MKD_REVIEW_LOG;  // {"YYYY-MM-DD": 그날 복습 횟수, ...} — .review_log.jsonl 집계(build.py)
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
