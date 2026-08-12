"""Daily journal capture tests using only synthetic temporary workspaces."""
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import harvest as HV  # noqa: E402
import journal as J  # noqa: E402


def _meta(path):
    raw = path.read_text(encoding="utf-8")
    frontmatter = raw.split("---\n", 2)[1]
    return yaml.safe_load(frontmatter)


def test_today_journal_is_created_once(tmp_path):
    day = __import__("datetime").date(2026, 8, 12)
    path = J.ensure_today_journal(tmp_path / ".journal", day)
    assert path.exists() and path.read_text(encoding="utf-8") == ""
    path.write_text("- keep this", encoding="utf-8")
    assert J.ensure_today_journal(tmp_path / ".journal", day).read_text(encoding="utf-8") == "- keep this"


def test_parse_bullets_and_incremental_watermark(tmp_path):
    journal_dir = tmp_path / ".journal"
    journal_dir.mkdir()
    path = journal_dir / "2026-08-12.md"
    path.write_text("intro\n- first\n\n- second\n- third\n- \n", encoding="utf-8")
    posts, marks = J.collect_journal_posts(journal_dir, {"journal": {"2026-08-12": 1}})
    assert [p["term"] for p in posts] == ["second", "third"]
    assert posts[0]["origin"] == "journal@2026-08-12:2"
    assert posts[0]["definition"] == "second"
    assert marks == {"2026-08-12": 3}


def test_multiple_dates_are_scanned(tmp_path):
    journal_dir = tmp_path / ".journal"
    journal_dir.mkdir()
    (journal_dir / "2026-08-11.md").write_text("- older", encoding="utf-8")
    (journal_dir / "2026-08-12.md").write_text("- newer", encoding="utf-8")
    posts, _ = J.collect_journal_posts(journal_dir)
    assert [(p["created"], p["term"]) for p in posts] == [("2026-08-11", "older"), ("2026-08-12", "newer")]


def test_harvest_reuses_write_inbox_and_regenerates_with_existing_candidate(tmp_path):
    journal_dir = tmp_path / ".journal"
    journal_dir.mkdir()
    (journal_dir / "2026-08-12.md").write_text("- journal idea", encoding="utf-8")
    inbox = tmp_path / "notes" / "_inbox"
    inbox_md = tmp_path / "INBOX.md"
    existing = {"term": "git idea", "definition": "git idea", "topic": "p",
                "tags": ["harvest"], "created": "2026-08-12", "source": "harvest",
                "origin": "p@abc1234", "status": "new"}
    HV.write_inbox([existing], inbox)
    state_file = tmp_path / ".harvest" / "state.json"
    J.harvest_journals(journal_dir=journal_dir, inbox_dir=inbox, inbox_md=inbox_md,
                       state_file=state_file, root=tmp_path, do_commit=False)
    assert (inbox / "journal-idea.md").exists()
    content = inbox_md.read_text(encoding="utf-8")
    assert "git idea" in content and "journal idea" in content
    assert _meta(inbox / "journal-idea.md")["tags"] == ["journal"]


def test_watermark_only_new_lines_on_rerun(tmp_path):
    journal_dir = tmp_path / ".journal"
    journal_dir.mkdir()
    path = journal_dir / "2026-08-12.md"
    path.write_text("- first", encoding="utf-8")
    inbox = tmp_path / "inbox"
    state_file = tmp_path / "state.json"
    J.harvest_journals(journal_dir=journal_dir, inbox_dir=inbox, inbox_md=tmp_path / "INBOX.md",
                       state_file=state_file, root=tmp_path, do_commit=False)
    path.write_text("- first\n- second", encoding="utf-8")
    posts, written = J.harvest_journals(journal_dir=journal_dir, inbox_dir=inbox,
                                        inbox_md=tmp_path / "INBOX.md", state_file=state_file,
                                        root=tmp_path, do_commit=False)
    assert [p["term"] for p in posts] == ["second"]
    assert len(written) == 1


def test_dry_run_writes_nothing(tmp_path):
    journal_dir = tmp_path / ".journal"
    journal_dir.mkdir()
    (journal_dir / "2026-08-12.md").write_text("- preview", encoding="utf-8")
    inbox = tmp_path / "inbox"
    inbox_md = tmp_path / "INBOX.md"
    state_file = tmp_path / "state.json"
    J.harvest_journals(journal_dir=journal_dir, inbox_dir=inbox, inbox_md=inbox_md,
                       state_file=state_file, dry_run=True, do_commit=False)
    assert not inbox.exists() and not inbox_md.exists() and not state_file.exists()
