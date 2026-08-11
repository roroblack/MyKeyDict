---
term: build 3D click zooms in too aggressively, 2D can't zoom out to fit all nodes
aliases: []
created: '2026-08-11'
tags:
- fix
- MyKeyDict
links: []
review:
  last: '2026-08-11'
  interval: 1
  ease: 2.5
  reps: 0
source: harvest
origin: MyKeyDict@9478673
status: new
---

## 정의
Two real bugs reported by the user while actually using the graph
views, both from the same root cause: hardcoded magic numbers that
worked for whatever small graph the original examples were built
against, but don't scale with this vault's actual force-directed
layout (node coordinates now spanning thousands of units after M-Import
added 65 notes).

## 연결
- (같은 주제 글 없음)
