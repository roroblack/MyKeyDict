---
term: M2 weekly rollup (G2) - stats.py --rollup
aliases: []
created: '2026-08-10'
tags:
- feat
- MyKeyDict
links: []
review:
  last: '2026-08-10'
  interval: 1
  ease: 2.5
  reps: 0
source: harvest
origin: MyKeyDict@dd66283
status: new
---

## 정의
Adds group_by_week/render_rollup/write_rollups to scripts/stats.py so
each notes/YYYY/Wnn/ folder gets an _index.md summarizing that week's
additions (term + tags) and their current review status. Unlike
new.py/notegen.py's idempotent-skip, this always overwrites — it's a
derived artifact nobody hand-edits, same spirit as dist/graph.html,
except this one gets committed (it lives inside notes/ specifically so
it's browsable directly on GitHub/Obsidian without a build step).

## 연결
- (같은 주제 글 없음)
