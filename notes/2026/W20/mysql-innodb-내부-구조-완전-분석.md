---
term: MySQL InnoDB 내부 구조 완전 분석
aliases: []
created: '2026-05-11'
tags:
- 일자
- mysql
links:
- '0511 학습 노트: MySQL DBMS 입문'
- '0512 학습 노트: MySQL 제약조건과 DML — 자료형보다 한 층 더 강한 차단막'
- '0513 학습 노트: SELECT · WHERE · JOIN — 행을 골라내고 합치는 6 절 구문의 실행 순서'
- MySQL 명령어 체계 정리 — DML · DDL · DCL · TCL 의 4분면
review:
  last: '2026-05-11'
  interval: 1
  ease: 2.5
  reps: 0
source: deonlv
origin: day0511_mysql_btree.html
url: https://github.com/roroblack/DeonLv/blob/main/.blog/sql/day0511_mysql_btree.html
---

## 정의
MySQL의 컬럼이 저장될 때 내부에서 무슨 일이 일어나는가 — B+Tree 선택 이유, 클러스터드 인덱스, Adaptive Hash Index, InnoDB Buffer Pool, 페이지 분할/병합, AUTO_INCREMENT, 락프리 동시성을 MySQL 공식 문서와 mysql-server 깃허브 소스코드(btr0cur.cc, btr0sea.cc, buf…

## 연결
- [[0511 학습 노트: MySQL DBMS 입문]]
- [[0512 학습 노트: MySQL 제약조건과 DML — 자료형보다 한 층 더 강한 차단막]]
- [[0513 학습 노트: SELECT · WHERE · JOIN — 행을 골라내고 합치는 6 절 구문의 실행 순서]]
- [[MySQL 명령어 체계 정리 — DML · DDL · DCL · TCL 의 4분면]]
