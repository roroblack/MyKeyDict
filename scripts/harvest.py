#!/usr/bin/env python3
"""
M-Harvest (G5) — 워크스페이스 개발 활동(git 커밋)을 감지해 키워드 후보를 `notes/_inbox/`에 스테이징.

1차 슬라이스(HARV-001·002·004, plan_M-Harvest_20260811_1140 §7): 소스 하나(로컬 git 저장소)의
커밋 로그를 스캔해 term/definition/tags/origin을 뽑고 `notes/_inbox/`에 `status: new`로 쓴다.
**본 `notes/`에는 절대 안 섞는다**(I-7) — `vault.iter_note_paths()`가 `_`로 시작하는 파일을 이미
걸러줘서 그래프·복습에서 자동으로 제외된다. 사람이 `INBOX.md` 체크리스트로 승인해야 승격된다
(`make harvest-apply`, HARV-005 — 다음 슬라이스에서 구현, 이번엔 스테이징까지만).

소스는 **읽기 전용**(`git log`만) — 절대 수정하지 않는다(I-7). watermark(`.harvest/state.json`)로
증분 처리한다(I-8) — 재실행 시 새 커밋만 스캔.

이 모듈이 다루는 "소스"와 "목적지"는 이번 1차 슬라이스에서 우연히 같은 저장소(MyKeyDict 자신,
사용자 지시로 축소된 테스트 범위)일 수 있지만 개념적으로는 분리돼 있다: 소스로서는 `git log`만
읽고, 목적지로서는 `notes/_inbox/`·`INBOX.md`·`.harvest/state.json`에만 쓴다.
"""
import re
import sys
import json
import subprocess
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("PyYAML 필요: pip install pyyaml")

import vault as V
import notegen as G
from commit import commit

ROOT = Path(__file__).resolve().parent.parent
NOTES = ROOT / "notes"
INBOX_DIR = NOTES / "_inbox"
STATE_FILE = ROOT / ".harvest" / "state.json"
INBOX_MD = ROOT / "INBOX.md"

# Conventional Commits 형식: "type(scope): subject" 또는 "type: subject"
CONVENTIONAL_RE = re.compile(r"^(\w+)(?:\(([^)]+)\))?:\s*(.+)$")

COMMIT_SEP = "\x1e"  # 레코드 구분자 — 커밋 메시지에 나올 일 없는 제어문자
FIELD_SEP = "\x1f"


def load_state():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {}


def save_state(state):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def _git(args, cwd):
    """소스 저장소에서 git 명령을 실행한다 — 읽기 전용 명령만 호출(I-7). 실패 시 예외를 그대로 던짐."""
    result = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True,
                             text=True, encoding="utf-8", errors="replace")
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} 실패({cwd}): {result.stderr.strip()}")
    return result.stdout


def scan_source(repo_path, *, last_commit=None, limit=None):
    """repo_path(로컬 git 저장소)에서 커밋 로그를 스캔한다. 읽기 전용(git log만, I-7).

    last_commit이 있으면 그 이후 커밋만 가져온다(증분, I-8). 없으면 전체 이력 —
    너무 많을 수 있어 limit으로 제한 가능(안전장치, 첫 실행 폭주 방지).
    반환: [{sha, subject, body, date}, ...] — 오래된 것부터(시간순).
    """
    fmt = f"%H{FIELD_SEP}%s{FIELD_SEP}%b{FIELD_SEP}%aI{COMMIT_SEP}"
    range_arg = f"{last_commit}..HEAD" if last_commit else "HEAD"
    args = ["log", range_arg, f"--format={fmt}"]
    if limit and not last_commit:
        args += [f"-n{limit}"]
    out = _git(args, cwd=repo_path)
    commits = []
    for rec in out.split(COMMIT_SEP):
        rec = rec.strip("\n")
        if not rec:
            continue
        parts = rec.split(FIELD_SEP)
        if len(parts) != 4:
            continue
        sha, subject, body, date = parts
        commits.append({"sha": sha, "subject": subject, "body": body.strip(), "date": date})
    commits.reverse()  # git log는 최신이 먼저라 오래된 것부터 처리하려고 뒤집는다
    return commits


