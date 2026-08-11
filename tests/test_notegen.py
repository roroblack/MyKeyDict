"""notegen.py (M-Import 노트 생성기, IMP-003) 단위 검증.

extract.py 가 만드는 post dict 형태를 그대로 흉내 낸 합성 데이터로 검증한다.
plan_M-Import_20260706_1011.md §5-6 의 계약(idempotent·dedupe·provenance·링크)을 잠근다.
"""
import datetime
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import notegen as G  # noqa: E402
import vault as V  # noqa: E402

FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)


def _parse(content):
    m = FM_RE.match(content)
    assert m, "frontmatter 구분자(---)를 못 찾음"
    return yaml.safe_load(m.group(1)), m.group(2)


def _post(term, topic, created="2026-05-27", **extra):
    p = {
        "term": term,
        "definition": f"{term} 의 정의.",
        "topic": topic,
        "tags": [topic],
        "created": created,
        "source": "deonlv",
        "origin": f"{term}.html",
        "url": None,
    }
    p.update(extra)
    return p


# ── build_links: 같은 topic 끼리만 연결 ──────────────────────────
def test_build_links_same_topic_only():
    posts = [_post("A", "ml"), _post("B", "ml"), _post("C", "mysql")]
    links = G.build_links(posts)
    assert set(links["A"]) == {"B"}
    assert set(links["B"]) == {"A"}
    assert links["C"] == []


# ── build_links: ai_links(M-Import-AI IMPAI-002) 병합 ────────────
def test_build_links_merges_ai_links_across_different_topics():
    posts = [
        _post("A", "ml", ai_links=["C"]),
        _post("B", "ml"),
        _post("C", "mysql"),
    ]
    links = G.build_links(posts)
    assert set(links["A"]) == {"B", "C"}  # 같은 topic(B) + ai_links(C) 둘 다
    # ai_links는 A만 선언했으므로 단방향 — C는 A를 링크하지 않는다(대칭화는 호출부 몫, 여기선 안 함).
    assert links["C"] == []


def test_build_links_ai_links_missing_is_backward_compatible():
    """ai_links 필드 자체가 없는 기존 post dict(하위호환)도 그대로 동작해야 한다."""
    posts = [_post("A", "ml"), _post("B", "mysql")]
    assert "ai_links" not in posts[0]
    links = G.build_links(posts)
    assert links["A"] == []
    assert links["B"] == []


def test_build_links_ai_links_dedupes_against_same_topic():
    """같은 글이 topic으로도 이미 링크됐는데 ai_links에도 또 있으면 중복 없이 한 번만."""
    posts = [_post("A", "ml", ai_links=["B"]), _post("B", "ml")]
    links = G.build_links(posts)
    assert links["A"] == ["B"]


# ── render_note: YAML 안전성 (new.py 회귀와 동일한 함정) ──────────
def test_render_note_survives_colon_in_term():
    term = "파이썬 머신러닝 분석: model.fit() 한 줄"
    post = _post(term, "ml")
    content = G.render_note(post, [])
    meta, body = _parse(content)
    assert meta["term"] == term
    assert "## 정의" in body


def test_render_note_provenance_fields():
    post = _post("A", "ml", url="https://github.com/roroblack/DeonLv/blob/main/.blog/ml/a.html")
    meta, _ = _parse(G.render_note(post, ["B"]))
    assert meta["source"] == "deonlv"
    assert meta["origin"] == "A.html"
    assert meta["url"].startswith("https://github.com/")
    assert meta["links"] == ["B"]
    # review 는 신규값으로 초기화되고 last=created → 임포트 직후 복습 큐에 들어옴(plan §6)
    assert meta["review"] == {"last": "2026-05-27", "interval": 1, "ease": 2.5, "reps": 0}


def test_render_note_omits_url_when_absent():
    post = _post("A", "ml", url=None)
    meta, _ = _parse(G.render_note(post, []))
    assert "url" not in meta


# ── render_note: status 전달(M-Harvest HARV-004 — 인박스 스테이징 표시) ──
def test_render_note_includes_status_when_present():
    post = _post("A", "ml", status="new")
    meta, _ = _parse(G.render_note(post, []))
    assert meta["status"] == "new"


def test_render_note_omits_status_when_absent():
    post = _post("A", "ml")  # status 없음 — 기존(M-Import) 호출부는 전부 이 경로
    meta, _ = _parse(G.render_note(post, []))
    assert "status" not in meta


