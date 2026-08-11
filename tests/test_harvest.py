"""harvest.py (M-Harvest, HARV-001·002·004 1차 슬라이스) 단위 검증.

plan_M-Harvest_20260811_1140.md §6 대로, 합성 git 저장소(진짜 git init + 커밋)로 스캔·추출·
watermark 증분·인박스 스테이징을 검증한다. 실 MyKeyDict 자신의 git 로그로도 검증했다(H-1) —
그 결과는 HISTORY.md에 기록, 여기선 재현 가능한 합성 데이터로 회귀를 잠근다.
"""
import subprocess
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import harvest as HV  # noqa: E402
import vault as V  # noqa: E402

FM_RE = __import__("re").compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", __import__("re").DOTALL)


def _git(args, cwd):
    r = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, f"git {args} 실패: {r.stderr}"
    return r.stdout


def _make_repo(tmp_path, commits):
    """tmp_path에 진짜 git 저장소를 만들고 commits(메시지 목록 또는 (subject,body) 목록)를 순서대로 커밋."""
    repo = tmp_path / "repo"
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
def _apply_setup(tmp_path, commits, checked_terms):
    """합성 저장소 커밋 -> 인박스 생성 -> checked_terms만 INBOX.md에서 체크 ->
    (inbox_dir, inbox_md, notes_dir, trash_dir) — 전부 tmp_path 아래, 실 프로젝트 경로 절대 안 씀
    (HARV-005 구현 중 TRASH_DIR을 전역으로만 참조해 실제 .trash/harvest/에 테스트 파일이 새는 사고가
    있었음 — 이후 plan_apply/do_apply가 trash_dir을 명시 인자로 받도록 고치고, 테스트도 항상
    tmp_path 하위 trash_dir을 명시로 넘기도록 통일)."""
    repo, _ = _make_repo(tmp_path, commits)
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
    promoted, trashed, conflicts = HV.do_apply(inbox, inbox_md, notes_dir, trash_dir)
    assert len(promoted) == 1 and trashed == [] and conflicts == []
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
    promoted, trashed, conflicts = HV.do_apply(inbox, inbox_md, notes_dir, trash_dir)
    assert promoted == [] and conflicts == []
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
    promoted, trashed, conflicts = HV.do_apply(inbox, inbox_md, notes_dir, trash_dir)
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
    assert plan2 == {"promote": [], "trash": [], "conflicts": []}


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
