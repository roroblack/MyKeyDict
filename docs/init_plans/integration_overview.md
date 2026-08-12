# MyKeyDict — 프로토타입 통합 설계 (Integration Overview)

> **작성**: 2026-06-30 17:48
> **목적**: 두 AI 프로토타입(claude / manus)의 장점을 하나의 시스템으로 통합하기 위한 설계 근거.
> 이 문서는 *왜 이렇게 합치는가*를 정하고, 실제 실행 단계는 `docs/plans/`의 계획서가 맡는다.
> **규칙**: [RULE.md](../../RULE.md)

---

## 1. 프로젝트 목표

학습한 키워드를 **마크다운으로 기록 → 키워드 간 연결을 시각화 → 간격 반복으로 복습**하는
개인 지식 사전. 핵심 가치는 **file over app**: 어떤 외부 서비스가 종료돼도 내 파일만으로
영원히 혼자 돌아가야 한다.

---

## 2. 두 프로토타입 비교

| 항목 | **claude / keyword-vault** | **manus / keyword_dictionary** |
|---|---|---|
| 데이터 모델 | 키워드 1개 = 파일 1개, YAML frontmatter(term/tags/links/review) | 주차 파일 1개에 `- [ ] 키워드: 설명` 줄 누적 |
| 링크/관계 | `[[위키링크]]` + frontmatter `links` → 그래프 엣지 | 없음 (월→키워드 단순 트리) |
| 시각화 | D3.js force-directed 그래프, **단일 HTML 인라인**(오프라인 영속) | D2 마인드맵 PNG, 외부 `manus-render-diagram` 의존 |
| 복습 | **SM-2 간격반복** (`review.py`) | 없음 |
| 자동화 | `make save`(수동 build+commit) | **키워드 추가 시 자동 git 커밋** |
| 코드 규모 | 4 스크립트(new/build/review/stats), build.py 385줄 | 2 스크립트(~100줄) |
| 부가 | Makefile, stats 집계, 실제 노트 8개 | 주간 템플릿, 간단한 온보딩 |
| 영속성 | 인터넷/CDN 불필요, 표준 라이브러리+PyYAML | 외부 렌더 도구 필요 → 영속성 약함 |

근거 파일:
- claude: `prototype/claude/keyword-vault/README.md`, `scripts/*.py`, `notes/2026/W26/*.md`
- manus: `prototype/manus/keyword_dictionary/README.md`, `scripts/manage_keywords.py:36-41`(자동커밋), `scripts/generate_visuals.py:44-50`(외부 렌더 의존)

---

## 3. 통합 결정 (Decision)

### 3.1 베이스 = claude / keyword-vault

데이터 모델·링크·복습·오프라인 시각화·영속성 모두에서 우월하다. 그대로 토대로 삼는다.

### 3.2 manus에서 이식할 장점 (Grafts)

