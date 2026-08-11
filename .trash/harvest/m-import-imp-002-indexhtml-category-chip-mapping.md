---
term: M-Import IMP-002 index.html category-chip mapping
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
origin: MyKeyDict@548cba0
status: new
---

## 정의
Added parse_index()/category_of()/tags_for() to scripts/extract.py.
Markup grounded in the real file (not guessed, RULE A-2): fetched
raw.githubusercontent.com/roroblack/DeonLv/main/index.html directly
and confirmed the structure is
<li class="retro|day|prac|misc"><span class="tag">label</span>
<a href="file.html">...</a></li> under <h2 class="grp"> groups.
category_of() returns None for files absent from the index instead of
defaulting to a category, so IMP-003 decides the fallback explicitly
rather than this layer silently picking one (A-4). tags_for() puts the
category first per the existing "first tag = graph node color"
convention.

## 연결
- (같은 주제 글 없음)
