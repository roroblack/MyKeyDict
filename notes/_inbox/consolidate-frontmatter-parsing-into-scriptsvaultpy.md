---
term: consolidate frontmatter parsing into scripts/vault.py
aliases: []
created: '2026-08-06'
tags:
- refactor
- MyKeyDict
links: []
review:
  last: '2026-08-06'
  interval: 1
  ease: 2.5
  reps: 0
source: harvest
origin: MyKeyDict@9f75a05
status: new
---

## 정의
build.py/review.py/stats.py each reimplemented frontmatter regex parsing,
the "_"-prefixed-file skip rule, and review-due-date math
(days_until_review/due_in/due_days — three near-identical copies). A fix
to one wouldn't propagate to the others. New scripts/vault.py centralizes
iter_note_paths(), split_frontmatter(), WIKILINK_RE, and
days_until_review(); the three scripts now call it. review.py's due_in()
wraps it to preserve its existing -9999-for-unset contract.

## 연결
- (같은 주제 글 없음)
