import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import keywords as K  # noqa: E402


def write_note(root, name, term, tags, definition, extra=""):
    p = root / name
    p.write_text("---\n" + f"term: {term}\ntags: {tags}\n" + "---\n## 정의\n" + definition + "\n## 연결\n" + extra, encoding="utf-8")
    return p


def test_title_definition_and_wikilink_rules(tmp_path):
    notes = tmp_path / "notes"; notes.mkdir()
    write_note(notes, "a.md", "LLM 입문", "[mysql]", "짧은 정의")
    write_note(notes, "b.md", "B", "[llm]", "llm 기반 시스템. llm 모델.", "- [[LLM 입문]]")
    write_note(notes, "c.md", "C", "[llm]", "한 번만 llm.", "- [[LLM 입문]]")
    plan = K.plan_backfill(notes)
    assert [x[2] for x in plan["updates"]] == [["llm"]]


def test_embedding_threshold_injected(tmp_path):
    notes = tmp_path / "notes"; notes.mkdir()
    write_note(notes, "a.md", "A", "[llm]", "llm llm")
    write_note(notes, "b.md", "B", "[llm]", "llm llm")
    write_note(notes, "c.md", "C", "[other]", "unrelated")

    class Provider:
        def available(self): return True
        def embed(self, texts): return np.array([[1., 0.], [1., 0.], [.8, .6]])

    high = K.plan_backfill(notes, Provider(), embed_threshold=.95)
    assert not any(path.name == "c.md" and "llm" in tags for path, _, tags in high["updates"])
    low = K.plan_backfill(notes, Provider(), embed_threshold=.5)
    assert any(path.name == "c.md" and "llm" in tags for path, _, tags in low["updates"])


def test_embedding_skips_keyword_when_too_broad(tmp_path):
    """실측(2026-08-12, 73노트 실 볼트): llm/react/transformer는 embedding 보완이 1~4%만
    추가했지만 ml/dl/nlp/numpy는 18~49%를 쓸어담았다 — vault 대부분이 관련 있어 보이는
    넓은 우산 개념일수록 centroid의 변별력이 사라진다는 신호. 한 키워드의 embedding 추가가
    상한을 넘으면(기본 8개) 그 키워드는 전부 스킵하고 규칙 기반 태그만 유지한다(일부만
    자르면 오히려 더 자의적이라 전부-적용 또는 전부-스킵만 허용)."""
    notes = tmp_path / "notes"; notes.mkdir()
    write_note(notes, "seed_a.md", "A", "[llm]", "llm llm")
    write_note(notes, "seed_b.md", "B", "[llm]", "llm llm")
    for i in range(5):
        write_note(notes, f"other{i}.md", f"O{i}", "[other]", "unrelated")

    class Provider:
        def available(self): return True
        def embed(self, texts):
            # seed_a, seed_b, other0..4 — 전부 centroid와 유사도 1.0(임계값 통과)이 되도록
            return np.array([[1., 0.]] * len(texts))

    capped = K.plan_backfill(notes, Provider(), embed_threshold=.5, max_embed_additions=3)
    assert not any(path.name.startswith("other") and "llm" in tags for path, _, tags in capped["updates"])

    uncapped = K.plan_backfill(notes, Provider(), embed_threshold=.5, max_embed_additions=10)
    assert sum(path.name.startswith("other") and "llm" in tags for path, _, tags in uncapped["updates"]) == 5


def test_backfill_idempotent(tmp_path):
    notes = tmp_path / "notes"; notes.mkdir()
    write_note(notes, "a.md", "LLM", "[llm]", "x")
    write_note(notes, "b.md", "B", "[llm]", "llm llm")
    K.do_backfill(notes)
    assert K.plan_backfill(notes)["updates"] == []
