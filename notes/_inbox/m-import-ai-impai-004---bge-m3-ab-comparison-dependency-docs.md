---
term: M-Import-AI IMPAI-004 - BGE-M3 A/B comparison + dependency docs
aliases: []
created: '2026-08-11'
tags:
- docs
- MyKeyDict
links: []
review:
  last: '2026-08-11'
  interval: 1
  ease: 2.5
  reps: 0
source: harvest
origin: MyKeyDict@c2fe859
status: new
---

## 정의
Ran a real A/B against KURE-v1 on the actual 65-post dataset: BGE-M3
(the fallback candidate named in the original model-selection
research, report_20260701_1046) categorized 11/13 previously-uncategorized
posts above the 0.55 threshold vs KURE-v1's 10/13. But 12 of the 13
picked the identical category either way — the lone disagreement
("승승장구몰 AI 커머스 에이전트 통합 캡스톤", 회고 vs 일자) is a
genuinely ambiguous post, not a case where one model is demonstrably
right. Decision: keep KURE-v1 as default — already validated through
IMPAI-001-003, Korean-specialized per the original research's #1
pick, and switching wouldn't provide a clear accuracy win to justify
the re-validation cost. Qwen3-Embedding (the research's "challenger")
wasn't tested — not cached locally, and the BGE-M3 result already
showed model choice isn't moving the needle much, so skipped for now
(noted as explicitly out of scope, not silently dropped).

## 연결
- (같은 주제 글 없음)
