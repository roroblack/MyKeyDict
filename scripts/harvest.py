#!/usr/bin/env python3
"""
M-Harvest (G5) — 워크스페이스 개발 활동(git 커밋)을 감지해 키워드 후보를 `notes/_inbox/`에 스테이징하고,
사람이 검토한 결과를 본 `notes/`에 반영한다.

1차 슬라이스(HARV-001·002·004, plan_M-Harvest_20260811_1140 §7): 소스 하나(로컬 git 저장소)의
커밋 로그를 스캔해 term/definition/tags/origin을 뽑고 `notes/_inbox/`에 `status: new`로 쓴다.
**본 `notes/`에는 절대 안 섞는다**(I-7) — `vault.iter_note_paths()`가 `_`로 시작하는 파일을 이미
걸러줘서 그래프·복습에서 자동으로 제외된다.

2차 슬라이스(HARV-005): `--apply`로 `INBOX.md` 체크 상태를 반영한다. 체크된 항목은
`notegen.note_path()`(주차 폴더)로 승격, 미체크 항목은 `.trash/harvest/`로 이동(삭제 아님,
git 이력에 남아 되돌릴 수 있음). 목적지가 이미 있으면 절대 덮어쓰지 않고 충돌로 건너뛴다.
`make harvest`를 다시 돌려도 기존 체크 상태는 origin 기준으로 보존된다.

3차 슬라이스(HARV-003, 옵션): `--apply --dedup`로 임베딩(KURE-v1, M-Import-AI와 동일 모델) 유사도를
써서 승격 예정 항목 중 기존 노트와 의미상 거의 같은 걸 찾는다. 찾으면 새 노트를 만들지 않고 기존
노트에 "## 재등장" 한 줄만 덧붙인다(원문·frontmatter는 그대로 보존). `--dedup`을 안 주면(기본값)
이 단계는 아예 관여하지 않는다(강등, I-6과 같은 원칙 — sentence-transformers는 여전히 옵션 의존성).

소스는 **읽기 전용**(`git log`만) — 절대 수정하지 않는다(I-7). watermark(`.harvest/state.json`)로
증분 처리한다(I-8) — 재실행 시 새 커밋만 스캔.

이 모듈이 다루는 "소스"와 "목적지"는 이번 슬라이스에서 우연히 같은 저장소(MyKeyDict 자신,
사용자 지시로 축소된 테스트 범위)일 수 있지만 개념적으로는 분리돼 있다: 소스로서는 `git log`만
읽고, 목적지로서는 `notes/`·`notes/_inbox/`·`INBOX.md`·`.harvest/state.json`·`.trash/harvest/`에만 쓴다.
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
TRASH_DIR = ROOT / ".trash" / "harvest"

# Conventional Commits 형식: "type(scope): subject" 또는 "type: subject"
CONVENTIONAL_RE = re.compile(r"^(\w+)(?:\(([^)]+)\))?:\s*(.+)$")
# render_inbox_md()가 쓰는 체크리스트 줄 형식과 정확히 맞물려야 한다("- [ ] [[term]] — tags, date (origin)").
CHECKBOX_RE = re.compile(r"^- \[([ xX])\] \[\[(.+?)\]\] — .+ \(([^()]+)\)\s*$")
# notegen.render_note()가 쓰는 본문 형식("## 정의\n{definition}\n\n## 연결\n...")과 맞물려야 한다.
DEFINITION_RE = re.compile(r"## 정의\s*\n(.*?)(?:\n##|\Z)", re.DOTALL)

# HARV-003(중복 병합) 임계값. **주의(A-4)**: CATEGORY_SIM_THRESHOLD/LINK_SIM_THRESHOLD(import_deonlv.py)와
# 달리 이 값은 "진짜 중복" 실사례로 보정한 게 아니다 — 실 vault(73노트) vs 실 하베스트 후보(28개, 이
# 저장소 자신의 커밋 로그)로 측정해봤더니 이 데이터셋엔 애초에 진짜 중복 쌍이 하나도 없었다(최고
# 유사도 0.571, 서로 다른 주제라 낮음). 대신 **오탐 위험**은 실측했다: 후보끼리 비교해보니 서로
# 명백히 다른 사건인데 같은 템플릿 문구("M2 verification report + tracker close-out (4/4 DONE)" vs
# "M4 verification report + ...")를 써서 0.771까지 올라가는 쌍이 있었다 — 이걸 "같은 걸 재등장"으로
# 합치면 명백한 오류. 그래서 관측된 오탐 위험(0.771)보다 확실히 위, 사실상 "표현만 다르고 내용이
# 거의 동일한" 수준에서만 걸리도록 **보수적으로** 잡는다(H-6, 정밀도 우선 — LINK_SIM_THRESHOLD 주석과
# 같은 원칙). 실제 중복 사례가 관측되면 재보정한다.
DEDUP_SIM_THRESHOLD = 0.92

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


def render_inbox_md(entries_by_project, checked_origins=None):
    """{project: [(term, tags, origin, created), ...]} -> INBOX.md 내용. 체크리스트, 프로젝트별 그룹.

    checked_origins: {origin: True} — 이전 INBOX.md에서 이미 체크된 항목을 유지하려면 넘긴다
    (parse_inbox_checklist() 결과). 안 주면 전부 미체크로 새로 생성(기존 동작, 하위호환).
    """
    checked_origins = checked_origins or {}
    lines = ["# INBOX — M-Harvest 검토 대기",
             "",
             "> 자동 생성된 파생 문서입니다. 체크한 항목을 `make harvest-apply`로 본 notes/에 "
             "승격합니다. 미체크 항목은 `.trash/harvest/`로 옮겨집니다(삭제 아님, 되돌릴 수 있음). "
             "이 파일을 다시 만들 때(`make harvest`) 기존 체크 상태는 origin 기준으로 보존됩니다.",
             ""]
    for project in sorted(entries_by_project):
        entries = entries_by_project[project]
        lines.append(f"## {project} ({len(entries)}개)")
        for term, tags, origin, created in entries:
            tag_str = ", ".join(tags)
            mark = "x" if checked_origins.get(origin) else " "
            lines.append(f"- [{mark}] [[{term}]] — {tag_str}, {created} ({origin})")
        lines.append("")
    return "\n".join(lines)


def parse_inbox_checklist(inbox_md=INBOX_MD):
    """기존 INBOX.md를 읽어 {origin: checked_bool} 맵을 만든다. 파일 없으면 빈 dict.

    origin(`project@sha`)을 안정적 식별자로 쓴다 — term은 여러 프로젝트/커밋에서 같은 문자열이
    나올 수 있어 매핑 키로 부적합하다.
    """
    path = Path(inbox_md)
    if not path.exists():
        return {}
    checked = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = CHECKBOX_RE.match(line)
        if m:
            checked[m.group(3)] = m.group(1).lower() == "x"
    return checked


def _scan_inbox_entries(inbox_dir=INBOX_DIR):
    """inbox_dir의 status:new 노트를 훑어 {project: [(term, tags, origin, created), ...]}로 묶는다."""
    entries_by_project = {}
    for p in sorted(Path(inbox_dir).glob("*.md")):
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
    return entries_by_project


def regen_inbox_md(inbox_dir=INBOX_DIR, inbox_md=INBOX_MD):
    """INBOX.md를 inbox_dir 전체 기준으로 다시 쓴다. 기존 체크 상태는 origin 기준으로 보존(H-4)."""
    checked = parse_inbox_checklist(inbox_md)
    entries_by_project = _scan_inbox_entries(inbox_dir)
    Path(inbox_md).write_text(render_inbox_md(entries_by_project, checked), encoding="utf-8")
    return sum(len(v) for v in entries_by_project.values())


def _strip_status(raw):
    """인박스 노트 원문에서 frontmatter의 status 필드만 제거(승격 시 "검토 대기" 표시 해제).

    본문(정의/연결)과 나머지 메타(term/tags/origin/source 등)는 그대로 둔다 — 승격은 "옮기기"이지
    "다시 만들기"가 아니라서 승격 전 내용을 최대한 보존한다.
    """
    split = V.split_frontmatter(raw)
    meta = yaml.safe_load(split[0]) or {}
    meta.pop("status", None)
    fm = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, default_flow_style=False).strip()
    return f"---\n{fm}\n---\n{split[1]}"


def _extract_definition(body):
    """노트 본문에서 "## 정의" 섹션 텍스트만 뽑는다(notegen.render_note()가 쓰는 고정 형식 의존).

    형식이 안 맞는 노트(예: 직접 손으로 다르게 쓴 노트)를 만나도 예외를 던지지 않고 빈 문자열을
    반환한다 — HARV-003 중복 판정은 term만으로도 어느 정도 동작해야 한다(A-4, 형식 강제 안 함).
    """
    m = DEFINITION_RE.search(body)
    return m.group(1).strip() if m else ""


def find_duplicates(promote, notes_dir, embed_provider):
    """HARV-003: 승격 예정 항목 중 기존 vault 노트와 의미상 거의 같은 것을 찾아 분리한다.

    결정적 계산(같은 입력 -> 같은 임베딩)이므로 import_deonlv.apply_layer1_embed와 같은 이유로
    자동 커밋을 막지 않는다(I-6은 "생성"에만 적용, 이건 분류). embed_provider가 없거나
    사용 불가·기존 노트가 하나도 없으면 그대로 promote를 반환(강등, 조용히).

    반환: (still_promote, merges) — merges: [(src, target_note_path, raw, similarity), ...]
    target_note_path는 이미 존재하는 vault 노트(승격 대상이 아니라 "재등장"을 덧붙일 곳).
    """
    if not promote or embed_provider is None or not embed_provider.available():
        return promote, []
    existing_paths = list(V.iter_note_paths(notes_dir))
    if not existing_paths:
        return promote, []

    existing = []
    for p in existing_paths:
        split = V.split_frontmatter(p.read_text(encoding="utf-8"))
        if split is None:
            continue
        meta = yaml.safe_load(split[0]) or {}
        if not meta.get("term"):
            continue
        existing.append((p, meta["term"], _extract_definition(split[1])))
    if not existing:
        return promote, []

    cand_texts = []
    cand_terms = []
    for src, dest, raw in promote:
        split = V.split_frontmatter(raw)
        meta = yaml.safe_load(split[0]) or {}
        cand_terms.append(meta.get("term", ""))
        cand_texts.append(f"{meta.get('term', '')} {_extract_definition(split[1])}")
    existing_texts = [f"{t} {d}" for _, t, d in existing]

    emb_existing = embed_provider.embed(existing_texts)
    emb_cand = embed_provider.embed(cand_texts)
    if emb_existing is None or emb_cand is None:
        return promote, []

    import numpy as np
    sims = emb_cand @ emb_existing.T  # (candidates x existing)

    still_promote, merges = [], []
    for i, (src, dest, raw) in enumerate(promote):
        j = int(np.argmax(sims[i]))
        best_sim = float(sims[i][j])
        if best_sim >= DEDUP_SIM_THRESHOLD:
            merges.append((src, existing[j][0], raw, best_sim))
        else:
            still_promote.append((src, dest, raw))
    return still_promote, merges


def _append_reappearance(note_path, origin, entry_line):
    """기존 노트 본문 끝에 "## 재등장" 섹션(없으면 새로 만듦)으로 entry_line 한 줄을 덧붙인다.

    같은 origin이 이미 기록돼 있으면 아무것도 안 한다(idempotent — 재실행해도 중복 기록 없음).
    frontmatter는 건드리지 않는다.
    """
    raw = note_path.read_text(encoding="utf-8")
    if origin and origin in raw:
        return False
    split = V.split_frontmatter(raw)
    if split is None:
        return False
    fm, body = split
    if "## 재등장" in body:
        new_body = body.rstrip("\n") + f"\n{entry_line}\n"
    else:
        new_body = body.rstrip("\n") + f"\n\n## 재등장\n{entry_line}\n"
    note_path.write_text(f"---\n{fm}\n---\n{new_body}", encoding="utf-8")
    return True


def plan_apply(inbox_dir=INBOX_DIR, inbox_md=INBOX_MD, notes_dir=None, trash_dir=None, embed_provider=None):
    """INBOX.md 체크 상태 기준으로 승격/휴지통/병합 대상을 결정한다(파일 I/O 없음, plan_inbox()와 같은 이유).

    체크된 항목 -> notes/의 정식 위치(notegen.note_path, 주차 폴더)로 승격 예정. 목적지가 이미
    있으면(다른 경로로 이미 승격됐거나 우연히 같은 slug의 기존 노트가 있으면) **절대 덮어쓰지
    않고** 충돌로 분류해 인박스에 그대로 남긴다.
    미체크 항목 -> `.trash/harvest/`로 이동 예정(삭제 아님). 거기에도 이미 같은 이름이 있으면
    마찬가지로 충돌 처리(둘 다 보존, 아무것도 안 건드림).
    embed_provider를 주면(HARV-003, 옵션) 승격 예정 항목 중 기존 노트와 거의 같은 걸 찾아 "병합"
    으로 재분류한다(새 노트를 안 만들고 기존 노트에 "재등장" 기록만 추가) — 주지 않으면(기본값)
    이 단계는 건너뛰어 기존 동작과 완전히 같다(강등, I-6과 같은 원칙).

    반환: {"promote": [(src, dest, raw), ...], "trash": [(src, dest), ...],
           "conflicts": [(src, dest), ...], "merge": [(src, target_note_path, raw, similarity), ...]}
    """
    notes_dir = notes_dir or NOTES
    trash_dir = trash_dir or TRASH_DIR
    checked = parse_inbox_checklist(inbox_md)
    promote, trash, conflicts = [], [], []
    for p in sorted(Path(inbox_dir).glob("*.md")):
        raw = p.read_text(encoding="utf-8")
        split = V.split_frontmatter(raw)
        if split is None:
            continue
        meta = yaml.safe_load(split[0]) or {}
        if meta.get("status") != "new" or not meta.get("term") or not meta.get("created"):
            continue
        origin = meta.get("origin", "")
        if checked.get(origin):
            dest = G.note_path(meta, notes_dir)
            if dest.exists():
                conflicts.append((p, dest))
            else:
                promote.append((p, dest, raw))
        else:
            dest = Path(trash_dir) / p.name
            if dest.exists():
                conflicts.append((p, dest))
            else:
                trash.append((p, dest))
    promote, merge = find_duplicates(promote, notes_dir, embed_provider)
    return {"promote": promote, "trash": trash, "conflicts": conflicts, "merge": merge}


def do_apply(inbox_dir=INBOX_DIR, inbox_md=INBOX_MD, notes_dir=None, trash_dir=None, embed_provider=None):
    """plan_apply() 대로 실제 파일을 옮긴다.

    반환: {"promoted": [(src, dest), ...], "trashed": [(src, dest), ...],
           "conflicts": [(src, dest), ...], "merged": [(src, target_note_path), ...]}
    """
    plan = plan_apply(inbox_dir, inbox_md, notes_dir, trash_dir, embed_provider)
    promoted, trashed, merged = [], [], []
    for src, dest, raw in plan["promote"]:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(_strip_status(raw), encoding="utf-8")
        src.unlink()
        promoted.append((src, dest))
    for src, dest in plan["trash"]:
        dest.parent.mkdir(parents=True, exist_ok=True)
        src.rename(dest)
        trashed.append((src, dest))
    for src, target, raw, sim in plan["merge"]:
        split = V.split_frontmatter(raw)
        meta = yaml.safe_load(split[0]) or {}
        origin = meta.get("origin", "")
        entry_line = f"- {meta.get('created', '')} — {origin}: {meta.get('term', '')}"
        _append_reappearance(target, origin, entry_line)
        src.unlink()
        merged.append((src, target))
    return {"promoted": promoted, "trashed": trashed, "conflicts": plan["conflicts"], "merged": merged}


def main_apply():
    """`--apply`(HARV-005): INBOX.md 체크 상태를 실제 notes/에 반영. 체크→승격, 미체크→휴지통.
    `--dedup`(HARV-003, 옵션): 승격 예정 중 기존 노트와 거의 같은 건 새로 안 만들고 "재등장"으로 병합.

    스테이징(harvest())과 별도 커밋 접두어(`harvest-apply:`)를 쓴다 — 승격만 되돌리거나
    스테이징만 되돌리기 쉽게 하려는 설계(integration_overview §3.2 G5).
    """
    dry_run = "--dry-run" in sys.argv
    do_commit = "--no-commit" not in sys.argv
    dedup = "--dedup" in sys.argv

    embed_provider = None
    if dedup:
        import enrich as EN
        embed_provider = EN.EmbedProvider()
        if not embed_provider.available():
            print("[harvest-apply] --dedup 요청했지만 임베딩 모델 사용 불가 — 중복 병합 건너뜀"
                  "(강등, I-6과 같은 원칙).", file=sys.stderr)

    plan = plan_apply(INBOX_DIR, INBOX_MD, NOTES, TRASH_DIR, embed_provider)
    print(f"[harvest-apply] 승격 대상 {len(plan['promote'])} / 병합 대상 {len(plan['merge'])} / "
          f"휴지통 대상 {len(plan['trash'])} / 충돌(건너뜀) {len(plan['conflicts'])}")
    for src, dest, _ in plan["promote"]:
        print(f"  [승격] {src.relative_to(ROOT)} -> {dest.relative_to(ROOT)}")
    for src, target, _, sim in plan["merge"]:
        print(f"  [병합 {sim:.3f}] {src.relative_to(ROOT)} -> {target.relative_to(ROOT)}(재등장으로 추가)")
    for src, dest in plan["trash"]:
        print(f"  [휴지통] {src.relative_to(ROOT)} -> {dest.relative_to(ROOT)}")
    for src, dest in plan["conflicts"]:
        print(f"  [충돌 — 건너뜀] {src.relative_to(ROOT)} (목적지 이미 있음: {dest.relative_to(ROOT)})",
              file=sys.stderr)

    if dry_run:
        return
    if not plan["promote"] and not plan["trash"] and not plan["merge"]:
        print("[harvest-apply] 처리할 항목 없음(모두 충돌이거나 인박스가 비어있음).")
        return

    result = do_apply(INBOX_DIR, INBOX_MD, NOTES, TRASH_DIR, embed_provider)
    promoted, trashed, merged = result["promoted"], result["trashed"], result["merged"]
    total = regen_inbox_md(INBOX_DIR, INBOX_MD)
    print(f"[harvest-apply] 완료 — 승격 {len(promoted)} / 병합 {len(merged)} / 휴지통 {len(trashed)}. "
          f"{INBOX_MD.relative_to(ROOT)} 갱신됨(남은 대기 {total}건).")

    rel_paths = [p.relative_to(ROOT) for pair in promoted for p in pair]
    rel_paths += [p.relative_to(ROOT) for pair in trashed for p in pair]
    rel_paths += [p.relative_to(ROOT) for pair in merged for p in pair]
    rel_paths += [INBOX_MD.relative_to(ROOT)]
    if commit(rel_paths, f"harvest-apply: {len(promoted)} promoted, {len(merged)} merged, "
                          f"{len(trashed)} trashed", enabled=do_commit):
        print("  커밋됨.")


def main():
    def arg(flag, default=""):
        if flag in sys.argv:
            i = sys.argv.index(flag)
            if i + 1 < len(sys.argv):
                return sys.argv[i + 1]
        return default

    if "--apply" in sys.argv:
        main_apply()
        return

    project = arg("--project")
    src = arg("--src")
    if not project or not src:
        sys.exit('사용법: python scripts/harvest.py --project <이름> --src <로컬 git 저장소 경로> '
                  '[--limit N] [--dry-run] [--no-commit]\n'
                  '       python scripts/harvest.py --apply [--dry-run] [--no-commit] [--dedup]  (HARV-005/003)')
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
    # — stats.py의 _index.md와 같은 이유로 파생 산출물은 매번 덮어쓴다. 기존 체크 상태는 origin
    # 기준으로 보존한다(HARV-005) — 안 그러면 harvest-apply 전에 make harvest를 다시 돌렸을 때
    # 사람이 이미 체크해둔 항목이 전부 미체크로 리셋돼버린다.
    total = regen_inbox_md(INBOX_DIR, INBOX_MD)
    print(f"[harvest] {INBOX_MD.relative_to(ROOT)} 갱신됨 ({total}건).")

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
