---
term: new.py YAML injection + empty-slug bugs before M-Import lands
aliases: []
created: '2026-08-06'
tags:
- fix
- MyKeyDict
links: []
review:
  last: '2026-08-06'
  interval: 1
  ease: 2.5
  reps: 0
source: harvest
origin: MyKeyDict@a72fa15
status: new
---

## 정의
term을 f-string으로 직접 조립한 frontmatter가 ": "(콜론+공백) 포함 term에서
YAML mapping으로 오인되어 build.py/review.py 파싱을 실패시켰다. DeonLv 글 제목이
정확히 이 형태라 IMP-003(노트 생성기) 착수 시 바로 부딪힐 문제였다. yaml.safe_dump
기반 build_content()로 교체. slug()가 특수문자뿐인 term에서 빈 문자열을 반환해
파일명이 '.md'가 되던 문제도 'untitled' 폴백으로 수정.

## 연결
- (같은 주제 글 없음)
