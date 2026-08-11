"""harvest.py (M-Harvest, HARV-001·002·004 1차 슬라이스) 단위 검증.

plan_M-Harvest_20260811_1140.md §6 대로, 합성 git 저장소(진짜 git init + 커밋)로 스캔·추출·
watermark 증분·인박스 스테이징을 검증한다. 실 MyKeyDict 자신의 git 로그로도 검증했다(H-1) —
그 결과는 HISTORY.md에 기록, 여기선 재현 가능한 합성 데이터로 회귀를 잠근다.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import harvest as HV  # noqa: E402
import vault as V  # noqa: E402
import enrich as EN  # noqa: E402


# HARV-003 단위 테스트는 real KURE-v1을 로드하지 않는다 — 순수 로직(임계값 비교·분리·idempotent
# append)만 test_import_deonlv.py의 _FakeEmbedProvider와 같은 패턴으로 결정적으로 잠근다. 실제
# 모델로는 이미 실 데이터(vault 73노트 vs 실 하베스트 후보 28개)로 유사도 분포를 측정해
# DEDUP_SIM_THRESHOLD를 정했다(harvest.py 상단 주석 참조, H-1).
class _FakeEmbedProvider:
    """embed()가 (existing_matrix, candidate_matrix) 두 개를 번갈아 돌려주는 가짜.

    find_duplicates()는 항상 embed(existing_texts) -> embed(cand_texts) 순으로 **쌍**을 이뤄 부른다.
    do_apply()가 내부에서 plan_apply()를 다시 호출하면 이 쌍이 또 반복되는데, 홀수번째 호출은 항상
    existing용·짝수번째는 항상 candidate용이므로 몇 번을 반복 호출해도 안전하게 재사용된다(텍스트
    "개수"로 매칭하면 existing과 candidate가 우연히 같은 개수일 때 구별이 안 되는 문제가 있어
    호출 순서의 홀짝으로 구분하는 이 방식을 대신 쓴다).
    """

    def __init__(self, existing_matrix, candidate_matrix):
        self._existing = np.array(existing_matrix, dtype=float)
        self._candidate = np.array(candidate_matrix, dtype=float)
        self._calls = 0

    def available(self):
        return True

    def embed(self, texts):
        self._calls += 1
        m = self._existing if self._calls % 2 == 1 else self._candidate
        n = len(list(texts))
        assert n == len(m), (n, len(m))
        return m


class _UnavailableEmbedProvider:
    def available(self):
        return False

FM_RE = __import__("re").compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", __import__("re").DOTALL)


def _git(args, cwd):
    r = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, f"git {args} 실패: {r.stderr}"
    return r.stdout


def _make_repo(tmp_path, commits, subdir="repo"):
    """tmp_path에 진짜 git 저장소를 만들고 commits(메시지 목록 또는 (subject,body) 목록)를 순서대로 커밋.

    subdir: 같은 tmp_path 아래 두 번째 저장소를 만들어야 하는 테스트(HARV-003 dedup 시나리오 — 먼저
    승격된 노트가 있는 vault 위에 새 후보를 얹어야 함)를 위해 기본값 "repo" 외 이름을 받을 수 있다.
    """
    repo = tmp_path / subdir
    repo.mkdir()
    _git(["init", "-q"], repo)
    _git(["config", "user.email", "t@t.co"], repo)
    _git(["config", "user.name", "tester"], repo)
    shas = []
    for i, c in enumerate(commits):
        subject, body = (c, "") if isinstance(c, str) else c
        (repo / "f.txt").write_text(f"change {i}", encoding="utf-8")
        _git(["add", "-A"], repo)
        msg = f"{subject}\n\n{body}" if body else subject
        _git(["commit", "-q", "-m", msg], repo)
        shas.append(_git(["rev-parse", "HEAD"], repo).strip())
    return repo, shas


def _parse_fm(content):
    m = FM_RE.match(content)
    assert m
    return yaml.safe_load(m.group(1)), m.group(2)


# ── scan_source ────────────────────────────────────────────────
def test_scan_source_full_history_oldest_first(tmp_path):
    repo, shas = _make_repo(tmp_path, ["feat: a", "fix: b", "docs: c"])
    commits = HV.scan_source(repo)
    assert [c["subject"] for c in commits] == ["feat: a", "fix: b", "docs: c"]
    assert commits[0]["sha"] == shas[0]


def test_scan_source_incremental_only_new_commits(tmp_path):
    repo, shas = _make_repo(tmp_path, ["feat: a", "fix: b", "docs: c"])
    commits = HV.scan_source(repo, last_commit=shas[0])
    assert [c["subject"] for c in commits] == ["fix: b", "docs: c"]


def test_scan_source_limit_caps_initial_scan(tmp_path):
    repo, _ = _make_repo(tmp_path, ["feat: a", "fix: b", "docs: c"])
    commits = HV.scan_source(repo, limit=1)
    assert len(commits) == 1


def test_scan_source_no_new_commits_returns_empty(tmp_path):
    repo, shas = _make_repo(tmp_path, ["feat: a"])
    commits = HV.scan_source(repo, last_commit=shas[-1])
    assert commits == []


# ── parse_commit ──────────────────────────────────────────────
def test_parse_commit_conventional_with_scope():
    c = {"subject": "feat(build): add fit-to-view button", "body": "", "date": "2026-08-11"}
    p = HV.parse_commit(c)
    assert p["term"] == "build add fit-to-view button"
    assert p["tags"] == ["feat"]


def test_parse_commit_conventional_without_scope():
    c = {"subject": "docs: update README", "body": "", "date": "2026-08-11"}
    p = HV.parse_commit(c)
    assert p["term"] == "update README"
    assert p["tags"] == ["docs"]


def test_parse_commit_non_conventional_falls_back_to_subject():
    c = {"subject": "그냥 아무 메시지", "body": "", "date": "2026-08-11"}
    p = HV.parse_commit(c)
    assert p["term"] == "그냥 아무 메시지"
    assert p["tags"] == ["harvest"]


def test_parse_commit_body_first_paragraph_becomes_definition():
    c = {"subject": "fix: bug", "body": "첫 문단 설명.\n\n두 번째 문단은 안 씀.", "date": "2026-08-11"}
    p = HV.parse_commit(c)
    assert p["definition"] == "첫 문단 설명."


# ── collect: 실제 git 저장소 스캔 → post dict ────────────────────
def test_collect_builds_posts_with_project_scoped_origin(tmp_path):
    repo, shas = _make_repo(tmp_path, ["feat(x): thing one", "fix(y): thing two"])
    posts, new_last = HV.collect("myproj", repo)
    assert len(posts) == 2
    assert posts[0]["origin"] == f"myproj@{shas[0][:7]}"
    assert posts[0]["source"] == "harvest"
    assert posts[0]["status"] == "new"
    assert posts[0]["topic"] == "myproj"
    assert new_last == shas[-1]


def test_collect_with_watermark_skips_already_seen(tmp_path):
    repo, shas = _make_repo(tmp_path, ["feat: a", "fix: b"])
    state = {"myproj": {"last_commit": shas[0]}}
    posts, new_last = HV.collect("myproj", repo, state=state)
    assert len(posts) == 1
    assert posts[0]["term"] == "b"
    assert new_last == shas[-1]


def test_collect_returns_none_watermark_when_nothing_new(tmp_path):
    repo, shas = _make_repo(tmp_path, ["feat: a"])
    state = {"myproj": {"last_commit": shas[-1]}}
    posts, new_last = HV.collect("myproj", repo, state=state)
    assert posts == []
    assert new_last is None


# ── plan_inbox / write_inbox: idempotent + dedupe (I-9) ──────────
def test_write_inbox_creates_files(tmp_path):
    repo, _ = _make_repo(tmp_path, ["feat: alpha", "feat: beta"])
    posts, _ = HV.collect("p", repo)
    inbox = tmp_path / "inbox"
    written, plan = HV.write_inbox(posts, inbox)
    assert len(written) == 2
    assert not plan["skipped_dup"] and not plan["skipped_exists"]
    for p in written:
        assert p.exists()
        meta, _ = _parse_fm(p.read_text(encoding="utf-8"))
        assert meta["status"] == "new"
        assert meta["source"] == "harvest"


def test_write_inbox_idempotent_rerun_skips_existing(tmp_path):
    repo, _ = _make_repo(tmp_path, ["feat: alpha"])
    posts, _ = HV.collect("p", repo)
    inbox = tmp_path / "inbox"
    HV.write_inbox(posts, inbox)
    written2, plan2 = HV.write_inbox(posts, inbox)
    assert written2 == []
    assert len(plan2["skipped_exists"]) == 1


def test_write_inbox_slug_collision_keeps_first(tmp_path, capsys):
    repo, _ = _make_repo(tmp_path, ["feat: same term", "fix: same term"])
    posts, _ = HV.collect("p", repo)
    inbox = tmp_path / "inbox"
    written, plan = HV.write_inbox(posts, inbox)
    assert len(written) == 1
    assert len(plan["skipped_dup"]) == 1
    assert "slug" in capsys.readouterr().err


def test_plan_inbox_does_no_file_io(tmp_path):
    repo, _ = _make_repo(tmp_path, ["feat: alpha"])
    posts, _ = HV.collect("p", repo)
    inbox = tmp_path / "inbox"
    plan = HV.plan_inbox(posts, inbox)
    assert len(plan["to_write"]) == 1
    assert not inbox.exists() or not list(inbox.rglob("*.md"))


# ── render_inbox_md ───────────────────────────────────────────
def test_render_inbox_md_groups_by_project_and_checklist_format():
    entries = {
        "projA": [("term one", ["feat"], "projA@abc1234", "2026-08-11")],
        "projB": [("term two", ["fix"], "projB@def5678", "2026-08-10")],
    }
    md = HV.render_inbox_md(entries)
    assert "## projA (1개)" in md
    assert "## projB (1개)" in md
    assert "- [ ] [[term one]] — feat, 2026-08-11 (projA@abc1234)" in md


# ── state (watermark) round-trip ─────────────────────────────────
def test_state_save_and_load_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(HV, "STATE_FILE", tmp_path / ".harvest" / "state.json")
    HV.save_state({"proj": {"last_commit": "abc123"}})
    loaded = HV.load_state()
    assert loaded == {"proj": {"last_commit": "abc123"}}


def test_state_load_missing_file_returns_empty(tmp_path, monkeypatch):
    monkeypatch.setattr(HV, "STATE_FILE", tmp_path / "nope" / "state.json")
    assert HV.load_state() == {}


# ── main(): CLI 배선 ──────────────────────────────────────────
def _patch_dest(monkeypatch, tmp_path):
    monkeypatch.setattr(HV, "ROOT", tmp_path)
    monkeypatch.setattr(HV, "INBOX_DIR", tmp_path / "notes" / "_inbox")
    monkeypatch.setattr(HV, "STATE_FILE", tmp_path / ".harvest" / "state.json")
    monkeypatch.setattr(HV, "INBOX_MD", tmp_path / "INBOX.md")


def test_main_dry_run_writes_nothing(tmp_path, monkeypatch):
    repo, _ = _make_repo(tmp_path, ["feat: alpha", "fix: beta"])
    _patch_dest(monkeypatch, tmp_path)
    monkeypatch.setattr(sys, "argv", ["prog", "--project", "p", "--src", str(repo), "--dry-run"])
    HV.main()
    assert not (tmp_path / "notes" / "_inbox").exists()
    assert not (tmp_path / "INBOX.md").exists()
    assert HV.load_state() == {}  # dry-run은 watermark도 안 건드림


def test_main_real_run_writes_inbox_and_watermark_then_idempotent(tmp_path, monkeypatch, capsys):
    repo, shas = _make_repo(tmp_path, ["feat: alpha", "fix: beta"])
    _patch_dest(monkeypatch, tmp_path)

    monkeypatch.setattr(sys, "argv", ["prog", "--project", "p", "--src", str(repo), "--no-commit"])
    HV.main()
    inbox_files = list((tmp_path / "notes" / "_inbox").glob("*.md"))
    assert len(inbox_files) == 2
    assert (tmp_path / "INBOX.md").exists()
    assert HV.load_state() == {"p": {"last_commit": shas[-1]}}

    monkeypatch.setattr(sys, "argv", ["prog", "--project", "p", "--src", str(repo), "--no-commit"])
    HV.main()
    out = capsys.readouterr().out
    assert "새 커밋 없음" in out
    assert len(list((tmp_path / "notes" / "_inbox").glob("*.md"))) == 2  # 재작성 없이 그대로


def test_main_exits_when_not_a_git_repo(tmp_path, monkeypatch):
    not_a_repo = tmp_path / "plain"
    not_a_repo.mkdir()
    monkeypatch.setattr(sys, "argv", ["prog", "--project", "p", "--src", str(not_a_repo)])
    try:
        HV.main()
        assert False, "git 저장소가 아니면 종료돼야 함"
    except SystemExit:
        pass


def test_main_exits_when_missing_required_args(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["prog"])
    try:
        HV.main()
        assert False, "--project/--src 없으면 종료돼야 함"
    except SystemExit:
        pass


# ── parse_inbox_checklist / render_inbox_md 체크 상태 보존 (HARV-005) ────
def test_parse_inbox_checklist_reads_checked_and_unchecked(tmp_path):
    md = ("# INBOX\n\n## p (2개)\n"
          "- [x] [[term one]] — feat, 2026-08-11 (p@abc1234)\n"
          "- [ ] [[term two]] — fix, 2026-08-11 (p@def5678)\n")
    path = tmp_path / "INBOX.md"
    path.write_text(md, encoding="utf-8")
    checked = HV.parse_inbox_checklist(path)
    assert checked == {"p@abc1234": True, "p@def5678": False}


def test_parse_inbox_checklist_missing_file_returns_empty(tmp_path):
    assert HV.parse_inbox_checklist(tmp_path / "nope.md") == {}


def test_render_inbox_md_preserves_checked_origin():
    entries = {"p": [("term one", ["feat"], "p@abc1234", "2026-08-11")]}
    md = HV.render_inbox_md(entries, checked_origins={"p@abc1234": True})
    assert "- [x] [[term one]]" in md


def test_regen_inbox_md_preserves_prior_check_across_rerun(tmp_path):
    repo, _ = _make_repo(tmp_path, ["feat: alpha", "feat: beta"])
    posts, _ = HV.collect("p", repo)
    inbox = tmp_path / "inbox"
    inbox_md = tmp_path / "INBOX.md"
    HV.write_inbox(posts, inbox)
    HV.regen_inbox_md(inbox, inbox_md)
    # 사람이 alpha만 체크했다고 가정
    content = inbox_md.read_text(encoding="utf-8")
    content = content.replace("- [ ] [[alpha]]", "- [x] [[alpha]]")
    inbox_md.write_text(content, encoding="utf-8")
    # make harvest 재실행 시나리오 — INBOX.md를 처음부터 다시 만들어도 체크가 살아있어야 함
    HV.regen_inbox_md(inbox, inbox_md)
    after = inbox_md.read_text(encoding="utf-8")
    assert "- [x] [[alpha]]" in after
    assert "- [ ] [[beta]]" in after


# ── plan_apply / do_apply (HARV-005: 체크→승격, 미체크→휴지통) ──────────
def _apply_setup(tmp_path, commits, checked_terms, repo_subdir="repo"):
    """합성 저장소 커밋 -> 인박스 생성 -> checked_terms만 INBOX.md에서 체크 ->
    (inbox_dir, inbox_md, notes_dir, trash_dir) — 전부 tmp_path 아래, 실 프로젝트 경로 절대 안 씀
    (HARV-005 구현 중 TRASH_DIR을 전역으로만 참조해 실제 .trash/harvest/에 테스트 파일이 새는 사고가
    있었음 — 이후 plan_apply/do_apply가 trash_dir을 명시 인자로 받도록 고치고, 테스트도 항상
    tmp_path 하위 trash_dir을 명시로 넘기도록 통일).

    repo_subdir: 같은 tmp_path 위에서 이 함수를 두 번 호출해야 하는 HARV-003 dedup 시나리오(먼저
    한 후보를 승격해 vault를 만든 뒤, 그 위에 새 후보를 얹어야 함)를 위한 것 — 기본값이면 기존
    호출부와 완전히 동일하게 동작한다.
    """
    repo, _ = _make_repo(tmp_path, commits, repo_subdir)
    posts, _ = HV.collect("p", repo)
    inbox = tmp_path / "notes" / "_inbox"
    inbox_md = tmp_path / "INBOX.md"
    notes_dir = tmp_path / "notes"
    trash_dir = tmp_path / ".trash" / "harvest"
    HV.write_inbox(posts, inbox)
    HV.regen_inbox_md(inbox, inbox_md)
    content = inbox_md.read_text(encoding="utf-8")
    for term in checked_terms:
        content = content.replace(f"- [ ] [[{term}]]", f"- [x] [[{term}]]")
    inbox_md.write_text(content, encoding="utf-8")
    return inbox, inbox_md, notes_dir, trash_dir


def test_plan_apply_splits_checked_into_promote_unchecked_into_trash(tmp_path):
    inbox, inbox_md, notes_dir, trash_dir = _apply_setup(tmp_path, ["feat: alpha", "feat: beta"], ["alpha"])
    plan = HV.plan_apply(inbox, inbox_md, notes_dir, trash_dir)
    assert len(plan["promote"]) == 1 and plan["promote"][0][0].stem == "alpha"
    assert len(plan["trash"]) == 1 and plan["trash"][0][0].stem == "beta"
    assert plan["conflicts"] == []
    assert plan["trash"][0][1] == trash_dir / "beta.md"  # 명시로 넘긴 trash_dir 아래로만 계획됨


def test_do_apply_promotes_to_note_path_and_strips_status(tmp_path):
    inbox, inbox_md, notes_dir, trash_dir = _apply_setup(tmp_path, ["feat: alpha"], ["alpha"])
    result = HV.do_apply(inbox, inbox_md, notes_dir, trash_dir)
    promoted, trashed, conflicts = result["promoted"], result["trashed"], result["conflicts"]
    assert len(promoted) == 1 and trashed == [] and conflicts == [] and result["merged"] == []
    src, dest = promoted[0]
    assert not src.exists()
    assert dest.exists()
    assert notes_dir in dest.parents
    meta, _ = _parse_fm(dest.read_text(encoding="utf-8"))
    assert "status" not in meta
    assert meta["term"] == "alpha"
    assert meta["origin"].startswith("p@")


def test_do_apply_trashes_unchecked_not_deletes(tmp_path):
    inbox, inbox_md, notes_dir, trash_dir = _apply_setup(tmp_path, ["feat: alpha"], [])
    result = HV.do_apply(inbox, inbox_md, notes_dir, trash_dir)
    promoted, trashed, conflicts = result["promoted"], result["trashed"], result["conflicts"]
    assert promoted == [] and conflicts == [] and result["merged"] == []
    src, dest = trashed[0]
    assert not src.exists()
    assert dest.exists()
    assert dest == trash_dir / "alpha.md"  # 명시로 넘긴 trash_dir로만 이동(실 프로젝트 경로 아님)
    meta, _ = _parse_fm(dest.read_text(encoding="utf-8"))
    assert meta["status"] == "new"  # 휴지통행은 내용 그대로 보존(승격 아님)


def test_plan_apply_never_overwrites_existing_note(tmp_path):
    inbox, inbox_md, notes_dir, trash_dir = _apply_setup(tmp_path, ["feat: alpha"], ["alpha"])
    plan = HV.plan_apply(inbox, inbox_md, notes_dir, trash_dir)
    dest = plan["promote"][0][1]
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("이미 있던 진짜 노트 — 절대 덮어쓰면 안 됨", encoding="utf-8")
    plan2 = HV.plan_apply(inbox, inbox_md, notes_dir, trash_dir)
    assert plan2["promote"] == []
    assert len(plan2["conflicts"]) == 1 and plan2["conflicts"][0][0].stem == "alpha"
    assert dest.read_text(encoding="utf-8") == "이미 있던 진짜 노트 — 절대 덮어쓰면 안 됨"


def test_do_apply_conflict_leaves_inbox_note_untouched(tmp_path):
    inbox, inbox_md, notes_dir, trash_dir = _apply_setup(tmp_path, ["feat: alpha"], ["alpha"])
    plan = HV.plan_apply(inbox, inbox_md, notes_dir, trash_dir)
    dest = plan["promote"][0][1]
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("이미 있던 진짜 노트", encoding="utf-8")
    src_before = (inbox / "alpha.md").read_text(encoding="utf-8")
    result = HV.do_apply(inbox, inbox_md, notes_dir, trash_dir)
    promoted, trashed, conflicts = result["promoted"], result["trashed"], result["conflicts"]
    assert promoted == [] and trashed == []
    assert len(conflicts) == 1
    assert (inbox / "alpha.md").read_text(encoding="utf-8") == src_before  # 그대로 남음
    assert dest.read_text(encoding="utf-8") == "이미 있던 진짜 노트"  # 덮어쓰기 안 됨


def test_do_apply_idempotent_rerun_after_apply_is_noop(tmp_path):
    inbox, inbox_md, notes_dir, trash_dir = _apply_setup(tmp_path, ["feat: alpha", "fix: beta"], ["alpha"])
    HV.do_apply(inbox, inbox_md, notes_dir, trash_dir)
    HV.regen_inbox_md(inbox, inbox_md)
    plan2 = HV.plan_apply(inbox, inbox_md, notes_dir, trash_dir)
    # alpha는 이미 옮겨져 인박스에 없고, beta(미체크)도 이미 휴지통으로 옮겨져 없음 -> 재실행은 전부 빈 목록
    assert plan2 == {"promote": [], "trash": [], "conflicts": [], "merge": []}


# ── find_duplicates / _extract_definition / _append_reappearance (HARV-003) ──
def _write_note(path, term, definition, created="2026-01-01"):
    meta = {"term": term, "aliases": [], "created": created, "tags": ["misc"], "links": [],
            "review": {"last": created, "interval": 1, "ease": 2.5, "reps": 0}, "source": "test"}
    fm = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, default_flow_style=False).strip()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\n{fm}\n---\n\n## 정의\n{definition}\n\n## 연결\n- (같은 주제 글 없음)\n",
                     encoding="utf-8")


def _inbox_raw(term, definition, created="2026-01-01", origin="p@abc1234"):
    meta = {"term": term, "aliases": [], "created": created, "tags": ["harvest"], "links": [],
            "review": {"last": created, "interval": 1, "ease": 2.5, "reps": 0},
            "source": "harvest", "origin": origin, "status": "new"}
    fm = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, default_flow_style=False).strip()
    return f"---\n{fm}\n---\n\n## 정의\n{definition}\n\n## 연결\n- (같은 주제 글 없음)\n"


def test_extract_definition_pulls_section_between_headings():
    body = "\n## 정의\n여러 줄\n정의문.\n\n## 연결\n- [[다른글]]\n"
    assert HV._extract_definition(body) == "여러 줄\n정의문."


def test_extract_definition_missing_section_returns_empty():
    assert HV._extract_definition("정의 섹션이 없는 아무 본문") == ""


def test_find_duplicates_no_provider_returns_promote_unchanged(tmp_path):
    promote = [(tmp_path / "a.md", tmp_path / "notes" / "a.md", "raw")]
    still_promote, merges = HV.find_duplicates(promote, tmp_path / "notes", None)
    assert still_promote == promote and merges == []


def test_find_duplicates_unavailable_provider_returns_promote_unchanged(tmp_path):
    promote = [(tmp_path / "a.md", tmp_path / "notes" / "a.md", "raw")]
    still_promote, merges = HV.find_duplicates(promote, tmp_path / "notes", _UnavailableEmbedProvider())
    assert still_promote == promote and merges == []


def test_find_duplicates_no_existing_notes_returns_promote_unchanged(tmp_path):
    promote = [(tmp_path / "a.md", tmp_path / "notes" / "a.md", "raw")]
    provider = _FakeEmbedProvider([[1.0, 0.0]], [[1.0, 0.0]])  # embed() 호출도 안 될 것 — 조기 반환
    still_promote, merges = HV.find_duplicates(promote, tmp_path / "notes" / "empty", provider)
    assert still_promote == promote and merges == []


def test_find_duplicates_splits_by_threshold(tmp_path):
    notes_dir = tmp_path / "notes"
    existing_path = notes_dir / "2026" / "W01" / "existing-term.md"
    _write_note(existing_path, "existing term", "기존 노트 정의")

    src1 = tmp_path / "inbox" / "dup-candidate.md"
    src1.parent.mkdir(parents=True, exist_ok=True)
    src1.write_text(_inbox_raw("dup candidate", "거의 같은 뜻", origin="p@aaa1111"), encoding="utf-8")
    dest1 = notes_dir / "2026" / "W02" / "dup-candidate.md"

    src2 = tmp_path / "inbox" / "unique-candidate.md"
    src2.write_text(_inbox_raw("unique candidate", "완전히 다른 내용", origin="p@bbb2222"), encoding="utf-8")
    dest2 = notes_dir / "2026" / "W02" / "unique-candidate.md"

    promote = [(src1, dest1, src1.read_text(encoding="utf-8")),
               (src2, dest2, src2.read_text(encoding="utf-8"))]

    # existing 1개 -> embed() 1번째 호출, candidate 2개 -> 2번째 호출(find_duplicates의 실제 호출 순서).
    provider = _FakeEmbedProvider([[1.0, 0.0]], [[0.999, 0.045], [0.0, 1.0]])
    still_promote, merges = HV.find_duplicates(promote, notes_dir, provider)

    assert len(still_promote) == 1 and still_promote[0][0] == src2
    assert len(merges) == 1
    m_src, m_target, m_raw, m_sim = merges[0]
    assert m_src == src1 and m_target == existing_path
    assert m_sim >= HV.DEDUP_SIM_THRESHOLD


def test_append_reappearance_creates_section_and_is_idempotent(tmp_path):
    note = tmp_path / "note.md"
    _write_note(note, "existing term", "정의")

    ok1 = HV._append_reappearance(note, "p@aaa1111", "- 2026-08-11 — p@aaa1111: dup candidate")
    assert ok1 is True
    after_first = note.read_text(encoding="utf-8")
    assert "## 재등장" in after_first
    assert "- 2026-08-11 — p@aaa1111: dup candidate" in after_first

    ok2 = HV._append_reappearance(note, "p@aaa1111", "- 2026-08-11 — p@aaa1111: dup candidate")
    assert ok2 is False  # 같은 origin — 중복 기록 안 함
    assert note.read_text(encoding="utf-8") == after_first  # 파일 변화 없음


def test_plan_apply_and_do_apply_dedup_end_to_end(tmp_path):
    """실제 흐름: 1개 승격해 vault 노트를 만든 뒤, 새 인박스 후보가 그것과 근접중복이면
    새 노트를 안 만들고 기존 노트에 재등장으로 병합된다."""
    inbox, inbox_md, notes_dir, trash_dir = _apply_setup(tmp_path, ["feat: same idea"], ["same idea"])
    HV.do_apply(inbox, inbox_md, notes_dir, trash_dir)
    existing_paths = list(V.iter_note_paths(notes_dir))
    assert len(existing_paths) == 1
    existing_path = existing_paths[0]

    inbox2, inbox_md2, notes_dir2, trash_dir2 = _apply_setup(
        tmp_path, ["feat: same idea restated"], ["same idea restated"], repo_subdir="repo2")
    assert (inbox2, notes_dir2) == (inbox, notes_dir)  # 같은 tmp_path 위에 이어붙인 것 확인

    provider = _FakeEmbedProvider([[1.0, 0.0]], [[0.999, 0.045]])  # 기존 1개, 후보 1개, 유사도 매우 높음
    plan = HV.plan_apply(inbox, inbox_md, notes_dir, trash_dir, provider)
    assert plan["promote"] == []
    assert len(plan["merge"]) == 1 and plan["merge"][0][1] == existing_path

    result = HV.do_apply(inbox, inbox_md, notes_dir, trash_dir, provider)
    assert result["promoted"] == [] and len(result["merged"]) == 1
    assert not (inbox / "same-idea-restated.md").exists()  # 새 파일 안 만들고 인박스에서만 사라짐
    assert len(list(V.iter_note_paths(notes_dir))) == 1  # vault 노트 개수 그대로(새 노트 안 생김)
    content = existing_path.read_text(encoding="utf-8")
    assert "## 재등장" in content and "same idea restated" in content


def test_main_apply_dedup_flag_end_to_end(tmp_path, monkeypatch):
    """CLI --dedup 배선 검증: real KURE-v1 대신 enrich.EmbedProvider를 가짜로 교체(결정적·빠름)."""
    inbox, inbox_md, notes_dir, trash_dir = _apply_setup(tmp_path, ["feat: same idea"], ["same idea"])
    monkeypatch.setattr(HV, "ROOT", tmp_path)
    monkeypatch.setattr(HV, "INBOX_DIR", inbox)
    monkeypatch.setattr(HV, "INBOX_MD", inbox_md)
    monkeypatch.setattr(HV, "NOTES", notes_dir)
    monkeypatch.setattr(HV, "TRASH_DIR", trash_dir)
    monkeypatch.setattr(sys, "argv", ["prog", "--apply", "--no-commit"])
    HV.main()  # 첫 후보를 dedup 없이 승격 -> vault에 노트 1개 생김

    inbox2, inbox_md2, notes_dir2, trash_dir2 = _apply_setup(
        tmp_path, ["feat: same idea restated"], ["same idea restated"], repo_subdir="repo2")

    monkeypatch.setattr(EN, "EmbedProvider", lambda *a, **k: _FakeEmbedProvider(
        [[1.0, 0.0]], [[0.999, 0.045]]))
    monkeypatch.setattr(sys, "argv", ["prog", "--apply", "--no-commit", "--dedup"])
    HV.main()

    assert len(list(V.iter_note_paths(notes_dir))) == 1  # 새 노트 안 생기고 기존 1개 그대로
    existing_path = list(V.iter_note_paths(notes_dir))[0]
    assert "same idea restated" in existing_path.read_text(encoding="utf-8")


def test_main_apply_dry_run_moves_nothing(tmp_path, monkeypatch):
    inbox, inbox_md, notes_dir, trash_dir = _apply_setup(tmp_path, ["feat: alpha"], ["alpha"])
    monkeypatch.setattr(HV, "ROOT", tmp_path)
    monkeypatch.setattr(HV, "INBOX_DIR", inbox)
    monkeypatch.setattr(HV, "INBOX_MD", inbox_md)
    monkeypatch.setattr(HV, "NOTES", notes_dir)
    monkeypatch.setattr(HV, "TRASH_DIR", trash_dir)
    monkeypatch.setattr(sys, "argv", ["prog", "--apply", "--dry-run", "--no-commit"])
    HV.main()
    assert (inbox / "alpha.md").exists()  # dry-run이라 아직 안 옮겨짐


def test_main_apply_real_run_moves_files_and_regenerates_inbox_md(tmp_path, monkeypatch):
    """--apply(커밋 없이)로 실제 파일 이동 + INBOX.md 재생성까지 CLI 경로로 검증.

    commit()은 명시 root= 없이 호출되면 commit.py 자체의 ROOT(실 프로젝트 경로)를 기본으로 쓴다
    (이 프로젝트 전 스크립트가 공유하는 기존 관례 — new.py/review.py/stats.py/import_deonlv.py도
    전부 동일). 그래서 실제 커밋이 일어나는 경로는 이 테스트처럼 HV.ROOT만 tmp_path로 몽키패치한
    상태에서 시험하면 안 된다 — commit.py는 여전히 진짜 프로젝트 루트를 봐서 실제 저장소에 git add를
    시도하게 된다(다른 CLI 테스트들이 전부 `--no-commit`을 쓰는 이유와 같음). commit() 자체의 동작은
    tests/test_commit.py가 root=tmp_path를 명시로 넘겨 별도로 검증한다.
    """
    inbox, inbox_md, notes_dir, trash_dir = _apply_setup(tmp_path, ["feat: alpha", "fix: beta"], ["alpha"])
    monkeypatch.setattr(HV, "ROOT", tmp_path)
    monkeypatch.setattr(HV, "INBOX_DIR", inbox)
    monkeypatch.setattr(HV, "INBOX_MD", inbox_md)
    monkeypatch.setattr(HV, "NOTES", notes_dir)
    monkeypatch.setattr(HV, "TRASH_DIR", trash_dir)

    monkeypatch.setattr(sys, "argv", ["prog", "--apply", "--no-commit"])
    HV.main()
    assert not (inbox / "alpha.md").exists()
    assert not (inbox / "beta.md").exists()
    assert (notes_dir / "2026" / "W33" / "alpha.md").exists()
    assert (trash_dir / "beta.md").exists()
    md = inbox_md.read_text(encoding="utf-8")
    assert "[[alpha]]" not in md and "[[beta]]" not in md  # 둘 다 처리 완료 -> 대기 목록에서 빠짐


# ── 소스는 읽기 전용 — git 저장소에 어떤 흔적도 안 남긴다(I-7) ──────
def test_scan_source_does_not_modify_source_repo(tmp_path):
    repo, shas = _make_repo(tmp_path, ["feat: a", "fix: b"])
    status_before = _git(["status", "--porcelain"], repo)
    log_before = _git(["log", "--oneline"], repo)
    HV.scan_source(repo)
    HV.collect("p", repo)
    status_after = _git(["status", "--porcelain"], repo)
    log_after = _git(["log", "--oneline"], repo)
    assert status_before == status_after == ""
    assert log_before == log_after
