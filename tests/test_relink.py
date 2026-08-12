"""relink.py의 파일 격리·대칭성·idempotency 회귀 테스트."""
import sys
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import relink as R  # noqa: E402


class _FakeEmbedProvider:
    def __init__(self, vectors):
        self.vectors = np.array(vectors, dtype=float)

    def available(self):
        return True

    def embed(self, texts):
        assert len(list(texts)) == len(self.vectors)
        return self.vectors


class _Unavailable:
    def available(self):
        return False


def _write(path, term, definition, *, topic=None, links=None, body_extra=""):
    meta = {"term": term, "links": links or []}
    if topic is not None:
        meta["topic"] = topic
    fm = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False).strip()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\n{fm}\n---\n\n## 정의\n{definition}\n{body_extra}", encoding="utf-8")


def test_threshold_topic_and_manual_links_are_respected(tmp_path):
    notes = tmp_path / "notes"
    _write(notes / "a.md", "A", "same meaning")
    _write(notes / "b.md", "B", "same meaning", topic="one")
    _write(notes / "c.md", "C", "same meaning", topic="one")
    _write(notes / "d.md", "D", "different", links=["A"])
    # A-B is above threshold but B-C is skipped by same topic; A-D is suppressed manually.
    provider = _FakeEmbedProvider([[1, 0], [0.8, 0.6], [0.8, 0.6], [0, 1]])
    plan = R.plan_relink(notes, provider)
    assert [(a, b) for a, b, _ in plan["pairs"]] == [("A", "B"), ("A", "C")]
    assert len(plan["updates"]) == 3


def test_symmetric_write_and_marker_replacement_are_idempotent(tmp_path):
    notes = tmp_path / "notes"
    a = notes / "a.md"
    b = notes / "b.md"
    _write(a, "A", "same", body_extra="\n<!-- relink:start -->\n## 관련 (자동)\n- [[Old]]\n<!-- relink:end -->\n")
    _write(b, "B", "same")
    provider = _FakeEmbedProvider([[1, 0], [0.9, 0.435]])
    plan = R.do_relink(notes, provider)
    assert "- [[B]]" in a.read_text(encoding="utf-8")
    assert "Old" not in a.read_text(encoding="utf-8")
    assert "- [[A]]" in b.read_text(encoding="utf-8")
    before = {p: p.read_bytes() for p in (a, b)}
    plan2 = R.do_relink(notes, provider)
    assert plan2["updates"] == []
    assert {p: p.read_bytes() for p in (a, b)} == before


def test_custom_sim_threshold_is_injected(tmp_path):
    notes = tmp_path / "notes"
    _write(notes / "a.md", "A", "same")
    _write(notes / "b.md", "B", "same")
    provider = _FakeEmbedProvider([[1, 0], [0.8, 0.6]])

    high = R.plan_relink(notes, provider, sim_threshold=0.81)
    low = R.plan_relink(notes, provider, sim_threshold=0.80)

    assert high["pairs"] == []
    assert [(a, b) for a, b, _ in low["pairs"]] == [("A", "B")]


def test_provider_fallbacks_and_empty_vault_do_not_write(tmp_path):
    notes = tmp_path / "notes"
    assert R.plan_relink(notes, None)["updates"] == []
    assert R.plan_relink(notes, _Unavailable())["updates"] == []
    _write(notes / "a.md", "A", "one")
    assert R.plan_relink(notes, None)["updates"] == []


def test_cli_dry_run_does_not_write(tmp_path, monkeypatch, capsys):
    notes = tmp_path / "notes"
    _write(notes / "a.md", "A", "same")
    _write(notes / "b.md", "B", "same")
    monkeypatch.setattr(R, "NOTES", notes)
    monkeypatch.setattr(R.EN, "EmbedProvider", lambda: _FakeEmbedProvider([[1, 0], [0.9, 0.435]]))
    monkeypatch.setattr(sys, "argv", ["relink", "--dry-run", "--no-commit"])
    before = {p: p.read_bytes() for p in notes.glob("*.md")}
    R.main()
    assert "dry-run" in capsys.readouterr().out
    assert {p: p.read_bytes() for p in notes.glob("*.md")} == before
