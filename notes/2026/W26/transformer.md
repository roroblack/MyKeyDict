---
term: Transformer
aliases: [트랜스포머]
created: 2026-06-30
tags: [transformer, nlp, architecture]
links: [Attention, Embedding, Softmax]
review:
  last: 2026-06-30
  interval: 1
  ease: 2.5
  reps: 1
---

## 정의
어텐션만으로 시퀀스를 처리하는 인코더-디코더 아키텍처.

## 핵심
- "Attention Is All You Need"(2017)에서 제안됨.
- RNN/CNN 없이 self-attention 으로 전역 의존성을 학습한다.

## 연결
- `Attention` 을 핵심 연산으로 쌓아 만든다.
