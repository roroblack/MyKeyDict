---
term: M-Import IMP-001 extraction core (extract.py)
aliases: []
created: '2026-07-06'
tags:
- feat
- MyKeyDict
links: []
review:
  last: '2026-07-06'
  interval: 1
  ease: 2.5
  reps: 0
source: harvest
origin: MyKeyDict@414738c
status: new
---

## 정의
- scripts/extract.py: parse_post/should_skip/topic_of/date_of, 표준 html.parser만(의존성 0)
- term: og:title→title→h1→파일명 폴백 / definition: meta description→og:description→h2 + 200자 트림
- dedupe: _base64/.old/index 제외 / topic: day0527_ml_intro→ml / date: dayMMDD→날짜
- tests/test_extract.py (+fixtures): 7 passed, 누적 14. 실데이터 3글(ml/mysql/svm) 파싱 확인
- 관찰: term=제목전체(장황)→짧은키워드는 M-Import-AI. 계획서 plan_M-Import 추가

## 연결
- (같은 주제 글 없음)
