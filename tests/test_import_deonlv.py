"""import_deonlv.py (M-Import CLI, IMP-004) 단위 검증.

CLI 배선(--src 재귀 순회 → extract/notegen 오케스트레이션 → 커밋)을 합성 소스 트리로 검증한다.
실제 DeonLv 데이터로는 이미 실행 확인했다(H-1, HISTORY 2026-08-06 IMP-004 참조) — 여기서는
회귀 잠금(H-4)과 배선 자체(인자 파싱, 재귀 순회, index.html 유무)에 집중한다.
"""
import sys
from pathlib import Path

import numpy as np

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


# ── M-Import-AI (IMPAI-001~003): apply_layer1_embed / apply_layer2_llm ──────
# 실제 KURE-v1·x600 Ollama 는 이미 enrich.py 단에서 실데이터로 검증했다(H-1). 여기선 순수 로직
# (임계값 비교·범주/링크 병합·term 축약·강제 no-commit)을 가짜 provider로 빠르고 결정적으로 잠근다.

class _FakeEmbedProvider:
    """embed()가 post 순서 그대로 미리 정한 벡터를 돌려주는 가짜 — 텍스트 내용은 무시."""

    def __init__(self, matrix):
        self._matrix = np.array(matrix, dtype=float)

    def available(self):
        return True

    def embed(self, texts):
        assert len(texts) == len(self._matrix)
        return self._matrix


class _UnavailableProvider:
    def available(self):
        return False


class _FakeLLMProvider:
    def __init__(self, mapping):
        self._mapping = mapping  # 원제목 -> 축약 결과(없으면 .get()이 None)

    def available(self):
        return True

    def shorten_term(self, title):
        return self._mapping.get(title)


def _epost(term, topic, category=None, definition=None):
    return {
        "term": term, "definition": definition or f"{term} 정의", "topic": topic,
        "category": category, "tags": [category, topic] if category else [topic],
        "created": "2026-05-27", "source": "deonlv", "origin": f"{term}.html", "url": None,
    }


def test_apply_layer1_embed_unavailable_leaves_posts_unchanged():
    posts = [_epost("A", "ml")]
    summary = I.apply_layer1_embed(posts, _UnavailableProvider())
    assert summary["applied"] is False
    assert posts[0]["category"] is None


def test_apply_layer1_embed_infers_category_from_similar_categorized_post():
    posts = [_epost("A", "ml", category="일자"), _epost("B", "ml")]  # B는 범주 없음(index.html 미등재)
    provider = _FakeEmbedProvider([[1.0, 0.0], [0.99, 0.14]])  # 코사인 유사도 매우 높음(threshold=0.5 훌쩍 넘음)
    summary = I.apply_layer1_embed(posts, provider)
    assert summary["applied"] is True
    assert summary["categorized"] == 1
    assert posts[1]["category"] == "일자"
    assert posts[1]["tags"] == ["일자", "ml"]


def test_apply_layer1_embed_skips_category_inference_below_threshold():
    posts = [_epost("A", "ml", category="일자"), _epost("B", "mysql")]
    provider = _FakeEmbedProvider([[1.0, 0.0], [0.0, 1.0]])  # 유사도 0(수직) — threshold 아래
    summary = I.apply_layer1_embed(posts, provider)
    assert summary["categorized"] == 0
    assert posts[1]["category"] is None


def test_apply_layer1_embed_links_similar_posts_across_different_topics():
    posts = [_epost("A", "ml", category="일자"), _epost("B", "mysql", category="일자")]
    provider = _FakeEmbedProvider([[1.0, 0.0], [0.99, 0.14]])  # topic 다르지만 유사도 높음
    summary = I.apply_layer1_embed(posts, provider)
    assert summary["linked"] == 1
    assert posts[0]["ai_links"] == ["B"]
    assert posts[1]["ai_links"] == ["A"]


def test_apply_layer1_embed_no_extra_link_when_same_topic_already():
    posts = [_epost("A", "ml", category="일자"), _epost("B", "ml", category="일자")]
    provider = _FakeEmbedProvider([[1.0, 0.0], [0.99, 0.14]])  # 유사하지만 이미 같은 topic
    summary = I.apply_layer1_embed(posts, provider)
    assert summary["linked"] == 0  # topic 링크가 이미 처리 — ai_links로 중복 안 만듦
    assert "ai_links" not in posts[0]


def test_apply_layer2_llm_unavailable_leaves_term_unchanged():
    posts = [_epost("Original Long Title", "ml")]
    summary = I.apply_layer2_llm(posts, _UnavailableProvider())
    assert summary["applied"] is False
    assert posts[0]["term"] == "Original Long Title"
    assert "aliases" not in posts[0]


def test_apply_layer2_llm_shortens_term_and_preserves_alias():
    posts = [_epost("Original Long Title", "ml")]
    provider = _FakeLLMProvider({"Original Long Title": "Short Title"})
    summary = I.apply_layer2_llm(posts, provider)
    assert summary["shortened"] == 1
    assert posts[0]["term"] == "Short Title"
    assert posts[0]["aliases"] == ["Original Long Title"]


def test_apply_layer2_llm_keeps_term_when_llm_returns_none():
    posts = [_epost("Original Long Title", "ml")]
    provider = _FakeLLMProvider({})  # .get() -> None (호출 실패로 가정)
    summary = I.apply_layer2_llm(posts, provider)
    assert summary["shortened"] == 0
    assert posts[0]["term"] == "Original Long Title"
    assert "aliases" not in posts[0]


def test_apply_layer2_llm_keeps_term_when_llm_echoes_same_text():
    posts = [_epost("Short", "ml")]
    provider = _FakeLLMProvider({"Short": "Short"})
    summary = I.apply_layer2_llm(posts, provider)
    assert summary["shortened"] == 0


def test_main_enrich_llm_forces_no_commit_when_term_changed(tmp_path, monkeypatch, capsys):
    """I-6: 생성 LLM이 실제로 뭔가 바꾸면 이번 실행은 자동 커밋을 강제로 끄고 경고를 남긴다."""
    src = _make_src(tmp_path)
    monkeypatch.setattr(V, "ROOT", tmp_path)
    monkeypatch.setattr(G, "NOTES", tmp_path / "notes")
    monkeypatch.setattr(I.EN, "LLMProvider", lambda: _FakeLLMProvider({
        "파이썬 분석: model.fit()": "짧은 제목",
    }))
    monkeypatch.setattr(sys, "argv", ["prog", "--src", str(src), "--enrich", "llm"])
    I.main()
    err = capsys.readouterr().err
    assert "자동 커밋을 끈다" in err
    written = list((tmp_path / "notes").rglob("*.md"))
    contents = " ".join(p.read_text(encoding="utf-8") for p in written)
    assert "짧은 제목" in contents