def parse_commit(commit):
    """커밋 dict -> post-like dict(term/definition/tags). project/origin/status는 호출부(collect)가 채운다.

    term이 커밋 제목 전체라 장황할 수 있다 — M-Import(IMP-001)와 같은 이유로 축약은 M-Harvest-AI
    (미래) 몫으로 미룬다(A-4, 지금은 규칙 기반 Layer 0만).
    """
    subject = commit["subject"]
    m = CONVENTIONAL_RE.match(subject)
    if m:
        ctype, scope, desc = m.group(1), m.group(2), m.group(3)
        term = f"{scope} {desc}" if scope else desc
        tags = [ctype]
    else:
        term = subject
        tags = ["harvest"]
    body_first_para = commit["body"].split("\n\n", 1)[0].strip() if commit["body"] else ""
    definition = body_first_para or subject
    created = commit["date"][:10] if commit["date"] else ""
    return {"term": term, "definition": definition, "tags": tags, "created": created}


def collect(project_name, repo_path, *, state=None, limit=None):
    """project_name의 repo_path를 증분 스캔해 post dict 목록을 만든다. 소스는 읽기만 한다.

    반환: (posts, new_last_commit) — posts가 비어있으면 new_last_commit은 None(watermark 갱신 안 함).
    """
    state = state or {}
    last_commit = (state.get(project_name) or {}).get("last_commit")
    commits = scan_source(repo_path, last_commit=last_commit, limit=limit)
    posts = []
    for c in commits:
        parsed = parse_commit(c)
        short_sha = c["sha"][:7]
        posts.append({
            "term": parsed["term"],
            "definition": parsed["definition"] or "(정의 없음)",
            "topic": project_name,  # 프로젝트별로 자연스럽게 묶임(notegen.build_links가 topic 기준 연결)
            "tags": parsed["tags"] + [project_name],
            "created": parsed["created"],
            "source": "harvest",
            "origin": f"{project_name}@{short_sha}",
            "url": None,
            "status": "new",
        })
    new_last_commit = commits[-1]["sha"] if commits else None
    return posts, new_last_commit


def inbox_path(post, inbox_dir=INBOX_DIR):
    """인박스 노트 경로 — notegen.note_path()와 달리 주차 폴더가 아니라 `_inbox/` 아래 평평하게 둔다
    (아직 본 vault에 승격 안 된 상태라 "언제 만들어졌는지"보다 "검토 대기 중"이 중요한 정보라서)."""
    return Path(inbox_dir) / f"{V.slug(post['term'])}.md"


def plan_inbox(posts, inbox_dir=INBOX_DIR):
    """무엇을 인박스에 쓸지만 결정한다(파일 I/O 없음) — notegen.plan_notes()와 같은 이유로 분리.

    반환: {"to_write": [(Path, content), ...], "skipped_dup": [...], "skipped_exists": [...]}
    이미 인박스에 있는 노트는 건드리지 않는다(idempotent, I-9) — 같은 커밋을 다시 스캔해도
    (watermark 리셋 등) 중복 생성 안 함.
    """
    seen_slugs = {}
    to_write, skipped_dup, skipped_exists = [], [], []
    for p in posts:
        s = V.slug(p["term"])
        if s in seen_slugs:
            skipped_dup.append((p["term"], s, seen_slugs[s]))
            continue
        seen_slugs[s] = p["term"]
        path = inbox_path(p, inbox_dir)
        if path.exists():
            skipped_exists.append((p["term"], path))
            continue
        content = G.render_note(p, [])  # 인박스 노트는 아직 서로 링크하지 않음(승격 후 결정)
        to_write.append((path, content))
    return {"to_write": to_write, "skipped_dup": skipped_dup, "skipped_exists": skipped_exists}


def write_inbox(posts, inbox_dir=INBOX_DIR):
    """plan_inbox() 대로 실제로 파일을 쓴다. 반환: (written_paths, plan)."""
    plan = plan_inbox(posts, inbox_dir)
    written = []
    for path, content in plan["to_write"]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        written.append(path)
    for term, s, first in plan["skipped_dup"]:
        print(f"[harvest] slug 충돌 — 건너뜀: '{term}' (slug={s!r}, 이미 '{first}' 사용)",
              file=sys.stderr)
    return written, plan


