"""build.py 회귀 검증.

3D 벤더 번들 조합 버그(2026-08-10)와 2D/3D 줌·포커스 버그(2026-08-11, 둘 다 실사용자 보고로 발견)의
재발 방지용. build.py의 나머지(2D 파싱/그래프 구성)는 기존에 test_notegen.py의 통합 테스트가 이미 다룬다.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build as B  # noqa: E402

FORCE_GRAPH_MARKER = "3d-force-graph - https://github.com/vasturiano/3d-force-graph"
THREE_LICENSE_MARKER = "Three.js Authors"
POLYFILL_MARKER = "window.THREE.Timer = class Timer"


def test_three_timer_polyfill_present_and_ordered_before_force_graph_bundle(tmp_path, monkeypatch):
    """vendor/three.min.js 는 THREE 코어만 담고 THREE.Timer(애드온)가 없다. 3d-force-graph.min.js
    는 window.THREE 가 있으면 무조건 그걸 쓰기 때문에(자체 내장 THREE 로 대체하지 않음), 폴리필이
    반드시 three.min.js 다음·3d-force-graph.min.js 앞에 와야 한다 — 순서가 바뀌면 "Ak.Timer is not
    a constructor"로 3D 그래프 전체가 죽는다(M1부터 있었던 버그, 2026-08-10 실사용자 보고로 발견).
    """
    monkeypatch.setattr(B, "DIST", tmp_path)
    out = B.render_3d([], [])
    html = out.read_text(encoding="utf-8")

    three_pos = html.index(THREE_LICENSE_MARKER)
    polyfill_pos = html.index(POLYFILL_MARKER)
    force_graph_pos = html.index(FORCE_GRAPH_MARKER)

    assert three_pos < polyfill_pos < force_graph_pos, (
        "폴리필이 three.min.js 다음·3d-force-graph.min.js 앞에 있어야 한다"
    )


def test_three_timer_polyfill_only_fills_gap_does_not_clobber():
    """이미 THREE.Timer 가 있으면(예: 나중에 애드온 포함 벤더로 교체될 경우) 덮어쓰지 않는다."""
    assert "!window.THREE.Timer" in B.THREE_TIMER_POLYFILL


def test_three_timer_polyfill_matches_real_call_contract():
    """벤더 코드의 실제 호출부(new Ak.Timer, this.timer.update().getDelta())와 계약이 맞아야 한다
    — 인자 없는 생성자, update()가 체이닝 가능하도록 자신을 반환, getDelta()가 숫자를 반환.
    폴리필은 브라우저 window/performance 를 쓰므로 여기서는 Python으로 실행하지 않고 최소한의
    구조적 계약(정의된 메서드 이름)만 확인한다 — 실제 실행 검증은 브라우저에서 했다(H-1).
    """
    assert "constructor(){" in B.THREE_TIMER_POLYFILL
    assert "update(){" in B.THREE_TIMER_POLYFILL
    assert "getDelta(){" in B.THREE_TIMER_POLYFILL
    assert "return this;" in B.THREE_TIMER_POLYFILL  # update() 가 this 를 반환해야 .getDelta() 체이닝 가능


# ── 2D "전체보기"(fitToView) — 줌 최소값이 실제 레이아웃 스케일보다 작아서 아무리 축소해도
# 전체가 안 보이던 문제(2026-08-11, 실사용자 보고: "축소 최대한 해도 노드 다 안 보임"). ──
def test_2d_zoom_extent_widened_past_old_hardcoded_minimum(tmp_path, monkeypatch):
    """예전 scaleExtent 최소값 0.3은 실 vault(73노트) 레이아웃 스케일(수천 단위)엔 턱없이 부족했다
    (계산: 필요 scale≈0.118 < 0.3, 실측·plan 없이 build.py 코드/HISTORY 2026-08-11 참조). 다시
    0.3 같은 좁은 값으로 좁혀지는 회귀를 잠근다.
    """
    monkeypatch.setattr(B, "DIST", tmp_path)
    out = B.render([], [])
    html = out.read_text(encoding="utf-8")
    assert "scaleExtent([0.3,4])" not in html, "옛날처럼 좁은 최소 줌으로 되돌아가면 안 된다"
    assert "d3.zoom().scaleExtent(" in html


def test_2d_fit_to_view_button_present(tmp_path, monkeypatch):
    """"전체보기" 버튼과 fitToView() — 실제 노드 좌표로 정확히 맞춰서 항상 전부 보이게 한다."""
    monkeypatch.setattr(B, "DIST", tmp_path)
    out = B.render([], [])
    html = out.read_text(encoding="utf-8")
    assert 'id="fitBtn"' in html
    assert "function fitToView(){" in html
    assert 'document.getElementById("fitBtn").onclick=fitToView;' in html


# ── 3D focusNode 시야 거리 — 고정값이 레이아웃 스케일보다 너무 작아서 클릭하면 카메라가 노드
# 바로 코앞까지 붙어버리던 문제(2026-08-11, 실사용자 보고: "확대 너무 심하게 됨"). ──
def test_3d_focus_distance_scales_with_layout_not_hardcoded(tmp_path, monkeypatch):
    monkeypatch.setattr(B, "DIST", tmp_path)
    out = B.render_3d([], [])
    html = out.read_text(encoding="utf-8")
    assert "const dist=90;" not in html, "고정 시야거리(예전 버그)로 되돌아가면 안 된다"
    assert "avgScale*0.35" in html
    assert "DATA.nodes.map(n=>Math.hypot(n.x||0,n.y||0,n.z||0))" in html


# ── 3D 줌아웃 무한정 문제 — 스크롤로 계속 멀어지면 노드가 전부 화면 밖(빈 허공)으로 사라질 때까지
# 갈 수 있었다(2026-08-11, 실사용자 보고: "화면축소 너무 과하게 되고 노드 아무것도 안보이는 화면밖
# 까지 나가짐"). 상한(maxDistance) + "전체보기" 복귀 버튼 둘 다 추가. ──
def test_3d_zoom_out_has_layout_relative_cap(tmp_path, monkeypatch):
    """onEngineStop(레이아웃 물리 시뮬레이션이 완전히 끝난 뒤 불리는, vendor 번들이 실제로 공개하는
    콜백)에 상한 계산을 건다. 2026-08-13부터 같은 콜백이 "시작 화면" 옵션(applyInitialView)도 함께
    첫 안정화 시점에 트리거해야 해서 onEngineStopOnce로 묶었다 — applyZoomOutCap 자체는 그 안에서
    여전히 호출된다. **검증 한계**: 이 세션의 브라우저 프리뷰가 프레임을 합성하지 않는 상태라(스크린샷
    자체가 실패) requestAnimationFrame도 애니메이션 카메라 이동도 전혀 동작을 안 해서, onEngineStop이
    실제로 불리고 maxDistance가 실제로 걸리는지는 이 세션에서 끝까지 확인 못 했다 — 여기서는 API가
    실제로 존재하고 우리 코드가 올바른 패턴으로 등록했는지만 잠근다(vendor 번들 자체에서 onEngineStop
    실존 여부 재확인 포함). 실제 사용자 브라우저 재확인 필요."""
    monkeypatch.setattr(B, "DIST", tmp_path)
    out = B.render_3d([], [])
    html = out.read_text(encoding="utf-8")
    assert ".onEngineStop(onEngineStopOnce)" in html
    assert "function onEngineStopOnce(){" in html
    assert "applyZoomOutCap();" in html
    assert "function applyZoomOutCap(){" in html
    assert "Graph.controls().maxDistance" in html
    assert "Math.max(...hypots)*3" in html, "고정 상한이 아니라 실제 레이아웃 최대 거리에 비례해야 함"
    vendor = (B.ROOT / "vendor" / "3d-force-graph.min.js").read_text(encoding="utf-8")
    assert "onEngineStop:{default:function" in vendor  # kapsule 콜백 prop으로 실제 노출됨(추측 아님)


def test_3d_fit_to_view_button_present_and_uses_real_vendor_api(tmp_path, monkeypatch):
    """zoomToFit은 vendor/3d-force-graph.min.js가 실제로 공개하는 메서드다(추측 API 아님) —
    vendor 번들 자체에서도 재확인."""
    monkeypatch.setattr(B, "DIST", tmp_path)
    out = B.render_3d([], [])
    html = out.read_text(encoding="utf-8")
    assert 'id="fitBtn"' in html
    assert "function fitToView(){ Graph.zoomToFit(1000, 60); }" in html
    assert 'document.getElementById("fitBtn").onclick=fitToView;' in html
    vendor = (B.ROOT / "vendor" / "3d-force-graph.min.js").read_text(encoding="utf-8")
    assert "zoomToFit:function(" in vendor


def test_3d_cluster_aura_uses_real_three_apis_and_click_handler(tmp_path, monkeypatch):
    """3D 오오라는 정적 API 패턴만 확인하며, 실제 시각 동작은 브라우저 재확인이 필요하다."""
    monkeypatch.setattr(B, "DIST", tmp_path)
    out = B.render_3d([], [])
    html = out.read_text(encoding="utf-8")
    assert "function createClusterAuras(){" in html
    assert "Graph.scene().add(mesh)" in html
    assert "new THREE.SphereGeometry" in html
    assert "transparent:true,opacity:.13,depthWrite:false" in html
    assert "function onClusterAuraClick(event){" in html
    assert "new THREE.Raycaster()" in html
    assert "Graph.renderer().domElement.addEventListener(\"click\",onClusterAuraClick)" in html
    assert "Graph.controls().addEventListener(\"change\",updateClusterAuraVisibility)" in html
    assert "function showClusterInfo3D(ns){" in html
    assert "function fitCluster3D(ns,center,radius){" in html
    assert "graphMode===\"notes\"&&zoomedOut" in html
    vendor_three = (B.ROOT / "vendor" / "three.min.js").read_text(encoding="utf-8")
    vendor_graph = (B.ROOT / "vendor" / "3d-force-graph.min.js").read_text(encoding="utf-8")
    assert "SphereGeometry" in vendor_three and "Raycaster" in vendor_three
    assert "scene:function" in vendor_graph and "renderer:function" in vendor_graph
    # 실측 확인(2026-08-13, 실 브라우저): 이 vendor 버전의 Raycaster.intersectObjects()는
    # mesh.visible을 확인하지 않는다 — 숨긴 오오라(줌인 상태)가 그대로 클릭에 잡혔다. 보이는
    # 것만 걸러서 넘겨야 한다.
    assert "const visibleAuras=clusterAuras.filter(m=>m.visible);" in html
    assert "raycaster.intersectObjects(visibleAuras,false)" in html
    assert "raycaster.intersectObjects(clusterAuras,false)" not in html


def test_graph_search_query_syntax_is_embedded_in_2d_and_3d(tmp_path, monkeypatch):
    monkeypatch.setattr(B, "DIST", tmp_path)
    out_2d = B.render([], [])
    out_3d = B.render_3d([], [])
    html_2d = out_2d.read_text(encoding="utf-8")
    html_3d = out_3d.read_text(encoding="utf-8")
    for html in (html_2d, html_3d):
        assert "function matchesQuery(n,query){" in html
        assert "^(due|ease|lapses|reps|degree)(>=|<=|>|<)(.+)$" in html
        assert 'placeholder="키워드 검색… (tag:x, ease<2 등)"' in html
        assert "function passNode(n){" in html


def test_graph_search_query_null_field_does_not_coerce_to_zero(tmp_path, monkeypatch):
    """`due`는 review가 아직 없는 노드에서 JSON null일 수 있다(V.days_until_review가 None을 그대로
    반환). JS의 Number(null)은 0이라(NaN이 아님) "값 없으면 통과시킨다"는 원래 의도의 방어 코드
    (Number.isFinite 체크)를 그냥 지나쳐버려서, review 없는 노드가 `due<5`·`due<=0` 같은 조건에
    엉뚱하게 걸릴 뻔했다 — null/undefined를 Number() 변환 전에 먼저 걸러내는지 잠근다."""
    monkeypatch.setattr(B, "DIST", tmp_path)
    for html in (B.render([], []).read_text(encoding="utf-8"),
                 B.render_3d([], []).read_text(encoding="utf-8")):
        assert "if(raw===null||raw===undefined) return true;" in html
        assert "actual=Number(n[field]);" not in html  # null 체크 없이 바로 Number() 하던 옛 코드로 되돌아가면 안 됨


def test_2d_svg_viewbox_clamps_against_negative_width(tmp_path, monkeypatch):
    """window.innerWidth가 사이드바 폭(330)보다 좁으면(예: 모바일 폭, 헤드리스 프리뷰의 innerWidth=0)
    W가 음수가 되어 viewBox가 깨진다 — 최소값으로 clamp해 방어한다."""
    monkeypatch.setattr(B, "DIST", tmp_path)
    html = B.render([], []).read_text(encoding="utf-8")
    assert "const W = Math.max(200, window.innerWidth - 330)" in html
    assert "H = Math.max(200, window.innerHeight)" in html


def test_link_distance_scales_with_label_length_2d(tmp_path, monkeypatch):
    """고정 링크 거리(130)는 라벨이 긴 노드끼리 연결되면 텍스트가 겹친다(2026-08-13 사용자 실사용
    지적: "연결 안 된 노드 사이만 멀어지고 정작 연결된 노드 사이는 그대로"). 라벨 길이 기반 함수로
    거리를 계산하는지 잠근다."""
    monkeypatch.setattr(B, "DIST", tmp_path)
    html = B.render([], []).read_text(encoding="utf-8")
    assert "function labelSpan(n){" in html
    assert ".distance(d=>24+labelSpan(d.source)+labelSpan(d.target))" in html
    assert ".distance(130)" not in html, "고정 거리로 되돌아가면 안 됨"


def test_cluster_aura_present_in_2d(tmp_path, monkeypatch):
    """연결 성분(군집) 오오라 — 화면에 군집 전체가 들어와 있을 때 클릭하면 그 군집만 확대하고
    특징(주요 태그·기간)을 보여준다(2026-08-13 사용자 요청)."""
    monkeypatch.setattr(B, "DIST", tmp_path)
    html = B.render([], []).read_text(encoding="utf-8")
    assert "function auraPath(pts){" in html
    assert "function fitCluster(ns){" in html
    assert "function showClusterInfo(ns){" in html
    assert "function onAuraClick(ns){" in html
    assert 'auraLayer.selectAll("path")' in html
    assert "d3.polygonHull(pts)" in html


def test_initial_view_setting_present_2d_and_3d(tmp_path, monkeypatch):
    """시작 화면 옵션(전체보기/최근 작업 노드, 2026-08-13 사용자 요청) — localStorage persist."""
    monkeypatch.setattr(B, "DIST", tmp_path)
    for html in (B.render([], []).read_text(encoding="utf-8"), B.render_3d([], []).read_text(encoding="utf-8")):
        assert 'id="initialViewSelect"' in html
        assert 'option value="fit"' in html
        assert 'option value="recent"' in html
        assert "function applyInitialView(){" in html
        assert 'localStorage.getItem(INITIAL_VIEW_KEY)' in html


def test_cluster_spacing_setting_present_2d_and_3d(tmp_path, monkeypatch):
    """군집 간격 옵션(2026-08-13 사용자 요청: "다른 군집 사이 거리가 너무 멀다, 옵션에서 조절
    가능하게"). 실측(fresh 시뮬레이션 400틱, 73노드/263엣지): charge -250→군집간 최소거리 294px,
    -350→673px, -520(기존 기본값)→745px, -700→1042px — 기본값을 -520에서 -350으로 낮추고
    좁게/보통/넓게 프리셋으로 사용자가 직접 조절 가능하게 한다."""
    monkeypatch.setattr(B, "DIST", tmp_path)
    for html in (B.render([], []).read_text(encoding="utf-8"), B.render_3d([], []).read_text(encoding="utf-8")):
        assert 'id="clusterSpacingSelect"' in html
        assert 'option value="narrow"' in html
        assert 'option value="normal"' in html
        assert 'option value="wide"' in html
        assert "CLUSTER_SPACING_CHARGE={narrow:-250,normal:-350,wide:-520}" in html
        assert ".force(\"charge\",d3.forceManyBody().strength(-520))" not in html, "고정 기본값으로 되돌아가면 안 됨"


def test_settings_panel_and_isolated_node_discovery_present_2d_and_3d(tmp_path, monkeypatch):
    monkeypatch.setattr(B, "DIST", tmp_path)
    for html in (B.render([], []).read_text(encoding="utf-8"), B.render_3d([], []).read_text(encoding="utf-8")):
        assert 'id="settingsToggle"' in html
        assert 'id="settingsOverlay"' in html
        assert html.count('id="initialViewSelect"') == 1
        assert html.count('id="clusterSpacingSelect"') == 1
        assert 'id="isolatedList"' in html
        assert "function renderIsolatedNodes()" in html
        assert "DATA.nodes.filter(n=>n.degree===0)" in html
        assert "closeSettingsPanel();goNode(n.id)" in html
        assert "function openSettingsPanel()" in html
        assert "closeFreqPanel();closeReviewPanel();closeSettingsPanel()" in html


def test_brand_controls_use_wrapping_flex_layout_in_2d_and_3d():
    for template in (B.HTML_TEMPLATE, B.HTML_3D):
        assert ".brand{display:flex;flex-wrap:wrap;" in template
        assert ".freq-toggle{margin:0;" in template
        assert ".freq-toggle{float:right;" not in template


# ── 복습 히트맵 + 골칫거리 노트(review.py의 lapses/.review_log.jsonl 소비 쪽) ──────────
def test_daily_review_counts_missing_file_returns_empty(tmp_path):
    assert B.daily_review_counts(tmp_path / "nope.jsonl") == {}


def test_daily_review_counts_aggregates_by_date(tmp_path):
    log = tmp_path / ".review_log.jsonl"
    log.write_text(
        '{"date": "2026-08-11", "term": "a", "path": "x", "quality": 5}\n'
        '{"date": "2026-08-11", "term": "b", "path": "y", "quality": 2}\n'
        '{"date": "2026-08-10", "term": "c", "path": "z", "quality": 4}\n',
        encoding="utf-8")
    assert B.daily_review_counts(log) == {"2026-08-11": 2, "2026-08-10": 1}


def test_daily_review_counts_skips_malformed_line_without_crashing(tmp_path, capsys):
    log = tmp_path / ".review_log.jsonl"
    log.write_text(
        '{"date": "2026-08-11", "term": "a", "path": "x", "quality": 5}\n'
        'this is not json\n'
        '{"date": "2026-08-11", "term": "b", "path": "y", "quality": 3}\n',
        encoding="utf-8")
    counts = B.daily_review_counts(log)
    assert counts == {"2026-08-11": 2}  # 손상된 줄 하나 건너뛰고 나머지는 정상 집계
    assert "손상된 줄" in capsys.readouterr().err


def test_daily_review_counts_ignores_blank_lines(tmp_path):
    log = tmp_path / ".review_log.jsonl"
    log.write_text('{"date": "2026-08-11", "term": "a", "path": "x", "quality": 5}\n\n\n',
                    encoding="utf-8")
    assert B.daily_review_counts(log) == {"2026-08-11": 1}


def test_build_graph_node_carries_ease_and_lapses_with_defaults():
    """옛 노트(lapses 필드 자체가 없던 시절 생성)도 기본값으로 안전하게 처리돼야 한다."""
    notes = [{
        "term": "old note", "aliases": [], "tags": ["x"], "links": [],
        "created": "2026-01-01", "review": {"reps": 2, "ease": 2.1},  # lapses 없음(옛 노트)
        "year": "2026", "week": "W01", "body": "", "path": "notes/2026/W01/old-note.md",
    }]
    nodes, edges, broken, isolated = B.build_graph(notes)
    assert nodes[0]["ease"] == 2.1
    assert nodes[0]["lapses"] == 0  # 없으면 0으로 강등


def test_build_graph_node_carries_explicit_lapses():
    notes = [{
        "term": "struggling note", "aliases": [], "tags": ["x"], "links": [],
        "created": "2026-01-01", "review": {"reps": 1, "ease": 1.5, "lapses": 4},
        "year": "2026", "week": "W01", "body": "", "path": "notes/2026/W01/struggling-note.md",
    }]
    nodes, edges, broken, isolated = B.build_graph(notes)
    assert nodes[0]["lapses"] == 4 and nodes[0]["ease"] == 1.5


def test_build_graph_assigns_component_ids_for_cluster_aura():
    """그래프 UI의 군집 오오라·클릭 확대 기능이 노드의 연결 성분(component)을 소비한다.
    A-B-C는 서로 연결(같은 component), D는 고립(다른 component)이어야 한다."""
    notes = [
        {"term": "A", "aliases": [], "tags": [], "links": ["B"], "created": "", "review": {},
         "year": "2026", "week": "W01", "body": "", "path": "a"},
        {"term": "B", "aliases": [], "tags": [], "links": ["C"], "created": "", "review": {},
         "year": "2026", "week": "W01", "body": "", "path": "b"},
        {"term": "C", "aliases": [], "tags": [], "links": [], "created": "", "review": {},
         "year": "2026", "week": "W01", "body": "", "path": "c"},
        {"term": "D", "aliases": [], "tags": [], "links": [], "created": "", "review": {},
         "year": "2026", "week": "W01", "body": "", "path": "d"},
    ]
    nodes, edges, broken, isolated = B.build_graph(notes)
    by_id = {n["id"]: n for n in nodes}
    assert by_id["A"]["component"] == by_id["B"]["component"] == by_id["C"]["component"]
    assert by_id["D"]["component"] != by_id["A"]["component"]


def test_render_2d_embeds_review_log_and_review_panel(tmp_path, monkeypatch):
    monkeypatch.setattr(B, "DIST", tmp_path)
    out = B.render([], [], review_log={"2026-08-11": 3})
    html = out.read_text(encoding="utf-8")
    assert "__REVIEW_LOG__" not in html  # 플레이스홀더가 안 남아있어야 함
    assert '{"2026-08-11": 3}' in html
    assert 'id="reviewToggle"' in html and 'id="reviewOverlay"' in html
    assert "function renderHeatmap(){" in html
    assert "function renderStruggling(){" in html


def test_render_3d_embeds_review_log_and_review_panel(tmp_path, monkeypatch):
    monkeypatch.setattr(B, "DIST", tmp_path)
    out = B.render_3d([], [], review_log={"2026-08-11": 3})
    html = out.read_text(encoding="utf-8")
    assert "__REVIEW_LOG__" not in html
    assert '{"2026-08-11": 3}' in html
    assert 'id="reviewToggle"' in html and 'id="reviewOverlay"' in html


def test_render_defaults_to_reading_real_review_log_when_not_passed(tmp_path, monkeypatch):
    """review_log 인자를 안 주면 daily_review_counts()를 스스로 호출한다 — REVIEW_LOG를 tmp_path로
    몽키패치해 실제 프로젝트의 .review_log.jsonl을 절대 건드리지 않는지 확인(H-1 이후 관례)."""
    monkeypatch.setattr(B, "DIST", tmp_path)
    monkeypatch.setattr(B, "REVIEW_LOG", tmp_path / ".review_log.jsonl")  # 존재하지 않음 -> {}
    out = B.render([], [])
    html = out.read_text(encoding="utf-8")
    # M-Web WEB-004: graph-2d.js now reads window.MKD_REVIEW_LOG (set by a bootstrap <script>)
    # instead of a text-substituted literal, so the same file loads unmodified in the web app too.
    assert "window.MKD_REVIEW_LOG={};" in html
    assert "const REVIEW_LOG = window.MKD_REVIEW_LOG;" in html


def test_keyword_graph_excludes_singletons_and_is_bipartite():
    notes = [
        {"term": "A", "tags": ["llm", "only"], "aliases": [], "links": [], "created": "", "review": {}, "year": "2026", "week": "W01", "body": "", "path": "a"},
        {"term": "B", "tags": ["llm"], "aliases": [], "links": [], "created": "", "review": {}, "year": "2026", "week": "W01", "body": "", "path": "b"},
    ]
    kn, kl = B.build_keyword_graph(notes)
    assert [n["id"] for n in kn] == ["keyword:llm"]
    assert len(kl) == 2 and all(e["source"] == "keyword:llm" for e in kl)


def test_keyword_graph_excludes_management_tags():
    """일자/회고 같은 관리용 태그는 keywords.py의 백필 어휘에서도 제외되는데(MANAGEMENT_TAGS),
    build_keyword_graph가 이 목록을 공유하지 않으면 실 볼트에서 '키워드:일자' 같은 죽은 노드가
    새어나온다(2026-08-12 실측으로 발견) — 같은 상수를 재사용해 막는다."""
    notes = [
        {"term": "A", "tags": ["일자", "llm"], "aliases": [], "links": [], "created": "", "review": {}, "year": "2026", "week": "W01", "body": "", "path": "a"},
        {"term": "B", "tags": ["일자", "llm"], "aliases": [], "links": [], "created": "", "review": {}, "year": "2026", "week": "W01", "body": "", "path": "b"},
    ]
    kn, kl = B.build_keyword_graph(notes)
    assert [n["id"] for n in kn] == ["keyword:llm"]


def test_keyword_graph_data_and_mode_toggle_embedded_2d_and_3d(tmp_path, monkeypatch):
    monkeypatch.setattr(B, "DIST", tmp_path)
    for html in (B.render([], []).read_text(encoding="utf-8"), B.render_3d([], []).read_text(encoding="utf-8")):
        assert '"keywordNodes": []' in html
        assert '"keywordLinks": []' in html
        assert 'id="graphModeToggle"' in html
        assert "function toggleGraphMode()" in html
        assert "DATA.keywordNodes" in html and "DATA.keywordLinks" in html


# ── M-Web WEB-004: graph-2d.js/graph-3d.js were extracted out of build.py's Python string
# templates into standalone files (web/graph-2d.js, web/graph-3d.js) so the web app can load
# the exact same rendering code, with only the DATA source differing. ──────────────────────
def test_graph_js_files_are_shared_between_static_build_and_web_app():
    """web/graph-2d.js·web/graph-3d.js가 실제로 존재하고, Python 빌드가 읽는 파일과 동일한
    경로를 가리키는지 확인 — 두 갈래로 갈라져 나중에 몰래 달라지는 걸 막는다."""
    assert B.GRAPH_2D_JS == B.ROOT / "web" / "graph-2d.js"
    assert B.GRAPH_3D_JS == B.ROOT / "web" / "graph-3d.js"
    assert B.GRAPH_2D_JS.exists() and B.GRAPH_3D_JS.exists()
    for path in (B.GRAPH_2D_JS, B.GRAPH_3D_JS):
        text = path.read_text(encoding="utf-8")
        # window.MKD_DATA/MKD_REVIEW_LOG (not the old __DATA__ text-placeholder) so the file
        # loads unmodified via a plain <script src> in the web app -- no runtime substitution.
        assert "const DATA = window.MKD_DATA;" in text
        assert "const REVIEW_LOG = window.MKD_REVIEW_LOG;" in text
        assert "__DATA__" not in text
        assert "__REVIEW_LOG__" not in text


def test_render_bootstrap_does_not_nest_script_tags(tmp_path, monkeypatch):
    """2026-08-14 실측으로 발견한 버그: DATA 부트스트랩을 자체 <script>...</script>로 감싸서
    HTML_TEMPLATE의 이미 열려있는 <script> 안에 끼워넣었더니 script 태그가 중첩되며 브라우저가
    첫 </script>에서 조기 종료 — "Unexpected token '<'"로 그래프 전체가 깨졌다(실 브라우저에서
    직접 재현·확인). 부트스트랩은 <script> 태그 없이 순수 JS 구문만 담아야 한다."""
    monkeypatch.setattr(B, "DIST", tmp_path)
    for html in (B.render([], []).read_text(encoding="utf-8"), B.render_3d([], []).read_text(encoding="utf-8")):
        assert "window.MKD_DATA=" in html
        assert "<script>window.MKD_DATA=" not in html, "부트스트랩이 자체 <script> 태그를 가지면 안 됨(중첩 버그)"
        script_bodies = html.split("<script>")[1:]
        for body in script_bodies:
            content = body.split("</script>", 1)[0]
            assert "<script>" not in content, "중첩된 <script> 태그 발견"
