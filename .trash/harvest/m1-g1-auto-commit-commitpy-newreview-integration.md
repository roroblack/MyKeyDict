---
term: M1 G1 auto-commit (commit.py + new/review integration)
aliases: []
created: '2026-07-03'
tags:
- feat
- MyKeyDict
links: []
review:
  last: '2026-07-03'
  interval: 1
  ease: 2.5
  reps: 0
source: harvest
origin: MyKeyDict@334581a
status: new
---

## 정의
- scripts/commit.py: is_git_repo/commit, git 없으면 경고+건너뜀(예외 안 삼킴),
  git add/commit 명시 경로만(무관 파일 격리 H-6)
- new.py: 생성 후 add(Wnn): <term> 자동 커밋(기본 ON, --no-commit)
- review.py: 세션 종료 시 review: N cards 일괄 커밋, 조기 q 종료 처리
- Makefile: test 타깃·NOCOMMIT 패스스루 / README: 자동 커밋 절
- tests/test_commit.py: 7 passed. H-3 5케이스 통과. build 회귀 OK
- 보고서 2종 + 트래커/HISTORY/TODO 갱신. 폴백/하드코딩 없음

## 연결
- (같은 주제 글 없음)
