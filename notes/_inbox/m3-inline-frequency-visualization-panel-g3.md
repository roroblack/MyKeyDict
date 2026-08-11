---
term: M3 inline frequency visualization panel (G3)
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
origin: MyKeyDict@d0ad0eb
status: new
---

## 정의
Adds a "빈도" (frequency) toggle to both graph.html (2D) and
graph-3d.html (3D) that opens an overlay with a period selector
(전체/year/month/week, built dynamically from the actual node data)
and two word clouds: tags (sized by occurrence count) and keywords
(sized by degree, since term IDs are unique by design so a literal
repeat-count is always 1 — degree is the meaningful "how central is
this keyword" proxy instead).

## 연결
- (같은 주제 글 없음)
