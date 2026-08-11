---
term: M-Import IMP-004 import_deonlv.py CLI (framework core complete)
aliases: []
created: '2026-08-06'
tags:
- feat
- MyKeyDict
links: []
review:
  last: '2026-08-06'
  interval: 1
  ease: 2.5
  reps: 0
source: harvest
origin: MyKeyDict@12b05cb
status: new
---

## 정의
Wires extract.py (IMP-001/002) and notegen.py (IMP-003) together:
collect_posts() recursively rglobs --src for *.html (works regardless
of nesting depth, since the real DeonLv source turned out to have
moved to .blog/<topic>/ subfolders after IMP-003 was written), filters
via should_skip, maps categories from the root index.html, and builds
each post's provenance url as <repo_url>/blob/<branch>/<rel_path>.

## 연결
- (같은 주제 글 없음)
