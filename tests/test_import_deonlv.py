"""import_deonlv.py (M-Import CLI, IMP-004) 단위 검증.

CLI 배선(--src 재귀 순회 → extract/notegen 오케스트레이션 → 커밋)을 합성 소스 트리로 검증한다.
실제 DeonLv 데이터로는 이미 실행 확인했다(H-1, HISTORY 2026-08-06 IMP-004 참조) — 여기서는
회귀 잠금(H-4)과 배선 자체(인자 파싱, 재귀 순회, index.html 유무)에 집중한다.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import import_deonlv as I  # noqa: E402
import vault as V  # noqa: E402
import notegen as G  # noqa: E402

INDEX_HTML = """<!DOCTYPE html><html><body>
<h2 class="grp">일자별 학습 기록<span class="cnt">1편</span></h2>
<li class="day"><span class="tag">일자</span><a href="day0527_ml_intro.html">글1</a></li>
<h2 class="grp">개념·기타<span class="cnt">1편</span></h2>
<li class="misc"><span class="tag">기타</span><a href="abstraction.html">글2</a></li>
</body></html>"""


def _post_html(title, desc):
    return (f'<html><head><meta property="og:title" content="{title}">'
            f'<meta name="description" content="{desc}"></head><body></body></html>')


def _make_src(tmp_path, *, with_index=True):
    src = tmp_path / "src"
    (src / ".blog" / "ml").mkdir(parents=True)
    (src / ".blog" / "python").mkdir(parents=True)
    if with_index:
        (src / "index.html").write_text(INDEX_HTML, encoding="utf-8")
    (src / ".blog" / "ml" / "day0527_ml_intro.html").write_text(
        _post_html("파이썬 분석: model.fit()", "ml 정의"), encoding="utf-8")
    (src / ".blog" / "ml" / "day0527_ml_intro_base64.html").write_text(
        _post_html("base64 변형", "무시돼야 함"), encoding="utf-8")
    (src / ".blog" / "python" / "abstraction.html").write_text(
        _post_html("추상화 분석", "abstraction 정의"), encoding="utf-8")
    return src


# ── arg() 헬퍼 ────────────────────────────────────────────────
def test_arg_returns_value_and_default(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["prog", "--src", "sources/DeonLv"])
    assert I.arg("--src") == "sources/DeonLv"
    assert I.arg("--repo-url", "default") == "default"


# ── collect_posts: 재귀 순회 + skip + 범주 매핑 ────────────────
def test_collect_posts_recursive_and_category_mapping(tmp_path):
    src = _make_src(tmp_path)
    posts, skipped = I.collect_posts(src)
    terms = {p["origin"]: p for p in posts}
    assert "day0527_ml_intro.html" in terms
    assert "abstraction.html" in terms
    # _base64 변형은 should_skip 이 걸러서 posts 에 없어야 한다
    assert "day0527_ml_intro_base64.html" not in terms
    assert terms["day0527_ml_intro.html"]["tags"] == ["일자", "ml"]
    assert terms["abstraction.html"]["tags"] == ["기타", "abstraction"]


def test_collect_posts_url_uses_relative_path_with_subfolder(tmp_path):
    src = _make_src(tmp_path)
    posts, _ = I.collect_posts(src, repo_url="https://github.com/x/y", branch="main")
    p = next(p for p in posts if p["origin"] == "day0527_ml_intro.html")
    assert p["url"] == "https://github.com/x/y/blob/main/.blog/ml/day0527_ml_intro.html"


def test_collect_posts_missing_index_html_warns_and_omits_category(tmp_path, capsys):
    src = _make_src(tmp_path, with_index=False)
    posts, _ = I.collect_posts(src)
    assert all(len(p["tags"]) == 1 for p in posts)  # 범주 없이 주제만
    assert "index.html" in capsys.readouterr().err


# ── main(): dry-run 은 파일을 안 쓴다 ────────────────────────────
def test_main_dry_run_writes_nothing(tmp_path, monkeypatch):
    src = _make_src(tmp_path)
    monkeypatch.setattr(V, "ROOT", tmp_path)
    monkeypatch.setattr(G, "NOTES", tmp_path / "notes")
    monkeypatch.setattr(sys, "argv", ["prog", "--src", str(src), "--dry-run"])
    I.main()
    notes_dir = tmp_path / "notes"
    written = list(notes_dir.rglob("*.md")) if notes_dir.exists() else []
    assert written == []


# ── main(): 실제 실행 + 재실행 idempotent ─────────────────────────
def test_main_real_run_then_idempotent_rerun(tmp_path, monkeypatch, capsys):
    src = _make_src(tmp_path)
    monkeypatch.setattr(V, "ROOT", tmp_path)
    monkeypatch.setattr(G, "NOTES", tmp_path / "notes")

    monkeypatch.setattr(sys, "argv", ["prog", "--src", str(src), "--no-commit"])
    I.main()
    written_first = list((tmp_path / "notes").rglob("*.md"))
    assert len(written_first) == 2  # base64 변형 제외 2개(ml_intro, abstraction)

    monkeypatch.setattr(sys, "argv", ["prog", "--src", str(src), "--no-commit"])
    I.main()
    out = capsys.readouterr().out
    assert "생성 0" in out
    written_second = list((tmp_path / "notes").rglob("*.md"))
    assert len(written_second) == 2  # 재작성 없이 그대로


def test_main_exits_when_src_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["prog", "--src", str(tmp_path / "no-such-dir")])
    try:
        I.main()
        assert False, "존재하지 않는 --src 에서 종료돼야 함"
    except SystemExit:
        pass


def test_main_exits_when_no_posts_found(tmp_path, monkeypatch):
    empty_src = tmp_path / "empty_src"
    empty_src.mkdir()
    monkeypatch.setattr(sys, "argv", ["prog", "--src", str(empty_src)])
    try:
        I.main()
        assert False, "글이 하나도 없으면 종료돼야 함"
    except SystemExit:
        pass
