"""commit.py (G1 자동 커밋 헬퍼) 단위 검증 — plan_M1 §5.

`pytest tests/` 로 실행. scripts/ 를 import 경로에 추가한다.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import commit as C  # noqa: E402


def _init_repo(d):
    subprocess.run(["git", "init", "-q"], cwd=d, check=True)
    subprocess.run(["git", "config", "user.email", "t@t.co"], cwd=d, check=True)
    subprocess.run(["git", "config", "user.name", "tester"], cwd=d, check=True)


def _log(d):
    r = subprocess.run(["git", "log", "--oneline"], cwd=d,
                       capture_output=True, text=True)
    return r.stdout.strip()


def test_is_git_repo(tmp_path):
    assert C.is_git_repo(tmp_path) is False
    _init_repo(tmp_path)
    assert C.is_git_repo(tmp_path) is True


def test_not_a_repo_returns_false(tmp_path, capsys):
    (tmp_path / "a.md").write_text("x", encoding="utf-8")
    assert C.commit(["a.md"], "msg", root=tmp_path) is False
    # 예외로 죽지 않고 경고를 남긴다 (A-5)
    assert "건너뜀" in capsys.readouterr().err


def test_disabled_makes_no_commit(tmp_path):
    _init_repo(tmp_path)
    (tmp_path / "a.md").write_text("x", encoding="utf-8")
    assert C.commit(["a.md"], "msg", root=tmp_path, enabled=False) is False
    assert _log(tmp_path) == ""


def test_commit_success(tmp_path):
    _init_repo(tmp_path)
    (tmp_path / "a.md").write_text("x", encoding="utf-8")
    assert C.commit(["a.md"], "add: a", root=tmp_path) is True
    assert "add: a" in _log(tmp_path)


def test_nothing_to_commit_second_time(tmp_path):
    _init_repo(tmp_path)
    (tmp_path / "a.md").write_text("x", encoding="utf-8")
    assert C.commit(["a.md"], "add: a", root=tmp_path) is True
    # 변경 없이 재실행 → 커밋 안 만들고 False, 죽지 않음
    assert C.commit(["a.md"], "add: a again", root=tmp_path) is False
    assert _log(tmp_path).count("add: a") == 1


def test_only_named_paths_committed(tmp_path):
    """명시 경로만 커밋한다 — 무관 파일(b.md)은 스테이징/커밋되지 않는다 (H-6)."""
    _init_repo(tmp_path)
    (tmp_path / "a.md").write_text("x", encoding="utf-8")
    (tmp_path / "b.md").write_text("y", encoding="utf-8")
    assert C.commit(["a.md"], "add: only a", root=tmp_path) is True
    # b.md 는 여전히 미추적 상태여야 한다
    r = subprocess.run(["git", "status", "--porcelain", "b.md"],
                       cwd=tmp_path, capture_output=True, text=True)
    assert r.stdout.strip().startswith("??")


def test_empty_paths_returns_false(tmp_path):
    _init_repo(tmp_path)
    assert C.commit([], "msg", root=tmp_path) is False
