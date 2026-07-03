---
term: Attention
aliases: [어텐션, 주의 메커니즘]
created: 2026-06-30
tags: [transformer, nlp]
links: [Transformer, Softmax, Query-Key-Value, Embedding]
review:
  last: 2026-06-30
  interval: 1
  ease: 2.5
  reps: 1
---

## 정의
입력 토큰들 중 지금 계산에 더 중요한 것에 가중치를 크게 주는 메커니즘.

## 핵심
- 시퀀스 내 임의 위치 간 관계를 거리에 상관없이 직접 연결한다.
- [[Transformer]] 의 핵심 연산이며, RNN과 달리 병렬 계산이 가능하다.

## 연결
- [[Query-Key-Value]] 세 행렬로 가중치를 계산한다.
- [[Softmax]] 로 가중치를 확률 분포로 정규화한다.
