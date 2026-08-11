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
