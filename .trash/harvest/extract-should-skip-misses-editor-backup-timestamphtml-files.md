---
term: extract should_skip misses editor .backup_<timestamp>.html files
aliases: []
created: '2026-08-07'
tags:
- fix
- MyKeyDict
links: []
review:
  last: '2026-08-07'
  interval: 1
  ease: 2.5
  reps: 0
source: harvest
origin: MyKeyDict@3278a05
status: new
---

## 정의
Found running IMP-005's real dry-run against the actual 67-post DeonLv
checkout: retrospective_w4.html has two editor-generated backup
copies (retrospective_w4.backup_20260525_163146.html and
...backup_20260525_1818.html) that should_skip() didn't recognize.
They parsed to the same term as the original, so notegen's slug
dedupe caught the collision — but sorted(rglob(...)) puts "backup" <
"html" alphabetically, so a backup file won the "first wins" dedupe
instead of the real post.

## 연결
- (같은 주제 글 없음)
