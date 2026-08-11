---
term: M4 M4-002/003 - offline persistence verification + README fixes
aliases: []
created: '2026-08-11'
tags:
- docs
- MyKeyDict
links: []
review:
  last: '2026-08-11'
  interval: 1
  ease: 2.5
  reps: 0
source: harvest
origin: MyKeyDict@36d2a16
status: new
---

## 정의
M4-002: rebuilt graph.html/graph-3d.html against the real 73-note
vault and opened both in-browser with network monitoring on. Zero
network requests on either page (2D shows one entry — its own file://
load; 3D shows none at all), while both render fully (3D confirmed via
live JS state: 73 nodes / 141 edges / 48 overdue, matching the real
data). Cross-checked statically too: every https:// string in the
built HTML is either an SVG XML namespace URI or a copyright/citation
comment inside vendored code — no <script src=> or <link href=>
attempting a real fetch.

## 연결
- (같은 주제 글 없음)
