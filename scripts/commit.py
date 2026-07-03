#!/usr/bin/env python3
"""
G1 자동 커밋 헬퍼 (manus 프로토타입의 자동 커밋을 keyword-vault 로 이식·개선).

핵심 계약 (RULE I-5, A-5):
- git 저장소가 아니거나 git 명령이 없어도 **예외로 죽지 않는다**. 경고 1줄을 stderr 로 남기고
  False 를 반환한다. (manus 처럼 예외를 통째로 삼키지 않는다.)
- `git add .` 가 아니라 **명시한 경로만** 스테이징한다 (H-6 변경 격리, 무관 파일 커밋 방지).
- 노트 생성/복습 같은 본작업은 커밋 성공 여부와 **무관하게** 이미 끝나 있어야 한다 (D-2).

반환값: 커밋을 실제로 만들었으면 True, 그 외(비활성·git없음·변경없음·실패)는 False.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _run(args, root):
    """git 서브프로세스 실행. git 미설치 시 FileNotFoundError 를 그대로 올린다(호출부에서 처리)."""
    return subprocess.run(args, cwd=str(root), capture_output=True, text=True)


def is_git_repo(root=ROOT):
    """root 가 git 워킹트리면 True. .git 부재·git 미설치·비저장소는 모두 False."""
    root = Path(root)
    if not (root / ".git").exists():
        return False
    try:
        r = _run(["git", "rev-parse", "--is-inside-work-tree"], root)
    except FileNotFoundError:
        return False
    return r.returncode == 0 and r.stdout.strip() == "true"


def commit(paths, message, *, root=ROOT, enabled=True):
    """paths(명시 경로들)만 스테이징해 message 로 커밋.

    paths: 커밋할 경로 목록(str 또는 Path, root 기준 상대 또는 절대).
    enabled=False 면 아무 것도 하지 않고 False.
    """
    if not enabled:
        return False
    root = Path(root)
    if not paths:
        return False

    if not is_git_repo(root):
        print(f"[commit] git 저장소 아님 — 커밋 건너뜀 ({message!r})", file=sys.stderr)
        return False

    strpaths = [str(p) for p in paths]
    try:
        add = _run(["git", "add", "--", *strpaths], root)
        if add.returncode != 0:
            print(f"[commit] git add 실패 — 커밋 건너뜀: {add.stderr.strip()}", file=sys.stderr)
            return False

        # 지정 경로에 스테이징된 변경이 없으면(이미 커밋됨 등) 커밋하지 않는다.
        staged = _run(["git", "diff", "--cached", "--quiet", "--", *strpaths], root)
        if staged.returncode == 0:
            print(f"[commit] 변경 없음 — 커밋 건너뜀 ({message!r})", file=sys.stderr)
            return False

        cm = _run(["git", "commit", "-m", message, "--", *strpaths], root)
        if cm.returncode != 0:
            detail = cm.stderr.strip() or cm.stdout.strip()
            print(f"[commit] git commit 실패 — 커밋 건너뜀: {detail}", file=sys.stderr)
            return False
        return True
    except FileNotFoundError:
        print("[commit] git 명령을 찾을 수 없음 — 커밋 건너뜀", file=sys.stderr)
        return False
