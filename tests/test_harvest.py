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
