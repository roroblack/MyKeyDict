#!/usr/bin/env python3
"""Daily scratch-note capture into the existing M-Harvest inbox pipeline."""
import sys
from datetime import date
from pathlib import Path

import harvest as HV
from commit import commit

ROOT = Path(__file__).resolve().parent.parent
JOURNAL_DIR = ROOT / ".journal"


def _display_path(path, root=ROOT):
    try:
        return Path(path).relative_to(root)
    except ValueError:
        return Path(path)


def journal_path(day=None, journal_dir=JOURNAL_DIR):
    day = day or date.today()
    return Path(journal_dir) / f"{day:%Y-%m-%d}.md"


def ensure_today_journal(journal_dir=JOURNAL_DIR, today=None):
    path = journal_path(today, journal_dir)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
    return path


def parse_bullets(path):
    """Return non-empty ``- `` bullets as (ordinal, text), starting at one."""
    bullets = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("- ") and line[2:].strip():
            bullets.append((len(bullets) + 1, line[2:]))
    return bullets


def collect_journal_posts(journal_dir=JOURNAL_DIR, state=None):
    state = state or {}
    journal_state = state.get("journal", {})
    posts = []
    watermarks = {}
    for path in sorted(Path(journal_dir).glob("????-??-??.md")):
        day = path.stem
        bullets = parse_bullets(path)
        already = int(journal_state.get(day, 0))
        watermarks[day] = len(bullets)
        for ordinal, term in bullets[already:]:
            posts.append({
                "term": term,
                "definition": term or "(정의 없음)",
                "topic": "journal",
                "tags": ["journal"],
                "created": day,
                "source": "journal",
                "origin": f"journal@{day}:{ordinal}",
                "status": "new",
            })
    return posts, watermarks


def harvest_journals(*, journal_dir=JOURNAL_DIR, inbox_dir=HV.INBOX_DIR,
                     inbox_md=HV.INBOX_MD, state_file=HV.STATE_FILE,
                     root=ROOT, dry_run=False, do_commit=True):
    """root: 상대경로 계산 + commit()의 기준 디렉터리. 테스트가 tmp_path를 넘겨 실 프로젝트 ROOT
    참조 없이 완전히 격리되게 한다 — HARV-005/003에서 전역 상수(TRASH_DIR 등)를 직접 참조하다가
    테스트가 실제 프로젝트 파일에 실수로 쓴 사고가 있었던 것과 같은 이유로, 여기서도 처음부터
    인자로 받는다."""
    state = HV.load_state(state_file)
    posts, watermarks = collect_journal_posts(journal_dir, state)
    plan = HV.plan_inbox(posts, inbox_dir)
    print(f"[dry-run] journal: 후보 불릿 {len(posts)}개 → 인박스 생성 "
          f"{len(plan['to_write'])} / 이미 있음 {len(plan['skipped_exists'])} / "
          f"slug충돌 {len(plan['skipped_dup'])}" if dry_run else
          f"[journal] 후보 불릿 {len(posts)}개")
    if dry_run:
        for path, _ in plan["to_write"][:20]:
            print(f"  + {_display_path(path, root)}")
        return posts, []

    written, plan = HV.write_inbox(posts, inbox_dir)
    total = HV.regen_inbox_md(inbox_dir, inbox_md)
    if watermarks:
        state["journal"] = watermarks
        HV.save_state(state, state_file)
    print(f"[journal] 인박스 {len(written)}개 생성, {_display_path(inbox_md, root)} 갱신됨 ({total}건).")

    root = Path(root)
    rel_paths = [p.relative_to(root) for p in written]
    rel_paths += [Path(inbox_md).relative_to(root), Path(state_file).relative_to(root)]
    if commit(rel_paths, f"journal: {len(written)} candidates", root=root, enabled=do_commit):
        print("  커밋됨.")
    return posts, written


def main():
    if "--harvest" not in sys.argv:
        print(ensure_today_journal())
        return
    harvest_journals(dry_run="--dry-run" in sys.argv, do_commit="--no-commit" not in sys.argv)


if __name__ == "__main__":
    main()
