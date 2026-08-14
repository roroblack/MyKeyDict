const DATA = window.MKD_DATA;
const REVIEW_LOG = window.MKD_REVIEW_LOG;  // {"YYYY-MM-DD": 그날 복습 횟수, ...} — .review_log.jsonl 집계(build.py)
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
