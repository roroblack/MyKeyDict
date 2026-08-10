---
term: '0512 학습 노트: MySQL 제약조건과 DML — 자료형보다 한 층 더 강한 차단막'
aliases: []
created: '2026-05-12'
tags:
- 일자
- mysql
links:
- MySQL InnoDB 내부 구조 완전 분석
- '0511 학습 노트: MySQL DBMS 입문'
- '0513 학습 노트: SELECT · WHERE · JOIN — 행을 골라내고 합치는 6 절 구문의 실행 순서'
- MySQL 명령어 체계 정리 — DML · DDL · DCL · TCL 의 4분면
review:
  last: '2026-05-12'
  interval: 1
  ease: 2.5
  reps: 0
source: deonlv
origin: day0512_mysql_constraints.html
url: https://github.com/roroblack/DeonLv/blob/main/.blog/sql/day0512_mysql_constraints.html
---

## 정의
3주차 2일차 — DAY1에서 'INSERT 시점에 자료형이 차단된다'고 봤다. 그런데 같은 키를 두 번 넣으면? 다른 테이블 키를 잘못 참조하면? 자료형 위에 한 층 더 쌓인 제약조건(PK/UK/FK/CHECK/NN)을 DAY2_constraint_alter.sql 실행 결과로 추적.

## 연결
- [[MySQL InnoDB 내부 구조 완전 분석]]
- [[0511 학습 노트: MySQL DBMS 입문]]
- [[0513 학습 노트: SELECT · WHERE · JOIN — 행을 골라내고 합치는 6 절 구문의 실행 순서]]
- [[MySQL 명령어 체계 정리 — DML · DDL · DCL · TCL 의 4분면]]
