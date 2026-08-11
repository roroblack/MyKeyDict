---
term: M-Harvest 1st slice - git-log scanner + inbox staging (HARV-001/002/004)
aliases: []
created: '2026-08-11'
tags:
- feat
- MyKeyDict
links: []
review:
  last: '2026-08-11'
  interval: 1
  ease: 2.5
  reps: 0
source: harvest
origin: MyKeyDict@2ede370
status: new
---

## 정의
Scoped down from the original G5 design after checking with the user:
test_workspace/ has 17 real projects and some (ssh_setting,
auto_git_push, wg-home-domain.conf) sound like they could hold
credentials, so rather than assume "scan everything is fine," asked
first. Decision: this slice only scans MyKeyDict's own git log —
duplicate-merge (HARV-003), the apply/promote step (HARV-005), and
scanning other projects with include/exclude + secret exclusion
(HARV-006) are explicitly deferred to a follow-up slice.

## 연결
- (같은 주제 글 없음)
