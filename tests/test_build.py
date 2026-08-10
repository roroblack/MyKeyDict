"""build.py 회귀 검증.

주로 3D 벤더 번들 조합 버그(2026-08-10, 실사용자 보고로 발견)의 재발 방지용.
build.py의 나머지(2D 파싱/그래프 구성)는 기존에 test_notegen.py의 통합 테스트가 이미 다룬다.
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
