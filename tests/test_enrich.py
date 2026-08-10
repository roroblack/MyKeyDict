"""enrich.py (M-Import-AI provider 인터페이스, IMPAI-001) 단위 검증.

실제 모델 로드·네트워크 호출은 하지 않는다(단위 테스트는 빠르고 결정적이어야 함) — 대신
sentence_transformers/urllib.request 를 가짜로 바꿔치기해서 "모델/네트워크가 있을 때"와
"없을 때" 양쪽 경로가 예외 없이 옳게 동작하는지 확인한다(H-3). 실제 KURE-v1·x600 Ollama 로는
IMPAI-002/003에서 실데이터로 검증한다(H-1).
"""
import io
import json
import sys
import types
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import enrich as E  # noqa: E402


def _json_resp(payload):
    """urllib.request.urlopen()이 반환하는 컨텍스트매니저 흉내 — BytesIO는 자체적으로 지원."""
    return io.BytesIO(json.dumps(payload).encode("utf-8"))


# ── EmbedProvider ──────────────────────────────────────────────
def test_embed_provider_unavailable_without_package(monkeypatch):
    monkeypatch.setitem(sys.modules, "sentence_transformers", None)
    p = E.EmbedProvider()
    assert p.available() is False
    assert p.embed(["텍스트"]) is None


def test_embed_provider_unavailable_on_load_error(monkeypatch):
    stub = types.ModuleType("sentence_transformers")

    class Boom:
        def __init__(self, *a, **k):
            raise RuntimeError("network unreachable")

    stub.SentenceTransformer = Boom
    monkeypatch.setitem(sys.modules, "sentence_transformers", stub)
    p = E.EmbedProvider()
    assert p.available() is False
    assert p.embed(["x"]) is None


def test_embed_provider_calls_model_encode(monkeypatch):
    calls = {}

    class FakeModel:
        def __init__(self, name):
            calls["name"] = name

        def encode(self, texts, normalize_embeddings=True):
            calls["texts"] = texts
            calls["normalize"] = normalize_embeddings
            return "FAKE_EMBEDDINGS"

    stub = types.ModuleType("sentence_transformers")
    stub.SentenceTransformer = FakeModel
    monkeypatch.setitem(sys.modules, "sentence_transformers", stub)

    p = E.EmbedProvider(model_name="test-model")
    assert p.available() is True
    result = p.embed(["a", "b"])
    assert result == "FAKE_EMBEDDINGS"
    assert calls == {"name": "test-model", "texts": ["a", "b"], "normalize": True}


def test_embed_provider_load_attempted_only_once(monkeypatch):
    """모델 로드 실패 후 재호출해도 매번 다시 로드를 시도하지 않는다(반복 실패 시 매번 느린 재시도 방지)."""
    attempts = {"n": 0}

    class Boom:
        def __init__(self, *a, **k):
            attempts["n"] += 1
            raise RuntimeError("no network")

    stub = types.ModuleType("sentence_transformers")
    stub.SentenceTransformer = Boom
    monkeypatch.setitem(sys.modules, "sentence_transformers", stub)

    p = E.EmbedProvider()
    p.available()
    p.available()
    p.embed(["x"])
    assert attempts["n"] == 1


# ── LLMProvider ───────────────────────────────────────────────
def test_llm_provider_unavailable_when_health_check_fails(monkeypatch):
    def fake_urlopen(req, timeout=None):
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(E.urllib.request, "urlopen", fake_urlopen)
    p = E.LLMProvider()
    assert p.available() is False
    assert p.shorten_term("아무 제목") is None
    assert p.draft_definition("아무 term", "context") is None


def test_llm_provider_shorten_term_parses_chat_response(monkeypatch):
    def fake_urlopen(req, timeout=None):
        if req.full_url.endswith("/api/version"):
            return _json_resp({"version": "0.31.1"})
        if req.full_url.endswith("/api/chat"):
            return _json_resp({"message": {"content": "머신러닝 모델 학습"}})
        raise AssertionError(f"unexpected url: {req.full_url}")

    monkeypatch.setattr(E.urllib.request, "urlopen", fake_urlopen)
    p = E.LLMProvider()
    assert p.available() is True
    term = p.shorten_term("파이썬 머신러닝 분석: model.fit() 한 줄은 무엇을 정하는가")
    assert term == "머신러닝 모델 학습"


def test_llm_provider_shorten_term_strips_quotes_and_extra_lines(monkeypatch):
    def fake_urlopen(req, timeout=None):
        if req.full_url.endswith("/api/version"):
            return _json_resp({"version": "x"})
        return _json_resp({"message": {"content": '"머신러닝 학습"\n(추가 설명 라인)'}})

    monkeypatch.setattr(E.urllib.request, "urlopen", fake_urlopen)
    p = E.LLMProvider()
    assert p.shorten_term("아무 제목") == "머신러닝 학습"


def test_llm_provider_uses_chat_endpoint_not_generate(monkeypatch):
    """D-AI-5: gemma4:e4b 는 /api/generate 로 보내면 지시를 무시한다(Modelfile TEMPLATE 오버라이드,
    실측으로 확인) — 반드시 /api/chat 을 써야 한다."""
    called_paths = []

    def fake_urlopen(req, timeout=None):
        called_paths.append(req.full_url)
        if req.full_url.endswith("/api/version"):
            return _json_resp({"version": "x"})
        return _json_resp({"message": {"content": "ok"}})

    monkeypatch.setattr(E.urllib.request, "urlopen", fake_urlopen)
    p = E.LLMProvider()
    p.shorten_term("제목")
    assert any(u.endswith("/api/chat") for u in called_paths)
    assert not any(u.endswith("/api/generate") for u in called_paths)


def test_llm_provider_encodes_korean_body_as_utf8(monkeypatch):
    """D-AI-4 회귀: 셸 문자열 보간이 아니라 반드시 UTF-8 바이트로 직접 인코딩해서 보내야 한다
    (curl -d '...' 로 한글을 넘기면 Windows 콘솔 코드페이지 때문에 mojibake 됨 — 실측으로 확인)."""
    captured = {}

    def fake_urlopen(req, timeout=None):
        if req.full_url.endswith("/api/version"):
            return _json_resp({"version": "x"})
        captured["body"] = req.data
        captured["content_type"] = req.headers.get("Content-type", "")
        return _json_resp({"message": {"content": "ok"}})

    monkeypatch.setattr(E.urllib.request, "urlopen", fake_urlopen)
    p = E.LLMProvider()
    p.shorten_term("한글 테스트 제목: 콜론도 포함")

    decoded = json.loads(captured["body"].decode("utf-8"))
    assert "한글 테스트 제목: 콜론도 포함" in decoded["messages"][0]["content"]
    assert "utf-8" in captured["content_type"].lower()


def test_llm_provider_chat_exception_returns_none_not_raise(monkeypatch):
    def fake_urlopen(req, timeout=None):
        if req.full_url.endswith("/api/version"):
            return _json_resp({"version": "x"})
        raise urllib.error.URLError("timed out")

    monkeypatch.setattr(E.urllib.request, "urlopen", fake_urlopen)
    p = E.LLMProvider()
    assert p.shorten_term("제목") is None


def test_llm_provider_draft_definition(monkeypatch):
    def fake_urlopen(req, timeout=None):
        if req.full_url.endswith("/api/version"):
            return _json_resp({"version": "x"})
        return _json_resp({"message": {"content": "정의 초안 문장."}})

    monkeypatch.setattr(E.urllib.request, "urlopen", fake_urlopen)
    p = E.LLMProvider()
    assert p.draft_definition("term", "context") == "정의 초안 문장."