# ── render_note: aliases 전달(M-Import-AI IMPAI-003 — term 축약 시 원제목 보존) ──
def test_render_note_passes_through_aliases():
    post = _post("짧은term", "ml", aliases=["원래 길었던 제목 전체"])
    meta, _ = _parse(G.render_note(post, []))
    assert meta["aliases"] == ["원래 길었던 제목 전체"]


def test_render_note_aliases_default_empty_when_absent():
    post = _post("A", "ml")
    assert "aliases" not in post
    meta, _ = _parse(G.render_note(post, []))
    assert meta["aliases"] == []


def test_render_note_links_body_empty_case():
    post = _post("Lonely", "obscure_topic")
    _, body = _parse(G.render_note(post, []))
    assert "같은 주제 글 없음" in body


# ── note_path: ISO 주차 폴더 + slug ───────────────────────────────
def test_note_path_uses_created_date_week(tmp_path):
    post = _post("Gradient Descent", "ml", created="2026-05-27")  # 2026-W22
    path = G.note_path(post, tmp_path)
    assert path == tmp_path / "2026" / "W22" / "gradient-descent.md"


# ── plan_notes / write_notes: idempotent + dedupe (H-3) ───────────
def test_write_notes_creates_files(tmp_path):
    posts = [_post("A", "ml"), _post("B", "ml")]
    written, plan = G.write_notes(posts, tmp_path)
    assert len(written) == 2
    assert not plan["skipped_dup"]
    assert not plan["skipped_exists"]
    for p in written:
        assert p.exists()


def test_write_notes_idempotent_skips_existing_on_rerun(tmp_path):
    posts = [_post("A", "ml")]
    G.write_notes(posts, tmp_path)
    written2, plan2 = G.write_notes(posts, tmp_path)
    assert written2 == []
    assert len(plan2["skipped_exists"]) == 1


def test_write_notes_overwrite_true_rewrites_existing(tmp_path):
    posts = [_post("A", "ml")]
    G.write_notes(posts, tmp_path)
    posts_v2 = [_post("A", "ml", definition="바뀐 정의")]
    written2, plan2 = G.write_notes(posts_v2, tmp_path, overwrite=True)
    assert len(written2) == 1
    assert not plan2["skipped_exists"]
    assert "바뀐 정의" in written2[0].read_text(encoding="utf-8")


def test_write_notes_does_not_touch_manually_created_note(tmp_path):
    """idempotent: new.py 등으로 사용자가 이미 만든 노트를 임포터가 덮어쓰면 안 된다."""
    existing = G.note_path(_post("A", "ml"), tmp_path)
    existing.parent.mkdir(parents=True)
    existing.write_text("사용자가 손댄 내용", encoding="utf-8")
    written, plan = G.write_notes([_post("A", "ml")], tmp_path)
    assert written == []
    assert existing.read_text(encoding="utf-8") == "사용자가 손댄 내용"


def test_write_notes_slug_collision_keeps_first_skips_rest(tmp_path, capsys):
    """다른 term이 같은 slug로 뭉개지면 첫 글만 쓰고 나머지는 skip+경고(plan §5)."""
    posts = [_post("C++", "lang"), _post("C  ", "lang")]  # 둘 다 slug()="c"
    assert V.slug("C++") == V.slug("C  ") == "c"
    written, plan = G.write_notes(posts, tmp_path)
    assert len(written) == 1
    assert len(plan["skipped_dup"]) == 1
    term, s, first = plan["skipped_dup"][0]
    assert first == "C++"  # 먼저 온 글이 유지됨
    assert "slug" in capsys.readouterr().err


def test_plan_notes_does_no_file_io(tmp_path):
    """plan_notes()는 --dry-run 이 재사용할 판단 전용 함수 — 파일을 쓰지 않는다."""
    posts = [_post("A", "ml")]
    plan = G.plan_notes(posts, tmp_path)
    assert len(plan["to_write"]) == 1
    assert not list(tmp_path.rglob("*.md"))  # 아무 것도 실제로 쓰이지 않았다


# ── 통합: 생성된 노트를 build.py가 그대로 소비 가능 (Done Criteria) ──
def test_generated_note_is_parseable_by_build(tmp_path, monkeypatch):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import build as B  # noqa: E402
    monkeypatch.setattr(B, "ROOT", tmp_path)
    monkeypatch.setattr(B, "NOTES", tmp_path / "notes")

    posts = [_post("파이썬 분석: model.fit()", "ml"), _post("MySQL B-Tree", "mysql")]
    written, _ = G.write_notes(posts, tmp_path / "notes")
    assert len(written) == 2
    for p in written:
        parsed = B.parse_note(p)
        assert parsed is not None
