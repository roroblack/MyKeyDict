---
term: LSTM
aliases: [장단기 메모리]
created: 2026-06-29
tags: [rnn, sequence]
links: [Embedding, RFM]
review:
  last: 2026-06-29
  interval: 2
  ease: 2.4
  reps: 1
---

## 정의
게이트 구조로 장기 의존성을 학습하는 순환 신경망.

## 핵심
- 입력/망각/출력 게이트로 정보 흐름을 조절한다.
- 이탈 예측에서 시계열 (N_users, 30, 4) 입력에 사용.