| ID | 이식 항목 | 출처 | 통합 방식 |
|---|---|---|---|
| **G1** | 키워드 추가 시 **자동 git 커밋** | manus `manage_keywords.py:36-41` | `new.py`/`review.py`에 `--commit` 옵션 + 헬퍼 `commit.py`. 기본은 켜고, `--no-commit`로 끔. 커밋 메시지는 keyword-vault 컨벤션(`add(Wnn):`/`review:`) 유지 |
| **G2** | **주간 롤업 뷰** (한 주에 추가/복습한 키워드 한눈에) | manus `Week_WW.md` 주차 노트 개념 | `stats.py`를 확장해 주차별 인덱스 마크다운(`notes/YYYY/Wnn/_index.md`) 자동 생성. 데이터는 여전히 키워드=파일(중복 저장 안 함), 인덱스는 파생 산출물 |
| **G3** | **워드클라우드 / 빈도 시각화** | manus README §4 향후 제안 | `build.py`의 그래프에 "기간별 태그·키워드 빈도" 패널 추가. **외부 도구 없이** 인라인 SVG/HTML로 그림 (file-over-app 준수, manus의 외부 렌더 의존은 **버림**) |
| **G4** | **외부 저장소 임포터** (GitHub 학습 블로그 → 키워드 노트) + **로컬 모델 보강** | 사용자 저장소 [roroblack/DeonLv](https://github.com/roroblack/DeonLv) | HTML 글에서 term/정의/tags/links 추출해 `notes/`에 노트 생성. **Layer 0 규칙 기반**(파일명·메타·범주칩·헤딩, 의존성 0) 기본 + **Layer 1 로컬 임베딩**(범주 자동분류·연결) / **Layer 2 로컬 생성 LLM**(정의 초안) 옵션. 전부 **로컬**이라 R0-5 유지. 모델 선정 근거·순위는 [report_20260701_1046.md](../reports/report_20260701_1046.md) |

**G4 소스 분석 (근거)**: DeonLv = GitHub Pages 학습 블로그. 고유 글 **56개**(+`_base64` 이미지판 36 / `.old` 1 중복).
각 글에 `og:title`·`meta description`·`CH 01~08` 소제목 등 **구조화 메타데이터** 보유.
`index.html`에 글마다 **범주 칩 존재**: `일자(31)·회고(10)·실습(7)·기타(4)`. "선택한 범주별 표시"는 keyword-vault의
**기존 태그 필터**에 이 범주/주제를 태그로 실어 그대로 연결한다.

**G4 모델 결정 (report_20260701_1046 §2·§3·§6b·§6c)**: 범주 분류·연결(Layer 1)=**KURE-v1**(한국어 특화, base BGE-M3, MIT; 도전자 Qwen3-Embedding 0.6B/4B, 폴백 BGE-M3 — EmbeddingGemma는 한국어 부적합),
정의 초안(Layer 2, 옵션)=**Gemma 4 E4B**(최신·Apache 2.0·멀티모달; 한국어 텍스트 대안 Qwen 3.5/3.6 4B). 최종은 실제 글 A/B(IMPAI-004).
규칙 기반 먼저(M-Import) → 모델 보강(M-Import-AI)으로 변경 격리(H-6). *주: Gemma 4는 생성 LLM(Layer 2)이며 임베딩(Layer 1 KURE)을 대체하지 않음.*

| **G5** | **워크스페이스 하베스터** (내 개발 활동 변경사항 → 키워드 노트, 지속 업데이트) | 사용자 제안 (2026-07-01) | 상위 작업폴더 지정 → 하위 프로젝트 **변경 감지**(git log/diff 증분 + non-git 파일 폴백) → **G4와 동일한 추출 파이프라인**(Layer 0/1/2) → **별도 키워드-볼트 레포**에 노트 upsert·자동 커밋. G4를 "임포터 프레임워크"로 승격하고 소스 하나를 더 얹는 구조 |

**G5 소스 분석 (근거)**: 상위 폴더 `test_workspace/`에 프로젝트 10개. `jira_for_me`는 git 레포로 커밋 메시지가
키워드 풍부(`fix: bootstrap TDZ 버그 수정 + randomBytes 정적 import`). 다수 프로젝트는 **git 미초기화("plain")**
→ 변경 감지는 git 로그 + **파일시스템(mtime/해시) 폴백** 둘 다 필요.

**G5 반영 방식 결정 (사용자 선택: 하이브리드 + 인박스 리뷰)**:
- **스테이징**: 후보는 `notes/_inbox/`에 `status: new`·`source: harvest`·`origin: <project>@<commit>`로 씀(본 노트에 즉시 안 섞음).
- **체크리스트 인박스**: `INBOX.md` 자동 생성(프로젝트별 그룹, `- [ ] term — 요약 (origin)` + 링크). 여기서 훑고·수정·판정.
- **일괄 반영**: `make harvest-apply` — 체크됨 → `notes/YYYY/Wnn/` 승격(status→confirmed), 미체크+오래됨 → `.trash/`(하드삭제 X).
- **중복 병합**(품질 최대 레버): 신규 후보가 기존 노트와 동일·의미근접(KURE 유사도)이면 새 노트 대신 기존에 "재등장" append 제안.
- **신뢰도 임계값**: 고신뢰(식별자·명확한 새 용어) 자동 승격, 저신뢰 인박스行. **git 격리**: `harvest:` 접두 커밋, 승인은 별도 커밋(revert 용이). `auto_git_push` 재사용 가능.
- 그래프 보너스: `status: new` 노드는 점선/"NEW" 뱃지 + "new만 보기" 필터(기존 태그 필터에 얹음).

### 3.3 버리는 것 (Rejected)

- manus의 **단일파일 누적 데이터 모델** — 키워드 간 연결·개별 복습 불가. 채택하지 않는다.
- manus의 **`manus-render-diagram` 외부 의존** — 종료되면 시각화 불능. R0-5(file over app) 위반.
- claude의 **수동 `make save`만** 쓰는 흐름 — G1으로 자동 커밋을 더해 보완.

---

## 4. 목표 폴더 구조 (통합 후)

Modulyth 컨벤션(루트=거버넌스+코드, `docs/`=문서)을 따른다. 키워드-볼트 본체를 루트로 승격한다.

```
MyKeyDict/
├── RULE.md                 # 작업 규칙 (완료)
├── HISTORY.md              # 작업 기록 (완료)
├── README.md              # 통합본 사용자 문서 (M1)
├── Makefile               # new/build/review/list/stats/save (keyword-vault 차용)
├── requirements.txt       # pyyaml
├── notes/YYYY/Wnn/*.md    # 키워드 노트(데이터) + _index.md(파생, G2)
├── scripts/
│   ├── new.py             # 키워드 생성 (+G1 자동 커밋)
│   ├── build.py           # 단일 HTML 그래프 (+G3 빈도 패널)
│   ├── review.py          # SM-2 복습 (+G1 자동 커밋)
│   ├── stats.py           # 주/월/연 집계 (+G2 주간 인덱스 생성)
│   └── commit.py          # G1 공용 git 커밋 헬퍼 (신규)
├── templates/keyword.md
├── vendor/d3.min.js       # 영속성 위해 커밋
├── dist/graph.html        # 빌드 산출물(.gitignore)
├── tests/                 # 스크립트 검증 (H-1)
├── docs/{init_plans,plans,reports,todo_list}/
└── prototype/             # 원본 2종 보존 (참조용, 건드리지 않음)
```

---

## 5. 불변식 (Invariants) — H-7

- **I-1.** 데이터의 단일 출처는 키워드 노트(`notes/.../term.md`). `_index.md`·`dist/graph.html`·
  워드클라우드는 모두 **파생 산출물**이며 노트에서 다시 만들 수 있다.
- **I-2.** 노드 ID = `term` (유일). 링크는 frontmatter `links` + 본문 `[[위키링크]]` **양쪽**을 인식.
- **I-3.** `dist/graph.html`은 **인터넷 없이** 열린다(D3 인라인). 런타임 외부 의존 0.
- **I-4.** Python은 빌드·복습 때만 필요. 표준 라이브러리 + PyYAML 외 의존 추가 금지(추가 시 §5 리포트).
- **I-5.** 자동 커밋(G1)은 **옵션**이며 git 미초기화·git 부재 시 **조용히 건너뛰되 경고를 출력**한다
  (manus처럼 예외를 완전히 삼키지 않는다 — A-5).
- **I-6.** G4 로컬 모델은 **임포트 시 1회 실행하는 선택적 보강 레이어**. 뷰어(`graph.html`)와 기본
  임포터(Layer 0)는 모델 없이 동작. 모델 출력은 사람 검토 후 커밋(파일=SSOT). — R0-5, I-1 유지.
- **I-7.** G5 하베스터는 **소스 프로젝트를 절대 수정하지 않는다**(읽기 전용). 키워드-볼트는 소스와
  **분리된 독립 git 레포**이며 지식의 SSOT. 하베스트 산출물은 `notes/_inbox/`에 `status: new`로 스테이징되고,
  **사람이 승인해야** 본 `notes/`로 승격된다(자동 승격은 고신뢰 후보에 한함). — 노이즈·시크릿 유출 방지.
- **I-8.** G5는 **증분**이다. 소스별 watermark(마지막 처리 커밋/시각)를 볼트의 `.harvest/state.json`에 저장해
  재실행 시 새 변경만 처리한다. include/exclude 설정으로 스캔 범위를 제한하고 시크릿을 배제한다.

---

## 6. 마일스톤 개요

> **이 표는 2026-06-30 최초 계획 당시의 스냅샷이라 상태 컬럼이 오래 방치돼 실제와 어긋나 있었다**
> (모든 Phase가 계속 `TODO`로 남아 있었음 — 2026-08-12 문서 점검 중 발견해 바로잡음). **현재 상태의
> 권위 있는 출처는 항상 [implementation_todo.md §2 Milestone Map](../todo_list/implementation_todo.md)이다**
> — 이 표는 원래 계획의 스코프(범위)를 보여주는 역사적 기록으로만 유지하고, 상태는 아래처럼
> implementation_todo.md와 맞춰 갱신했다.

| Phase | 범위 | 산출 | 상태 |
|---|---|---|---|
| `M0` | 거버넌스 + 통합 설계 | RULE/HISTORY/docs/계획서 | `DONE` |
| `M1` | 베이스 승격 + G1(자동 커밋) | 루트로 keyword-vault 이전, `commit.py`, README | `DONE` |
| `M2` | G2(주간 롤업) | `stats.py` 확장, `_index.md` 생성 | `DONE` |
| `M3` | G3(빈도 시각화) | `build.py` 인라인 워드클라우드/빈도 패널 | `DONE` |
| `M-Import` | G4 규칙 기반 임포터(프레임워크 코어) | DeonLv HTML → 노트(파일명·메타·범주칩·헤딩), 의존성 0 | `DONE` |
| `M-Import-AI` | G4 로컬 모델 보강(옵션) | Layer 1 임베딩(KURE) 범주분류·연결 + Layer 2 LLM(Gemma 4 E4B) 정의초안 | `DONE` |
| `M-Harvest` | G5 워크스페이스 하베스터 | 변경 감지(git+파일 폴백) → 추출 코어 재사용 → `_inbox` 스테이징 + 인박스 리뷰 + 승격 | `DOING`(5/6, HARV-006 다른 프로젝트 확장만 남음 — 스캔범위 재확인 필요) |
| `M4` | 영속성·릴리스 검증 | `git init`, 오프라인 graph 열기 검증, 문서 마감 | `DONE` |

원래 계획엔 없었지만 이후 실제로 추가·완료된 것: 복습 히트맵+leech, 볼트 전체 재연결(relink),
복습 우선순위 큐, 그래프 검색 쿼리 문법, 데일리 노트 캡처(journal) — 전부 계획서 없는 애드혹
기능으로 진행돼 이 표에는 없다(implementation_todo.md Milestone Map의 `Review`/`Graph-UI`/
`Relink`/`Journal` 행 참조).

각 Phase 상세 task는 [implementation_todo.md](../todo_list/implementation_todo.md), 실행 계획은
[docs/plans/](../plans/)의 phase별 계획서를 따른다.