def render_inbox_md(entries_by_project):
    """{project: [(term, tags, origin, created), ...]} -> INBOX.md 내용. 체크리스트, 프로젝트별 그룹."""
    lines = ["# INBOX — M-Harvest 검토 대기",
             "",
             "> 자동 생성된 파생 문서입니다. 체크한 항목만 `make harvest-apply`(다음 슬라이스, "
             "HARV-005)로 본 notes/에 승격됩니다. 지금은 체크해도 자동 반영되지 않습니다 — "
             "검토 흔적을 남기는 용도입니다.",
             ""]
    for project in sorted(entries_by_project):
        entries = entries_by_project[project]
        lines.append(f"## {project} ({len(entries)}개)")
        for term, tags, origin, created in entries:
            tag_str = ", ".join(tags)
            lines.append(f"- [ ] [[{term}]] — {tag_str}, {created} ({origin})")
        lines.append("")
    return "\n".join(lines)


def main():
    def arg(flag, default=""):
        if flag in sys.argv:
            i = sys.argv.index(flag)
            if i + 1 < len(sys.argv):
                return sys.argv[i + 1]
        return default

    project = arg("--project")
    src = arg("--src")
    if not project or not src:
        sys.exit('사용법: python scripts/harvest.py --project <이름> --src <로컬 git 저장소 경로> '
                  '[--limit N] [--dry-run] [--no-commit]')
    src_path = Path(src)
    if not (src_path / ".git").exists():
        sys.exit(f"git 저장소 아님: {src_path}")

    limit = arg("--limit")
    limit = int(limit) if limit else None
    dry_run = "--dry-run" in sys.argv
    do_commit = "--no-commit" not in sys.argv

    state = load_state()
    posts, new_last_commit = collect(project, src_path, state=state, limit=limit)
    if not posts:
        print(f"[harvest] {project}: 새 커밋 없음(watermark 이후 변경 없음).")
        return

    if dry_run:
        plan = plan_inbox(posts, INBOX_DIR)
        print(f"[dry-run] {project}: 후보 커밋 {len(posts)}개 → "
              f"인박스 생성 {len(plan['to_write'])} / 이미 있음 {len(plan['skipped_exists'])} / "
              f"slug충돌 {len(plan['skipped_dup'])}")
        for path, _ in plan["to_write"][:20]:
            print(f"  + {path.relative_to(ROOT)}")
        return

    written, plan = write_inbox(posts, INBOX_DIR)
    print(f"[harvest] {project}: 커밋 {len(posts)}개 스캔 → 인박스 {len(written)}개 생성 "
          f"(이미 있음 {len(plan['skipped_exists'])}, slug충돌 {len(plan['skipped_dup'])})")

    # INBOX.md는 이번 소스뿐 아니라 인박스 전체(_inbox/*.md)를 다시 훑어서 항상 최신 상태로 재생성한다
    # — stats.py의 _index.md와 같은 이유로 파생 산출물은 매번 덮어쓴다.
    entries_by_project = {}
    for p in sorted(INBOX_DIR.glob("*.md")):
        split = V.split_frontmatter(p.read_text(encoding="utf-8"))
        if split is None:
            continue
        meta = yaml.safe_load(split[0]) or {}
        if meta.get("status") != "new":
            continue
        origin = meta.get("origin", "")
        proj = origin.split("@")[0] if "@" in origin else meta.get("source", "?")
        entries_by_project.setdefault(proj, []).append(
            (meta.get("term", ""), meta.get("tags", []), origin, meta.get("created", "")))
    INBOX_MD.write_text(render_inbox_md(entries_by_project), encoding="utf-8")
    print(f"[harvest] {INBOX_MD.relative_to(ROOT)} 갱신됨 ({sum(len(v) for v in entries_by_project.values())}건).")

    if new_last_commit:
        state[project] = {"last_commit": new_last_commit}
        save_state(state)
        print(f"[harvest] watermark 갱신: {project} -> {new_last_commit[:7]}")

    # G1과 같은 관례(기본 자동 커밋) — 스테이징 단계와 승격 단계(HARV-005, 다음 슬라이스)가 커밋
    # 접두어로 분리돼 있어야 나중에 승격만 revert하거나 스테이징만 revert하기 쉽다(integration_overview
    # §3.2 G5 "harvest: 접두 커밋, 승인은 별도 커밋" 설계).
    rel_paths = [p.relative_to(ROOT) for p in written]
    rel_paths += [INBOX_MD.relative_to(ROOT), STATE_FILE.relative_to(ROOT)]
    if commit(rel_paths, f"harvest({project}): {len(written)} candidates", enabled=do_commit):
        print("  커밋됨.")


if __name__ == "__main__":
    main()
