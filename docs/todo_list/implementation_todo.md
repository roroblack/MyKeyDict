# MyKeyDict Implementation TODO

> Created: 2026-06-30
> Scope: 두 프로토타입(claude/manus) 통합 작업을 추적하는 단일 진행판
> Current executable plan: `docs/plans/plan_M-Import_20260706_1011.md`
> Design source: `docs/init_plans/integration_overview.md`
> Rule: `DONE`은 코드 작성 + 실제 실행 검증(또는 테스트)까지 끝난 경우에만 표시한다. ([RULE.md](../../RULE.md))

---

## 0. Current Focus

| Field | Value |
|---|---|
| Active phase | M-Web(정적/서버 없는 GitHub 저장소 연결 웹 뷰어) WEB-003 완료(WEB-001·002도 완료) |
| Active plan | `docs/plans/plan_M-Web_20260813_1713.md`(M-Web) — 그 외 애드혹 기능들은 계획서 없이 이 트래커+HISTORY.md로만 추적 |
| Next task | WEB-004(기존 `HTML_TEMPLATE`/`HTML_3D`의 D3/Three.js 렌더링 코드를 fetch 기반 `DATA`에 연결). 그 외 남은 아이디어 후보(읽은 글 하이라이트·"실험적" 항목)·`HARV-006`은 여전히 사용자 결정 대기 |
| Current status | relink 재보정(`15d2fd1`)·viewBox 방어(`c6461e0`)·그래프 시인성 개선(`af2e55e`)·키워드 중심 그래프(`37ccba7`)·그래프 3종 개선(`fd24e66`)·군집간격+설정패널(`0643f58`)·3D 군집 오오라(`08c645f`)·M-Web WEB-001(`7619371`)·WEB-002(`7a9b729`) 커밋 완료. M-Web WEB-003만 코드+실 볼트 73노트 전체 Python-vs-JS 대조 끝내고 커밋 대기 중. GitHub push는 미실행(사용자 확인 대기). **재확인 필요**: 3D 관련 애니메이션 전반 — 이 세션 브라우저 프리뷰가 프레임 합성을 안 해서 로직 정확성만 확인, 실제 렌더링은 끝까지 확인 못 함 |
| Last updated | 2026-08-14 |

---

## 1. Status Legend

| Status | Meaning |
|---|---|
| `TODO` | 시작 전 |
| `DOING` | 현재 작업 중 |
| `REVIEW` | 구현 완료, 검토 또는 테스트 보강 필요 |
| `DONE` | 구현과 검증 완료 |
| `BLOCKED` | 결정, 의존성, 외부 도구 문제로 진행 불가 |

Update rules:
- 작업 시작 시 해당 row를 `DOING`으로 바꾸고 `Current Focus`를 갱신한다.
- 구현은 됐지만 검증이 부족하면 `REVIEW`로 둔다.
- `DONE`은 실제 실행 검증 또는 테스트 통과가 있을 때만 사용한다.
- 새 결정이 생기면 해당 task의 `Notes`에 짧게 남긴다.

---

## 2. Milestone Map

| Phase | Scope | Primary Source | Status | Progress |
|---|---|---|---|---|
| `M0` | 거버넌스 + 통합 설계 | `integration_overview.md` | `DONE` | 4/4 |
| `M1` | 베이스 승격 + G1 자동 커밋 | `plan_M1_20260630_1748.md` | `DONE` | 7/7 |
| `M2` | G2 주간 롤업(`_index.md`) | `plan_M2_20260810_1514.md` | `DONE` | 4/4 |
| `M3` | G3 빈도 시각화/워드클라우드 | `plan_M3_20260810_1632.md` | `DONE` | 4/4 |
| `M-Import` | G4 DeonLv 임포터(규칙 기반, 프레임워크 코어) | `plan_M-Import_20260706_1011.md` | `DONE` | 5/5 |
| `M-Import-AI` | G4 로컬 모델 보강(옵션) | `plan_M-Import-AI_20260810_1752.md` | `DONE` | 4/4 |
| `M-Harvest` | G5 워크스페이스 하베스터 | `plan_M-Harvest_20260811_1140.md` | `DOING` | 5/6(HARV-001·002·003·004·005 완료, HARV-006만 남음) |
| `M4` | 영속성·릴리스 검증(git init) | (plan_M4 없음, task 3개라 생략) | `DONE` | 4/4 |
| `Review` | 복습 히트맵·leech·우선순위 큐 | 사용자 지시(Anki 아이디어, 2026-08-11~12) | `DONE` | `.review_log.jsonl`+`lapses`+히트맵 패널, `priority` 정렬. 실 볼트 검증 완료 |
| `Graph-UI` | 3D 전체보기/줌아웃 상한 + 검색 쿼리 문법 | 사용자 보고 + 진행현황 아이디어(2026-08-11~12) | `DONE`(3D 검증 미완료) | 2D는 기존 완료, 3D 재확인 필요(TODO.md), 쿼리 문법(`tag:`/`due`/`ease`/`lapses`/`reps`/`degree`)은 실 볼트 검증 완료 |
| `Relink` | 볼트 전체 임베딩 재연결 및 임계값 재보정 | 사용자 지시(2026-08-12) | `DONE` | `RELINK_SIM_THRESHOLD=0.63` 신설. 실 볼트 적용 완료, 고립 20→5, pytest 183 passed |
| `Journal` | 데일리 노트 → M-Harvest 인박스 캡처 | 진행현황 아이디어(사용자 지시, Codex CLI 구현) | `DONE` | 기존 write_inbox/워터마크 재사용, 실 볼트 검증+원상복구 완료 |
| `Graph-Clutter` | 노드 간격·라벨 축약 | 사용자 실사용 피드백(2026-08-12) | `DONE` | d3-force 파라미터 조정 + 14자 라벨 축약, 실 브라우저 실측(라벨 겹침 45→4쌍) |
| `Keyword-Graph` | 태그 백필(규칙+임베딩) + 2D/3D 키워드 중심 그래프 토글 | 사용자 요청(2026-08-12, Codex CLI 구현+Claude 실볼트 완성) | `DONE` | `scripts/keywords.py` 신설. Codex 구현 후 Claude가 실 브라우저 검증 중 버그 3건 발견·수정(임베딩 과다포함, 토글 실제로 깨져있었음, 관리태그 누출). 최종 키워드 12개/엣지 68개, llm 2→8. pytest 191 passed |
| `Graph-Cluster` | 연결 노드 거리 자동화 + 군집 오오라·확대 + 시작 화면 옵션 | 사용자 실사용 피드백(2026-08-13) | `DONE` | `labelSpan` 기반 링크 거리, union-find `component` id + 오오라 클릭 확대, `initialViewSelect`(localStorage). 실 브라우저 검증(라벨 겹침 3→0/263쌍, 군집 확대 scale 0.055→0.123). pytest 195 passed |
| `Graph-Settings` | 군집 간격 옵션 + 설정 패널 + 브랜드 바 버그 수정 | 사용자 실사용 피드백(2026-08-13, Codex CLI 구현+Claude 크로스검증) | `DONE` | 기본 charge -520→-350 + 좁게/보통/넓게 옵션, `#settingsOverlay`(고립 노드 목록 포함), 브랜드 바 float→flex. 실 브라우저 검증(버튼 겹침 0, 패널 열기/닫기, select 정상 동작). pytest 198 passed |
| `Graph-3D-Aura` | 3D 군집 오오라 | 사용자 요청(2026-08-13, Codex CLI 구현+Claude 크로스검증) | `DONE` | 구(sphere) 메시, 카메라 거리 기반 표시/숨김, raycasting 클릭. Claude가 합성 좌표로 로직 실측 중 `Raycaster.intersectObjects()`가 visible 무시하는 버그 발견·수정(숨긴 오오라도 클릭됨). pytest 199 passed. 실제 렌더링·카메라 애니메이션은 실 브라우저 재확인 필요 |
| `M-Web` | 정적/서버 없는 GitHub 저장소 연결 웹 뷰어 | `plan_M-Web_20260813_1713.md` | `DOING` | 3/5(WEB-001 tree/contents fetch, WEB-002 vault.py 파싱 포팅, WEB-003 build_graph/build_keyword_graph 포팅(실 볼트 73노트 전체 Python 대조, 연결성분 그룹핑까지 일치) 완료. WEB-004~005 남음) |

---

## 3. Dependency Spine

```text
M0 거버넌스/설계
  -> M1 베이스 승격 + G1(자동 커밋)
      -> M2 G2(주간 롤업)
          -> M3 G3(빈도 시각화)
              -> M4 git init + 영속성/릴리스 검증
```

Hard fences:
- 데이터 SSOT는 `notes/`. `_index.md`·`dist/`·워드클라우드는 파생 산출물(I-1).
- `dist/graph.html`은 인터넷 없이 열린다 — 런타임 외부 의존 0(I-3, R0-5).
- 새 외부 의존 추가 금지(표준 라이브러리 + PyYAML) — 추가 시 fallback 리포트(I-4, §5).
- `prototype/`은 원본 보존 — 통합 작업이 건드리지 않는다.

---

## 4. Task Backlog

### M0 — Governance + Integration Design

| ID | Status | Task | Source | Done Criteria | Notes |
|---|---|---|---|---|---|
| `M0-001` | `DONE` | 프로토타입 현황 분석·베이스 선정 | 분석 | claude=베이스, manus=이식(G1~G3) 결정 | overview §2-3 |
| `M0-002` | `DONE` | RULE.md / HISTORY.md 생성 | Modulyth 컨벤션 | 루트에 생성, R0-5(file over app) 승격 | |
| `M0-003` | `DONE` | docs/ 4-folder + 통합 설계서 | overview | init_plans/plans/reports/todo_list 생성 | |
| `M0-004` | `DONE` | M1 계획서 + 진행판 작성 | plan_M1 | 본 문서 + plan_M1 | |

### M1 — Base Promotion + Auto Commit (G1)

| ID | Status | Task | Source | Depends On | Done Criteria | Notes |
|---|---|---|---|---|---|---|
| `M1-001` | `DONE` | keyword-vault 본체를 루트로 복사 승격 | `plan_M1 §2`, D-1 | M0 | notes/scripts/templates/vendor/Makefile/requirements/.gitignore 루트 존재 | 2026-07-03 완료. 8노트 복사. 스모크: build.py 정상(노드8/엣지10, graph.html 293KB D3인라인). git init+초기커밋(c164bac), prototype/ gitignore |
| `M1-002` | `DONE` | `scripts/commit.py` 신규 (is_git_repo/commit) | `plan_M1 §3` | M1-001 | git 없을 때 경고+건너뜀, 명시 경로만 add | 예외 삼키지 않음(A-5). `git commit -- <paths>` 격리 |
| `M1-003` | `DONE` | `new.py`에 `--commit/--no-commit` 통합 | `plan_M1 §3`, D-2 | M1-002 | 노트 생성은 git 무관 성공, 커밋은 부수효과 | 메시지 `add(Wnn): <term>`. H-3 확인 |
| `M1-004` | `DONE` | `review.py`에 `--commit/--no-commit` 통합 | `plan_M1 §3`, D-2 | M1-002 | 복습은 git 무관 성공 | 메시지 `review: N cards`, 조기 q 종료 처리 |
| `M1-005` | `DONE` | Makefile·README 갱신(G1 사용법) | `plan_M1 §2` | M1-003, M1-004 | make new/review 흐름 반영, README 통합본 | test 타깃·NOCOMMIT 추가. make 미설치→python 폴백 명시 |
| `M1-006` | `DONE` | `tests/test_commit.py` + 실데이터 검증 | `plan_M1 §5` | M1-002 | 4 케이스 통과, build 회귀 OK | **7 passed**, build 회귀 OK. pytest 7.4.4 |
| `M1-007` | `DONE` | H-3 자체 검토 + 보고서 2종 + 트래커/HISTORY 갱신 | `plan_M1 §5-6` | M1-001..006 | 엣지 케이스 실행, report_*(+easy), todo+HISTORY 세트 | H-3 5케이스 실행. report_20260703_1644(+easy) |

### M2 — Weekly Rollup (G2)  *(상세는 plan_M2에서 확정)*

| ID | Status | Task | Done Criteria |
|---|---|---|---|
| `M2-001` | `DONE` | `stats.py` 확장: 주차별 키워드 집계 | 2026-08-10. `group_by_week`/`_review_buckets`(기존 main() 중복 로직과 통합) 추가. 단위 테스트로 확인 |
| `M2-002` | `DONE` | `notes/YYYY/Wnn/_index.md` 자동 생성 | `render_rollup`/`write_rollups`(파생 산출물, 매번 덮어씀 — I-1). 실 vault 10주차 전부 생성, 콘솔 집계와 합계 일치(73) 확인 |
| `M2-003` | `DONE` | Makefile `make rollup` 타깃 + README | `make rollup`/`NOCOMMIT=1`, README §주간 롤업 + 폴더구조·커밋컨벤션 갱신 |
| `M2-004` | `DONE` | 검증 + 보고서 2종 + 트래커/HISTORY | 실데이터 73노트(10주차)로 확인, build.py 회귀 없음(노드73/엣지141 불변) 재확인. pytest 69 passed |

### M3 — Frequency Visualization (G3)  *(상세는 plan_M3에서 확정)*

| ID | Status | Task | Done Criteria |
|---|---|---|---|
| `M3-001` | `DONE` | 태그·키워드 빈도 집계 | 2026-08-10. 클라이언트 JS가 이미 있는 노드 필드(`tag`/`year`/`week`/`created`/`degree`)에서 그때그때 집계(D-M3-1) — Python `DATA`에 새 필드 추가 안 함(기간별 슬라이싱이 상호작용적이라 서버 사전계산은 불필요·중복). 태그=1차 태그만(D-M3-2, 기존 필터 칩과 정합), 키워드="빈도" 대용으로 degree 사용(D-M3-3, term 유일이라 문자 그대로의 반복은 항상 1) |
| `M3-002` | `DONE` | `build.py` 인라인 빈도/워드클라우드 패널 | HTML_TEMPLATE(2D)·HTML_3D 양쪽에 오버레이 패널(CSS+HTML+JS) 추가. 외부 라이브러리 0 — flex-wrap+font-size로 구현(D-M3-4). 기존 태그필터 chip 생성 루프를 `toggleTag()`로 리팩터해 클라우드 클릭과 사이드바 칩이 상태 공유 |
| `M3-003` | `DONE` | 기간 필터(주/월/연) 연동 | `periodsFromData()`가 실 데이터에서 연/월/주 칩을 동적 생성(전체+1년+4개월+10주=16개, 실 vault로 확인). 칩 클릭 시 두 클라우드 모두 재렌더 |
| `M3-004` | `DONE` | 검증 + 보고서 2종 + 트래커/HISTORY | 실 vault(73노트)로 재빌드, 노드/엣지 수 회귀 없음(73/141). **2D는 브라우저 JS 실행으로 완전 검증**(패널 열기/기간전환/태그클릭→사이드바 동기화/키워드클릭→포커스/닫기 3가지 방법 전부, 콘솔 에러 0). **3D는 처음엔 부분 검증만 함**(프리뷰 도구의 벤더 Three.js 로드 실패로 실행 미확인, 문법검증+코드동일성으로만 대체) — **2026-08-10 후속**: 사용자가 실제로 3D를 열어보니 안 뜬다고 보고해 재조사, `THREE.Timer` 벤더 조합 버그(M1부터 있던 진짜 버그, M3 변경과 무관)를 발견·수정. 수정 후 브라우저에서 `ForceGraph3D`/`THREE.Timer` 정상 로드·canvas+WebGL 컨텍스트 생성·M3 빈도패널도 3D에서 정상 동작까지 실제로 확인함(상세: HISTORY.md 2026-08-10 "실버그 수정" 항목) |

### M-Import — DeonLv Importer (규칙 기반, Layer 0)  *(상세는 plan_M-Import에서 확정)*

> 소스: [roroblack/DeonLv](https://github.com/roroblack/DeonLv) — 학습 블로그 HTML. 의존성 0(표준 라이브러리).
> **(2026-08-06 갱신, A-5)** 소스가 2026-07-01 분석 이후 실제로 바뀌었다: 글이 56→**67**개로 늘었고, 실제 파일이
> `.blog/<topic>/*.html` 하위폴더 구조(retro/ml/dl/llm/nlp/sql/analysis/crawling/python)로 재구성됐다.
> 루트 `index.html`은 옛 구조(52개, 평평한 목록)에 머물러 있어 **실제 파일 15개가 범주칩 없음**(`category_of`→
> `None`, 설계상 정상 처리됨). IMP-004가 `.blog/**/*.html`을 재귀적으로 순회해야 하고, index.html 미등재 글은
> 범주 없이(주제만) 노트가 생긴다는 뜻 — IMP-004/005 설계에 반영 필요.
> **(2026-08-10 최종, IMP-005 완료)** 67개 중 2개는 에디터 백업 파일(`.backup_<timestamp>.html`)로 판명 —
> `should_skip()` 수정으로 필터됨. **실제 임포트된 노트는 65개**(범주 없음 13개 포함). 이후 vault 노트 총 73개
> (기존 8 + 임포트 65). 상세: [report_20260810_1506.md](../reports/report_20260810_1506.md).

| ID | Status | Task | Done Criteria |
|---|---|---|---|
| `IMP-001` | `DONE` | HTML 파서: `og:title`/`h1`→term, `meta description`/`og:description`→정의, `h2`(CH…)→핵심 | 2026-07-06. `extract.py`(html.parser, 의존성0): parse_post/should_skip/topic_of/date_of. 단위 7 + 실데이터 3글(ml/mysql/svm) 확인. **관찰**: term=제목전체(장황)→짧은핵심어는 M-Import-AI. h2에 'CH010511' 등 아티팩트(링크/AI용이라 보류) |
| `IMP-002` | `DONE` | 범주 태깅: index.html 범주칩(일자/회고/실습/기타) + 파일명 주제(ml/mysql/dl…) → tags | 2026-08-06. `extract.py`에 `parse_index`/`category_of`/`tags_for` 추가(html.parser, 의존성0 유지). 마크업 근거: 실제 `raw.githubusercontent.com/roroblack/DeonLv/main/index.html` fetch로 확인(A-2) — `<li class="retro|day|prac|misc"><span class="tag">라벨</span><a href="파일.html">...</a></li>`. 단위 5(합성 픽스처 index.html) + **실데이터**: 실제 index.html 52개 전부 파싱 → 회고10·일자31·실습7·기타4, 사이트 자체 표기(`<span class="cnt">`)와 정확히 일치. `index.html`/`_base64` 변형은 매핑에 없음(예상대로) 확인. 첫 태그=범주(그래프 노드 색), 둘째=주제 |
| `IMP-003` | `DONE` | 노트 생성: `notes/YYYY/Wnn/<term>.md` frontmatter + 정의 + 링크(같은 주제끼리 `[[]]`) | 2026-08-06. `scripts/notegen.py` 신규: `build_links`(topic 매칭)·`render_note`(yaml.safe_dump — new.py와 동일한 이유로 콜론 term 안전)·`note_path`(ISO 주차, `vault.week_path`+`vault.slug` 공유)·`plan_notes`/`write_notes`(idempotent+dedupe 분리). `slug`/`week_path`를 `vault.py`로 옮겨 new.py와 공유(안 그러면 같은 term이 다른 파일명으로 갈라질 위험). 단위 13 + **실데이터**: 실제 DeonLv 글 5개(topic 혼합, `.blog/ml`·`.blog/sql`·`.blog/python`)로 parse_index→parse_post→tags_for→write_notes→build.collect 전체 파이프라인 실행, 콜론 포함 term 정상 처리·idempotent 재실행 확인(재작성 0)·slug 충돌 skip+경고 확인(H-3). 기존 build/review/stats가 수정 없이 그대로 소비 |
| `IMP-004` | `DONE` | `import_deonlv.py` CLI + `make import`; graph 태그 필터로 "범주별 표시" 확인 | 2026-08-06. `scripts/import_deonlv.py` 신규: `collect_posts`(`--src` 재귀 `rglob("*.html")`, should_skip 필터, index.html→category_of/tags_for, url 조립) + `main`(`--dry-run`/`--overwrite`/`--no-commit`/`--repo-url`/`--branch`, G1 commit.py 재사용 — `import(deonlv): N notes`). `.gitignore`에 `sources/` 추가, `Makefile`에 `import`/`import-fetch` 타깃, README에 §임포터 절 추가. 단위 8(합성 소스트리: 재귀 순회·범주매핑·url조립·index.html 없음 경고·dry-run·idempotent 재실행·--src 없음/글 없음 종료) + **실데이터**: 실제 DeonLv 글 5개로 격리된 임시 볼트에서 CLI 전체 실행 — dry-run 확인 → 실제 생성(5개) → 재실행 idempotent(재작성 0) → `--overwrite` 재생성 → index.html 없는 소스 경고+범주없이 진행 → **실제 git 저장소에서 자동 커밋**(`import(deonlv): 5 notes` 커밋 생성 확인) → `build.py`로 노드5/엣지1 정상 빌드. 실 vault(`notes/`,`dist/`)는 미접촉(격리 검증). pytest **58 passed** |
| `IMP-005` | `DONE` | 검증(H-1/H-3) + 보고서 2종 + TODO.md/트래커/HISTORY 세트 갱신 | 2026-08-10. 사용자 승인 후 실제 [roroblack/DeonLv](https://github.com/roroblack/DeonLv) `sources/DeonLv`에 clone → `--dry-run`(67후보, slug충돌 2 발견) → **버그 발견·수정**(`.backup_<timestamp>.html` 에디터 백업 파일 미필터, 알파벳정렬상 백업이 원본보다 먼저 채택되던 문제 — `should_skip()` 수정, 회귀 테스트) → 재검증(65후보, 충돌0) → **실제 임포트 실행**(65개 노트 생성, `import(deonlv): 65 notes` 커밋 `58e1790`) → `build.py`(노드73=8+65, 엣지141, 깨진링크 0) → **브라우저로 `dist/graph.html` 실제 열어 확인**(DOM에 73개 타이틀 전부 존재, 통계 일치; SVG viewBox 콘솔 에러 1건은 프리뷰 환경의 `window.innerWidth=0` 한계로 추정 — 실 브라우저 재현 여부 미확인, A-4). git diff로 기존 8노트 미변경 재확인. pytest **59 passed**. 보고서: [report_20260810_1506.md](../reports/report_20260810_1506.md)(+easy) |

### M-Import-AI — Local Model Enrichment (옵션, Layer 1·2)  *(상세는 plan_M-Import-AI에서 확정)*

> 모델 결정: 임베딩=**KURE-v1**(도전자 Qwen3-Embedding 0.6B/4B, 폴백 BGE-M3 — EmbeddingGemma 한국어 부적합) / 생성=**Gemma 4 E4B**(Apache 2.0·멀티모달, 한국어 대안 Qwen 3.5/3.6 4B). 근거: `report_20260701_1046.md` §6b·§6c.
> 원칙: 임포트 시 1회 실행, 모델 부재 시 Layer 0으로 우아하게 강등, 출력은 검토 후 커밋(I-6).
> **(2026-08-10 착수 시 재확인, A-4/A-5)** 이 머신엔 GPU가 없다. 사용자 소유 GPU 워크스테이션(x600,
> RTX 4070 SUPER 12GB, SSH 접속)에 Ollama가 이미 설치돼 있고 **`gemma4:e4b`(9.6GB)도 이미 pull됨** —
> 원 리서치 추천과 정확히 일치. Layer 1(KURE-v1, 0.6B)은 이 머신 CPU로 충분해 로컬 실행, Layer 2는
> SSH 로컬포트포워딩(`ssh -f -N -L 11434:127.0.0.1:11434 x600`)으로 x600의 Ollama를 호출. 상세
> 아키텍처 결정은 [plan_M-Import-AI_20260810_1752.md](../plans/plan_M-Import-AI_20260810_1752.md) §3.

| ID | Status | Task | Done Criteria |
|---|---|---|---|
| `IMPAI-001` | `DONE` | Extractor provider 인터페이스 + `--enrich embed|llm` 플래그 | 2026-08-10. `scripts/enrich.py` 신규: `EmbedProvider`(KURE-v1, 로컬 CPU)·`LLMProvider`(x600 Ollama `/api/chat`, SSH 터널 경유) — 둘 다 모델/네트워크 없으면 예외 없이 `available()=False`+강등. 단위 11케이스(모킹, 모델 로드 실패·헬스체크 실패·UTF-8 인코딩 회귀 포함) + **실데이터**: 실제 KURE-v1로 임베딩(관련 글 유사도 0.547 > 무관 글 0.393, 정상 순서) + 실제 x600 Ollama로 term 축약 2건 확인(둘 다 정확하고 짧은 한국어 키워드 반환). 실행 중 발견: `/api/generate`는 이 `gemma4:e4b` 태그의 커스텀 Modelfile(`TEMPLATE {{ .Prompt }}`) 때문에 지시를 무시함 → `/api/chat`만 사용(D-AI-5). `curl -d`로 한글을 셸 보간하면 Windows 콘솔 코드페이지에 mojibake돼 모델이 완전히 엉뚱한 답을 함 → Python에서 `json.dumps(...).encode("utf-8")`로 직접 바디 생성(D-AI-4, 회귀 테스트로 잠금). pytest **83 passed**(72+11) |
| `IMPAI-002` | `DONE` | Layer 1 임베딩(KURE-v1): 범주 자동분류 + 관련 키워드 자동 `[[링크]]` (실데이터로 Qwen3-Embedding·BGE-M3와 A/B) | 2026-08-10. `import_deonlv.apply_layer1_embed()` 신규. **최근접이웃 → centroid로 전환**(실측 중 "NAVER 뉴스 카테고리 분류"가 최근접이웃 방식에서 회고로 오분류되는 걸 발견, centroid로 바꾸니 정확히 일자로 분류됨 — plan §3b). 임계값도 실측(`CATEGORY_SIM_THRESHOLD=0.55`, `LINK_SIM_THRESHOLD=0.7` — 0.71+ 상위20 육안검증 전부 정확, 0.60~0.61대 61쌍은 태반이 억지매칭이라 보수적으로 잡음). `notegen.build_links()`가 `ai_links` 필드를 topic 링크와 병합하도록 확장(하위호환). 단위 9케이스(가짜 provider) + **실데이터**: 실 65글로 범주추론 10건·자동링크 25건, slug충돌 0. A/B는 시간상 KURE-v1 결과가 이미 실측으로 충분히 검증돼 BGE-M3/Qwen3-Embedding 비교는 IMPAI-004로 미룸(명시) |
| `IMPAI-003` | `DONE` | Layer 2 생성(Gemma 4 E4B, 옵션): term 축약 + 정의 초안(+이미지 캡션 가능) | 2026-08-10. `import_deonlv.apply_layer2_llm()` 신규 — `shorten_term()`으로 term 교체, 원제목은 `aliases`로 보존(`notegen.render_note()`가 하드코딩됐던 `aliases:[]`를 `post.get("aliases")`로 고침). **생성 LLM이 뭔가 바꾸면 `main()`이 `do_commit`을 강제로 끔**(I-6, 회귀 테스트로 잠금). 단위 4케이스 + **실데이터**: 실 65글 전부 축약 성공, slug충돌 0(장황한 제목 예: "0520 학습 노트: numpy — 수치 데이터의 표준 컨테이너" → "numpy-수치-데이터-배열-컨테이너") — M3에서 남겨둔 term 장황성 문제를 실제로 해결 |
| `IMPAI-004` | `DONE` | 소규모 모델 비교(H-1) + 의존성 격리 문서화(§5) + 보고서 2종 + TODO/트래커/HISTORY | 2026-08-11. 실 65글로 **KURE-v1 vs BGE-M3 A/B**(plan §3c): threshold 0.55 통과 KURE-v1 10/13·BGE-M3 11/13, 하지만 13건 중 12건 동일 범주 선택 — 유일한 차이는 판별 불가능한 경계 사례 1건. **KURE-v1 기본값 유지**(이미 검증됨·한국어 특화·교체해도 명확한 이득 없음). Qwen3-Embedding은 로컬 미캐시+한계효용 낮음으로 범위 밖 명시(A-4). `requirements-ai.txt` 신설(핵심 설치와 분리) + `fallback_20260811_1039.md`(RULE §5.2 3기준 충족 근거) + README §M-Import-AI(설치·SSH 터널·강제 no-commit 안내) + Makefile `ENRICH=` 변수. pytest 98 그대로(문서화 작업, 코드 변경 없음). 보고서 2종: [report_20260811_1043.md](../reports/report_20260811_1043.md)(+easy) |

### M-Harvest — Workspace Harvester (G5)  *(상세는 plan_M-Harvest에서 확정)*

> 상위 작업폴더의 프로젝트 변경사항 → 키워드 → **별도 볼트 레포**에 지속 업데이트. M-Import 추출 코어 재사용.
> 사용자 결정: **하이브리드**(고신뢰 자동 승격 + 저신뢰 인박스) + **인박스 리뷰**(체크리스트로 확인·수정·삭제).
> 불변식 I-7(소스 읽기전용·볼트 분리·승인 후 승격)·I-8(증분 watermark·include/exclude).

| ID | Status | Task | Done Criteria |
|---|---|---|---|
> **(2026-08-11) 1차 슬라이스 범위 축소**: 사용자 지시로 상위 폴더의 다른 프로젝트(17개, 일부
> 민감할 수 있음) 대신 **MyKeyDict 자기 자신의 git 로그로만** 1차 검증한다. HARV-001·002·004만
> 이번에 하고, HARV-003(중복병합)·005(apply)·006(다른 프로젝트 확장+시크릿배제)은 명시적으로
> 다음 슬라이스로 미룬다. 상세: [plan_M-Harvest_20260811_1140.md](../plans/plan_M-Harvest_20260811_1140.md).

| `HARV-001` | `DONE`(축소) | 소스 스캐너 + 변경 감지: git log/diff 증분 + non-git 파일(mtime/해시) 폴백, watermark `.harvest/state.json` | 2026-08-11. `scripts/harvest.py`의 `scan_source()`+`load_state`/`save_state` — **git 로그 증분만 구현**(non-git 파일 mtime/해시 폴백은 1차 슬라이스 범위 밖, 다른 프로젝트로 확장할 때 필요). 읽기 전용(`git log`만, I-7) — 회귀 테스트로 소스 저장소 무변경 확인 |
| `HARV-002` | `DONE`(축소) | 변경→키워드 추출: 커밋메시지·경로·식별자·README (M-Import 코어 재사용) | 2026-08-11. `parse_commit()` — Conventional Commits(`type(scope): desc`) 파싱, body 첫 문단을 정의로. **경로·README 기반 추출은 범위 밖**(커밋 메시지만, 1차 슬라이스) |
| `HARV-003` | `DONE`(옵션) | 중복 병합: 기존 노트와 동일·의미근접(KURE) 시 새 노트 대신 "재등장" append 제안 | 2026-08-11. `--apply --dedup`(기본 OFF, `--enrich`와 같은 원칙 — sentence-transformers 옵션 의존성). `find_duplicates()` — 승격 예정 항목을 기존 vault 노트(term+"## 정의" 본문)와 KURE-v1 임베딩으로 비교, `DEDUP_SIM_THRESHOLD`(0.92) 이상이면 새 노트 대신 기존 노트에 `_append_reappearance()`로 "## 재등장" 한 줄만 덧붙임(origin 기준 idempotent, frontmatter 안 건드림). **임계값 실측(H-1, A-4)**: 실 vault 73노트 vs 실 하베스트 후보 28개로 유사도 분포 측정 — 이 데이터셋엔 진짜 중복 쌍이 없었음(vault 대비 최고 0.571). 대신 오탐 위험을 실측: 후보끼리도 같은 템플릿 문구("X verification report + tracker close-out (4/4 DONE)")로 서로 다른 사건인데 0.771까지 올라가는 쌍 발견 → 그보다 확실히 위, 표현만 다르고 내용이 거의 같은 수준에서만 걸리도록 0.92로 보수적으로 설정(정밀도 우선, LINK_SIM_THRESHOLD와 같은 원칙). 신뢰도 자동승격은 여전히 범위 밖. 단위 테스트 9케이스(임계값 분리·idempotent append·정의 추출·provider 강등 3종·CLI `--apply --dedup` 배선 — 전부 가짜 provider로 결정적 검증, 실 KURE-v1은 별도 스크립트로 실측만). pytest **148 passed**(139+9). **실데이터**: 실제 신규 하베스트 후보 6건(이 슬라이스 자신의 커밋들)에 `--apply --dedup --dry-run` 실행 → 전부 미체크 상태라 dedup 로직 자체엔 안 들어감(승격 0, 병합 0, 휴지통 6) — 설계대로 정확히 동작 |
| `HARV-004` | `DONE`(축소) | 스테이징+인박스: `notes/_inbox/`에 `status:new` 노트 + `INBOX.md` 체크리스트 생성 | 2026-08-11. `notegen.render_note()`에 `status` 필드 지원 추가(하위호환) + `harvest.py`의 `plan_inbox`/`write_inbox`/`render_inbox_md`. **실데이터**: MyKeyDict 자신의 실제 커밋 27개로 실행 — 27개 인박스 노트 전부 실제 커밋 내용과 정확히 일치(내가 직접 아는 내용과 대조), `INBOX.md` 체크리스트 정상 생성, 재실행 idempotent(신규 0건). **실행 중 실버그 2건 발견·수정**: ① `vault.iter_note_paths()`가 파일명만 보고 폴더는 안 봐서 `_inbox/*.md`가 안 걸러짐(그래프 노드 73→100으로 튐, 실데이터가 잡음) ② `main()`이 `write_inbox(posts)`를 기본 인자로 호출해 테스트에서 몽키패치가 안 먹힘(파이썬 함수 기본값이 정의 시점에 고정되는 함정) — 두 버그 다 회귀 테스트로 잠금 |
| `HARV-005` | `DONE`(축소) | 리뷰 반영: `make harvest-apply`(체크→승격, 미체크→`.trash/`) + 신뢰도 자동승격 + `harvest:` 격리 커밋 | 2026-08-11. `--apply`(`plan_apply`/`do_apply`) — `INBOX.md` 체크 상태(origin 기준, `parse_inbox_checklist`)로 체크→`notegen.note_path()` 승격(목적지 존재 시 **절대 덮어쓰지 않고 충돌로 건너뜀**)/미체크→`.trash/harvest/`(삭제 아님, git 이력 보존). `make harvest` 재실행 시 체크 상태를 origin 기준으로 보존하도록 `render_inbox_md`/`regen_inbox_md` 보강(안 그러면 apply 전 재스캔 시 체크가 리셋됨 — Codex CLI 자문에서도 지적됨). **신뢰도 자동승격은 범위 밖**(1차 슬라이스엔 신뢰도 신호 자체가 없음 — 향후 HARV-003 유사도 점수와 결합 시 재검토). 단위 테스트 12케이스 추가(승격/휴지통 분리, 충돌 시 무변경 보존, idempotent 재실행, CLI `--apply --dry-run`). **실행 중 실버그 1건 발견·수정**: `plan_apply`/`do_apply`가 `TRASH_DIR`을 파라미터가 아니라 전역으로 직접 참조해, 테스트가 `HV.ROOT`만 몽키패치하고 `TRASH_DIR`은 안 바꾼 경우 **실제 프로젝트의 `.trash/harvest/`에 테스트 파일(`alpha.md`/`beta.md`)이 실제로 쓰이는 사고**로 이어짐(HARV-004의 `write_inbox` 기본인자 버그와 같은 패턴) — 즉시 발견해 삭제, `trash_dir`을 명시 인자로 받도록 수정 + 모든 테스트가 tmp_path 하위 경로만 쓰도록 재정비. **실 인박스로 dry-run 검증(H-1)**: 실제 28건(승격 0/휴지통 28/충돌 0) — 아직 아무것도 체크 안 된 상태라 전부 휴지통행임을 확인, 실제 실행(비-dry-run)은 사용자 확인 후 진행 예정(전량 이동이라 확인 필요 판단) |
| `HARV-006` | `TODO` | include/exclude·시크릿 배제 + 검증(실 워크스페이스) + 보고서 2종 + TODO/트래커/HISTORY | 다음 슬라이스 — 다른 프로젝트로 확장할 때 필수 |

### M4 — Persistence + Release  *(상세는 plan_M4에서 확정)*

| ID | Status | Task | Done Criteria |
|---|---|---|---|
| `M4-001` | `DONE` | 루트 `git init` + 초기 커밋 컨벤션 정립 | 2026-07-03 완료(M1로 당겨옴). main 브랜치, 초기커밋 c164bac, vendor 커밋·dist/prototype gitignore |
| `M4-002` | `DONE` | 오프라인 영속성 검증(graph.html 단독 열기) | 2026-08-11. "인터넷 차단"보다 더 엄격한 방법으로 확인: 실 vault(73노트)로 재빌드 후 브라우저 네트워크 모니터링으로 2D/3D 둘 다 열어봄 — **실제 네트워크 요청 0건**(2D는 자기 자신 file:// 로드 1건뿐, 3D는 그마저도 0건), 그러면서 페이지는 완전히 정상 렌더링(3D는 노드73/연결141/연체48까지 JS로 실제 상태 확인). 정적 grep으로도 교차검증: 빌드된 HTML의 `https://` 문자열은 전부 SVG XML 네임스페이스거나 벤더 코드 안의 저작권/citation 주석뿐, `<script src=`/`<link href=`로 실제 로드를 시도하는 게 하나도 없음 확인 |
| `M4-003` | `DONE` | README 최종화 + 사용 시나리오 문서 | 2026-08-11. 전체 재검토 중 실제 부정확한 서술 발견·수정: "CDN·인터넷·vendor 폴더 불필요"가 실제로는 `vendor/`가 존재하고 D3·Three.js 번들을 커밋해서 쓰는 것과 모순 — 정확한 서술로 교체. **누락된 M3(빈도 시각화) 섹션 추가**(구현은 됐는데 README에 한 번도 안 적혀 있었음). §사용 시나리오(설치→new→build→review→rollup→선택:import→선택:enrich) 신설 |
| `M4-004` | `DONE` | 최종 보고서 2종 + 트래커/HISTORY 마감 | 2026-08-11. 보고서 2종: [report_20260811_1105.md](../reports/report_20260811_1105.md)(+easy) — M4뿐 아니라 원래 계획된 M0~M4 큐 전체 완료를 표기(M-Import·M-Import-AI 부가 마일스톤 포함). 실측 현황: 노트73(수기8+임포트65), 커밋25(GitHub push 완료), pytest 98 passed. 세션 전체에서 발견·수정한 실버그 5건을 표로 색인 정리 |

---

## 5. Immediate M1 Checklist

> M1 `DONE`(7/7, 2026-07-03). 아래는 완료 기록으로 남긴다 — 최신 상태는 §2 Milestone Map·§4 M1 표 참조.

- [x] `M1-001` 본체 루트 승격
- [x] `M1-002` `commit.py` 구현
- [x] `M1-003` `new.py` 커밋 통합
- [x] `M1-004` `review.py` 커밋 통합
- [x] `M1-005` Makefile·README 갱신
- [x] `M1-006` 테스트 + build 회귀
- [x] `M1-007` 자체 검토 + 보고서 2종 + 트래커/HISTORY

---

## 6. Progress Log

| 2026-08-12 (relink threshold recalibration) | Codex + Claude | **완료**. Codex가 `RELINK_SIM_THRESHOLD=0.63` 신설, `sim_threshold` 파라미터 주입, 커스텀 임계값 테스트 추가(Codex 샌드박스는 KURE-v1 다운로드 차단으로 실 볼트 검증 불가). Claude가 이어서 실제 검증 수행: `--dry-run`(예측 엣지셋 일치) → `--no-commit` 적용(노트 51개 갱신) → `build.py` 재생성(73노드/263엣지, **고립 20→5**, 예측치와 정확히 일치). pytest 183 passed. `enrich.LINK_SIM_THRESHOLD`(0.70)는 미변경. |

| Date | Actor | Change |
|---|---|---|
| 2026-06-30 17:48 | Claude | M0 완료: 현황 분석, 베이스=keyword-vault 선정, manus G1~G3 이식 설계. RULE/HISTORY/docs 4-folder 생성, integration_overview·plan_M1·본 트래커 작성. focus를 `M1-001`로 설정. 코드 변경 없음. |
| 2026-07-01 10:46 | Claude | G4 추가: DeonLv(학습 블로그 56글) 임포터 + 로컬 모델 보강 설계. 웹 리서치로 모델 선정(임베딩 KURE-v1/EmbeddingGemma-300M, 생성 Qwen3 4B) → `report_20260701_1046.md`(+easy). 마일스톤 `M-Import`·`M-Import-AI`(총 9 task) 추가. overview §3.2 G4·§5 I-6·§6 갱신. 루트 `TODO.md` 신설(사용자 지시). 코드 변경 없음. |
| 2026-07-01 14:49 | Claude | G5 추가(사용자 제안): 워크스페이스 하베스터 — 상위 작업폴더 변경사항→키워드→별도 볼트 레포 지속 업데이트. G4를 임포터 프레임워크로 승격, 추출 코어 재사용. 사용자 결정: 하이브리드+인박스 리뷰(중복병합·신뢰도 자동승격 추가 제안). 마일스톤 `M-Harvest`(6 task) 추가, overview §3.2 G5·§5 I-7/I-8·§6, 불변식 갱신. 코드 변경 없음. |
| 2026-07-03 16:25 | Claude | **첫 코드 작업**: M1 착수. M1-001 `DONE`(keyword-vault 루트 승격, 8노트). 스모크 테스트 통과(Python 3.12.7·pyyaml 6.0.1, build.py→노드8/엣지10, graph.html 293KB D3인라인 오프라인). M4-001 당겨옴 `DONE`(git init·초기커밋 c164bac, prototype/ gitignore). 다음 `M1-002` commit.py. |
| 2026-07-03 16:44 | Claude | **M1 완료**(7/7). commit.py(G1 헬퍼: git없음 경고+건너뜀·명시경로 격리) + new.py/review.py `--commit/--no-commit`(기본 ON, 커밋은 부수효과 D-2) + Makefile(test·NOCOMMIT)/README. 검증: pytest **7 passed**, build 회귀 OK, H-3 5케이스(한글term·비저장소·no-commit·중복·review조기종료). 보고서 [report_20260703_1644.md](../reports/report_20260703_1644.md)(+easy). 알려진 이슈: 콘솔 cp949 mojibake·make 미설치(python 폴백). 폴백/하드코딩 없음. 다음 `M-Import`. |
| 2026-07-06 10:11 | Claude | M-Import 착수: 계획서 [plan_M-Import](../plans/plan_M-Import_20260706_1011.md) 작성. **IMP-001 `DONE`** — `scripts/extract.py`(표준 html.parser, 의존성 0): parse_post/should_skip/topic_of/date_of. `test_extract.py` 7개 + 실데이터 3글(ml/mysql/svm) 파싱 확인(term·topic·created·정의 정상). 누적 **14 passed**. 관찰: term=제목전체(장황, 짧은키워드는 AI 몫). 다음 `IMP-002`(범주 매핑). |
| 2026-08-05 | Claude | 사용자 요청으로 프로젝트 전체 분석·리뷰. 발견한 버그 2건 즉시 수정(`scripts/new.py`): term에 콜론(`": "`) 있으면 frontmatter가 YAML mapping으로 오인돼 파싱 실패하던 문제(IMP-003이 밟을 지뢰였음, DeonLv 글 제목이 이 형태) — `yaml.safe_dump` 기반으로 교체. `slug()`가 특수문자뿐인 term에서 빈 파일명을 만들던 문제 — `"untitled"` 폴백. 실제 임시 볼트 CLI 실행으로 검증(A-1), 회귀 7케이스 추가. pytest **21 passed**. IMP-XXX 태스크 ID에 안 묶인 사이드 픽스라 본 트래커엔 없고 [HISTORY.md](../../HISTORY.md) 2026-08-05에 상세 기록. |
| 2026-08-06 | Claude | 코드 리뷰에서 지적된 파싱 중복 3벌(`build.py`/`review.py`/`stats.py`가 frontmatter 정규식·마감일 계산을 각자 구현) 통합 — `scripts/vault.py` 신설(`iter_note_paths`/`split_frontmatter`/`WIKILINK_RE`/`days_until_review`). 부수적으로 build.py의 항상-참 죽은 조건·미사용 import·render_3d 존재확인 누락도 정리. 순수 리팩터(동작 변화 없음), 실 vault 데이터로 build/stats/review 재실행해 M1 기준값(노드8/엣지10/연체8)과 동일함 확인. `tests/test_vault.py` 8케이스 추가, pytest **29 passed**. 상세: [HISTORY.md](../../HISTORY.md) 2026-08-06. **본 문서(§2/§5/§6) 정합성도 복구**: Milestone Map의 `M-Import`(→`DOING` 1/5)·`M4`(→`DOING` 1/4) 상태가 상세 테이블(IMP-001 DONE, M4-001 DONE)과 어긋나 있던 것, §5 Immediate M1 Checklist가 M1 완료 후에도 전부 미체크로 남아있던 것, 본 로그의 2026-07-06/07-03 16:44 두 행이 시간 역순으로 들어가 있던 것을 바로잡음(R0-2). |
| 2026-08-06 (IMP-002) | Claude | **IMP-002 `DONE`**: index.html 범주칩 매핑. 마크업을 지어내지 않고 실제 `raw.githubusercontent.com/roroblack/DeonLv/main/index.html`을 fetch해 확인(A-2) — `<li class="retro\|day\|prac\|misc">` 구조. `extract.py`에 `parse_index`/`category_of`/`tags_for` 추가. 단위 5(합성 픽스처) + **실데이터**: 실제 index.html 52개 전체 파싱 → 회고10·일자31·실습7·기타4로 사이트 표기와 정확히 일치, `_base64`/`index.html` 자신은 매핑에 없음 확인(H-1). pytest **34 passed**. 원본 index.html은 커밋하지 않음(제3자 콘텐츠 — sources/ 정책과 동일하게 취급). 다음 `IMP-003`. |
| 2026-08-06 (IMP-003) | Claude | **IMP-003 `DONE`**: 노트 생성기. `scripts/notegen.py` 신규(build_links/render_note/note_path/plan_notes/write_notes, idempotent+dedupe 분리). `slug`/`week_path`를 `vault.py`로 이동해 new.py와 공유(동일 term이 다른 파일명으로 갈라지는 것 방지). **실데이터 전체 파이프라인**: 실제 DeonLv 글 5개(topic 혼합, `.blog/ml`·`.blog/sql`·`.blog/python`에서 fetch) → parse_index→parse_post→tags_for→write_notes→build.collect 실행, 콜론 term 정상·idempotent 재실행(재작성 0)·slug충돌 skip+경고(H-3) 확인. **부수 발견(A-5, 트래커 M-Import 섹션 상단에 기록)**: DeonLv 소스가 2026-07-01 분석 이후 실제로 바뀜 — 글 56→67개, `.blog/<topic>/` 하위폴더 구조로 재편, 루트 index.html은 구구조(52개)에 머물러 15개 글이 범주칩 없음(설계상 None으로 정상 처리됨을 실증). IMP-004가 재귀 순회로 바꿔야 함. pytest **50 passed**(37+13). 다음 `IMP-004`. |
| 2026-08-06 (IMP-004) | Claude | **IMP-004 `DONE`**: `scripts/import_deonlv.py` CLI. `--src` 재귀 `rglob("*.html")`(`.blog/<topic>/` 구조 대응) + index.html 범주매핑 + G1 `commit.py` 오케스트레이션(`import(deonlv): N notes`). `--dry-run`/`--overwrite`/`--no-commit`/`--repo-url`/`--branch`. `.gitignore`(sources/)·`Makefile`(import/import-fetch)·README(§임포터) 갱신. 단위 8(합성 소스트리) + **실데이터**: 실제 글 5개로 격리된 임시 볼트에서 dry-run→실행→idempotent 재실행(재작성 0)→overwrite→index.html 없음(경고+범주없이 진행)→**실제 git 저장소 자동커밋 생성 확인**→`build.py`(노드5/엣지1) 전체 파이프라인 실행. 실 vault(`notes/`/`dist/`) 미접촉(격리 검증, git status로 재확인). pytest **58 passed**(50+8). M-Import **4/5** — 마지막 `IMP-005`(실제 67글 임포트 검증 + 보고서 2종)만 남음. |
| 2026-08-10 (IMP-005) | Claude | **IMP-005 `DONE` — M-Import 마일스톤 전체 `DONE`(5/5)**. 사용자 승인 후 실제 저장소로 최종 검증: `sources/DeonLv` clone → `--dry-run`(67후보, slug충돌 2) → 원인 조사(H-3)에서 **실버그 발견**: `retrospective_w4.html`의 에디터 자동 백업 2개(`.backup_<timestamp>.html`)를 `should_skip()`이 몰라서 통과시켰고, 알파벳 정렬상 백업이 원본보다 먼저 처리돼 **원본 대신 백업이 채택**되는 역효과가 있었음 — `should_skip()`에 필터 추가 + 회귀 테스트로 즉시 수정(커밋 `3278a05`), 재검증(65후보, 충돌0). 사용자 승인 후 **실제 임포트 실행**: 65개 노트 생성, `import(deonlv): 65 notes` 커밋(`58e1790`, 정확히 65개 파일·1976줄 추가·기존 8노트 diff 0 확인). `build.py` 재실행 → 노드73(8+65)/엣지141/깨진링크0/고립34(topic_of 파일명 휴리스틱 한계, 기존에 알려진 사항). **브라우저로 `dist/graph.html` 실제 오픈**해 DOM에서 73개 타이틀 전체·통계 일치 확인(A-1). SVG viewBox 콘솔 에러 1건 관찰 — 프리뷰 환경의 `window.innerWidth=0`(정적 스냅샷 렌더링) 한계로 추정, 실사용자 브라우저에서 재현되는지는 **미확인**(A-4, 단정하지 않음) → `TODO.md`에 후속 확인 항목으로 남김. pytest **59 passed**(58+1). 보고서 2종: [report_20260810_1506.md](../reports/report_20260810_1506.md)(+easy). 폴백/하드코딩: 없음. **M-Import 완료** — 다음 마일스톤(M2/M3/M-Import-AI/M-Harvest)은 사용자 선택 대기. |
| 2026-08-10 (M2) | Claude | **M2 `DONE`(4/4)**: 주간 롤업(G2). 사용자 지시로 착수, [plan_M2](../plans/plan_M2_20260810_1514.md) 작성. `scripts/stats.py`에 `group_by_week`/`render_rollup`/`write_rollups` 추가 + `--rollup`/`--no-commit` 플래그, 기존 main()의 복습-상태 분류 중복 로직을 `_review_buckets()`로 통합. `_index.md`는 파생 산출물이지만(I-1) `dist/`와 달리 git에 커밋(GitHub/Obsidian에서 바로 훑어보는 목적) + 매번 덮어씀(idempotent-skip 아님, 사용자가 안 만지는 파일). **단위 테스트 작성 중 실버그 발견**: `write_rollups()`가 부모 디렉터리 생성 없이 바로 씀 → 신규 주차에서 `FileNotFoundError`(기존 real vault엔 주차 폴더가 이미 있어서 안 드러났던 문제) — `mkdir(parents=True, exist_ok=True)` 추가로 즉시 수정. `tests/test_stats.py` 10케이스. **실데이터**: 실 vault(10주차·73노트) 전체에 `--rollup` 실행 → 각 `_index.md`의 "이번 주 추가" 합계가 콘솔 `stats.py` 전체 73과 정확히 일치(주차별도 전부 일치), `build.py` 재실행해 `_index.md`가 그래프에 안 끼어듦(노드73/엣지141 불변) 확인. pytest **69 passed**(59+10). Makefile `rollup` 타깃 + README §주간 롤업 절 추가. 폴백/하드코딩: 없음. 보고서 2종: [report_20260810_1520.md](../reports/report_20260810_1520.md)(+easy). |
| 2026-08-10 (M3) | Claude | **M3 `DONE`(4/4)**: 빈도 시각화(G3). 사용자 지시로 착수, [plan_M3](../plans/plan_M3_20260810_1632.md) 작성. `build.py`의 HTML_TEMPLATE(2D)·HTML_3D 양쪽에 "빈도" 토글 → 오버레이 패널(기간 칩 + 태그/키워드 워드클라우드) 추가. 외부 워드클라우드 라이브러리 없이 flex-wrap+font-size로 구현(의존성 0 유지). 빈도는 클라이언트 JS가 기존 노드 필드에서 그때그때 집계(D-M3-1), 태그는 1차 태그만(D-M3-2, 기존 필터 칩과 정합 유지), 키워드 "빈도"는 degree를 대용으로 사용(D-M3-3, term 유일이라 문자 그대로의 반복 횟수는 항상 1이라는 구조적 이유 명시). 기존 태그칩 생성 루프를 `toggleTag()`로 리팩터해 클라우드 클릭과 사이드바 칩 상태를 공유. **검증**: 실 vault(73노트)로 재빌드해 회귀 없음(73/141). **2D는 브라우저 JS 실행으로 완전 검증**(패널 열기·기간 16개 칩 동적 생성·기간전환 시 클라우드 갱신·태그 클릭→activeTags+사이드바 칩 동기화+오버레이 닫힘·키워드 클릭→goNode 포커스+상세 패널 갱신·닫기 버튼/배경클릭, 콘솔 에러 0 — 기존에 있던 무관한 viewBox 경고 1건만 재확인). **3D는 부분 검증**: 이 프리뷰 도구에서 벤더 Three.js 번들이 아예 로드 실패(`ForceGraph3D is not defined`, 내가 안 건드린 벤더코드 133번째 줄에서 발생 — M3 이전 커밋으로도 재현 시도했으나 브라우저 도구 자체가 타임아웃돼 직접 대조는 못 함)해 실행 컨텍스트가 막힘 — Node `--check` 문법 검증 통과 + 2D와 완전히 동일한 로직(코드 동일성)으로 대체 확인, 실제 데스크톱 브라우저 재확인은 미완(A-4, TODO.md에 후속 항목). pytest 69 tests 그대로(순수 프론트엔드 변경이라 새 테스트 없음, 회귀 없음 재확인). 폴백/하드코딩: 없음. 보고서 2종: [report_20260810_1654.md](../reports/report_20260810_1654.md)(+easy). |
| 2026-08-10 (실버그) | Claude | **3D 그래프 실버그 발견·수정**: 사용자가 실제 브라우저에서 `graph-3d.html`을 열어보니 안 뜬다고 보고(M3 보고서가 "프리뷰 도구 한계로 추정"이라 적은 것과 달리 진짜 문제였음). 근본 원인: `vendor/three.min.js`는 THREE 코어만 있고 `THREE.Timer`(애드온)가 없는데 `vendor/3d-force-graph.min.js`가 "외부 THREE 있으면 무조건 그걸 씀" 로직이라 불완전한 조합에 속아 `Ak.Timer is not a constructor`로 죽음 → `ForceGraph3D` 자체가 정의 안 됨. `vendor/*.js`는 M1(2026-07-03)부터 안 바뀌었고 M1 HISTORY엔 3D를 "생성 확인"만 했지 "열어서 확인"한 기록이 없어 **처음부터 한 번도 렌더링된 적 없었을 가능성**(A-4, 단정 안 함). `build.py`에 `THREE_TIMER_POLYFILL` 추가(계약은 벤더 코드 실제 호출부에서 grep해 추출, 추측 아님). 재빌드 후 브라우저에서 `THREE.Timer`/`ForceGraph3D` 정상 정의·canvas+WebGL 컨텍스트 생성·M3 빈도패널도 3D에서 정상 동작 확인. `tests/test_build.py` 신규 3케이스(순서 회귀 잠금). pytest **72 passed**(69+3). 커밋 `0a20f1e`. |
| 2026-08-10 (M-Import-AI 1~3) | Claude | **IMPAI-001~003 `DONE`**(M-Import-AI 3/4). 사용자 지시로 착수, 계획서 작성 전 환경 재조사(A-4/A-5): 이 머신 GPU 없음 → 사용자 지시로 SSH 서버 `x600`(RTX 4070 SUPER 12GB) 확인, Ollama+`gemma4:e4b`(9.6GB) 이미 준비돼 있음 발견. [plan_M-Import-AI_20260810_1752.md](../plans/plan_M-Import-AI_20260810_1752.md) 작성(SSH 터널 아키텍처, UTF-8 인코딩 함정, `/api/chat` 필수 등 실측 근거 D-AI-1~6). `scripts/enrich.py`(`EmbedProvider`/`LLMProvider`) + `import_deonlv.py`(`apply_layer1_embed`/`apply_layer2_llm`, `--enrich embed\|llm\|both`) + `notegen.py`(`aliases`/`ai_links` 지원) 신규·확장. **임계값을 실측으로 보정**: 범주분류를 최근접이웃→centroid로 바꿈(실측 중 오분류 발견, plan §3b), `CATEGORY_SIM_THRESHOLD=0.55`·`LINK_SIM_THRESHOLD=0.7`(둘 다 실제 유사도 분포 육안검증 후 확정). **실 65글 전체 실행**: 범주추론 10건·자동링크 25건·term축약 65건(slug충돌 0). **품질 관찰(A-5, 숨기지 않음)**: 축약 결과 대부분 양호하나 1건 생성 아티팩트 발견("결정트리"→"결정트"로 잘림) — I-6(생성 LLM은 검토 후 커밋)이 정확히 이런 경우를 위한 안전장치임을 실증. **미해결**: 이미 임포트된 실 65노트에 적용하려면 term 변경에 따른 파일명 변경을 다루는 "마이그레이션" 코드가 새로 필요(지금은 신규 임포트 경로만 있음) — 사용자 확인 대기. pytest **98 passed**(83+15). 다음 `IMPAI-004`(A/B 비교 범위 결정+문서화+보고서). |
| 2026-08-10 (마이그레이션 보류) | Claude | 사용자 지시로 "기존 실 65노트 소급 적용"은 **보류** — 착수하지 않고 계획서만 작성: [plan_M-Import-AI-migration_20260810_1856.md](../plans/plan_M-Import-AI-migration_20260810_1856.md)(rename+backlink 갱신+커밋 격리 등 착수 전 확인할 것 목록 포함). `TODO.md`에 보류 항목으로 기록. 코드 변경 없음. |
| 2026-08-11 (IMPAI-004) | Claude | **IMPAI-004 `DONE` — M-Import-AI 마일스톤 전체 `DONE`(4/4)**. 사용자 지시로 착수. **실 A/B**: KURE-v1 vs BGE-M3(원 리서치 명시 폴백 후보)를 실 65글로 비교 — threshold 0.55 통과 10/13 vs 11/13이지만 13건 중 12건 동일 범주 선택, 유일한 차이는 판별 불가능한 경계 사례 1건. **KURE-v1 기본값 유지** 결정(이미 검증됨·명확한 이득 없음, plan §3c). Qwen3-Embedding은 로컬 미캐시+한계효용 낮음으로 범위 밖 명시. `sentence-transformers` 의존성을 RULE §5.2 기준으로 정당화하는 [fallback_20260811_1039.md](../reports/fallback_20260811_1039.md) 작성 + `requirements-ai.txt` 분리(핵심 설치 dependency-0 유지) — 코드는 이미 지연 임포트로 격리돼 있었음을 확인(문서만 따라잡음). README §M-Import-AI 신설(설치·`--enrich` 플래그·SSH 터널·강제 no-commit 설명), Makefile `ENRICH=` 변수. pytest **98 passed**(변화 없음, 순수 문서화). 보고서 2종: [report_20260811_1043.md](../reports/report_20260811_1043.md)(+easy). **M-Import-AI 완료** — 다음 마일스톤(M-Harvest/M4 마무리)은 사용자 선택 대기. 보류 중인 마이그레이션 계획은 [plan_M-Import-AI-migration_20260810_1856.md](../plans/plan_M-Import-AI-migration_20260810_1856.md) 참조. |
| 2026-08-11 (M4) | Claude | **M4 `DONE`(4/4) — 원래 계획된 M0~M4 마일스톤 큐 전체 완료**. 사용자 지시로 착수(M-Harvest 대신 가벼운 쪽 선택). **M4-002**: "인터넷 차단" 대신 더 엄격한 방법 — 실 vault(73노트)로 재빌드해 브라우저 네트워크 모니터링으로 2D/3D 열어봄, 실제 요청 0건(2D는 자기자신 로드 1건뿐, 3D는 0건) 확인하면서 3D는 JS로 노드73/엣지141/연체48까지 정상 렌더링 재확인. 정적 grep 교차검증도 병행(빌드된 HTML의 `https://` 문자열 전부가 SVG 네임스페이스거나 벤더코드 저작권 주석뿐, 실제 `<script src=`/`<link href=` 없음). **M4-003**: README 전체 재검토 중 실제 모순 발견·수정("vendor 폴더 불필요"가 vendor/ 폴더의 실제 존재·용도와 모순) + 그동안 누락됐던 M3(빈도 시각화) 섹션 신설 + §사용 시나리오(설치→일상 흐름→선택:import→선택:enrich) 신설. **M4-004**: 보고서 2종 — M4뿐 아니라 원래 M0~M4 큐 전체 완료 + 부가 마일스톤(M-Import·M-Import-AI) 현황을 함께 표기, 세션 전체에서 발견한 실버그 5건을 표로 색인. pytest 98 그대로(문서화). 다음 마일스톤(M-Harvest/보류 마이그레이션)은 사용자 선택 대기. |
| 2026-08-11 (M-Harvest 1차) | Claude | **M-Harvest 1차 슬라이스 `DONE`(HARV-001·002·004, 3/6)**. 사용자 지시로 착수. 상위 폴더 17개 프로젝트 실사 조사(일부 이름상 민감 — ssh_setting 등) 후 사용자에게 스캔 범위 확인 → **MyKeyDict 자기 git 로그로만 1차 테스트**하기로 축소(안전). [plan_M-Harvest_20260811_1140.md](../plans/plan_M-Harvest_20260811_1140.md) 작성. `scripts/harvest.py` 신규: `scan_source`(git log 증분, 읽기전용)·`parse_commit`(Conventional Commits 파싱)·`collect`·`plan_inbox`/`write_inbox`(notegen.render_note 재사용)·`render_inbox_md`. `notegen.render_note()`에 `status` 필드 지원 추가(하위호환). 단위 23케이스(합성 git 저장소, 실제 git init+commit). **실데이터**: 실제 MyKeyDict 27커밋 전체 스캔 → 인박스 27개 생성, **전부 내가 직접 아는 커밋 내용과 정확히 일치** 확인, `INBOX.md` 정상 생성, 재실행 idempotent(신규 0건). **실행 중 실버그 2건 발견·수정**(H-1이 잡아냄): ① `vault.iter_note_paths()`가 파일명만 보고 상위 폴더는 안 봐서 `_inbox/*.md`가 그래프에 그대로 섞임(노드 73→100으로 튀는 걸 보고 발견) — 파일 경로의 모든 구성요소를 검사하도록 수정. ② `harvest.py main()`이 `write_inbox(posts)`를 기본 인자로 호출해 파이썬의 "기본값은 정의 시점에 고정" 함정에 걸림(테스트에서 몽키패치가 실제 프로젝트 폴더에 파일을 쓰는 사고로 이어짐 — 즉시 발견해 정리) — 호출부에서 현재 값을 명시적으로 전달하도록 수정. 둘 다 회귀 테스트로 잠금. G1 패턴 재사용(`harvest(<project>): N candidates` 자동 커밋). Makefile `harvest` 타깃 + README §M-Harvest. pytest **127 passed**(101+26: harvest.py 23·notegen status 필드 2·vault.py 폴더제외 회귀 1). 폴백/하드코딩: 없음. **범위 밖으로 명시**: HARV-003(중복병합)·005(harvest-apply 승격)·006(다른 프로젝트 확장+시크릿배제)는 다음 슬라이스 — 지금은 스테이징까지만, 다른 프로젝트는 아직 안 건드림. |
| 2026-08-11 (M-Harvest HARV-005) | Claude | **HARV-005 `DONE`(축소, 4/6)**. 사용자 지시로 착수 — 진행 전 로컬에 이미 떠 있던 **OpenAI Codex CLI**(`codex exec -s read-only`)에 현재 코드/보고서를 읽게 하고 다음 슬라이스 우선순위·설계 리스크에 대해 자문받음(사용자가 "코덱스랑 의논해서 진행"으로 명시 요청) — 권장 순서 `HARV-005 → HARV-003 → HARV-006`(인박스가 "모으기"에서 멈춰 있어 승격/보류 전체 수명주기부터 완성해야 함)와 설계 리스크(안정 식별자로 매핑·목적지 존재 시 무조건 건너뜀·삭제 대신 `.trash/` 격리·idempotent 재실행)를 그대로 채택. `scripts/harvest.py`에 `--apply` 추가: `parse_inbox_checklist`(origin 기준 체크 상태 파싱)·`plan_apply`/`do_apply`(체크→`notegen.note_path()` 승격/미체크→`.trash/harvest/` 이동, 목적지 존재 시 **절대 덮어쓰지 않고 충돌로 건너뜀**)·`regen_inbox_md`(재스캔 시 기존 체크 상태를 origin 기준으로 보존 — 안 그러면 apply 전에 `make harvest`를 다시 돌렸을 때 체크가 리셋됨, Codex 자문에서도 지적). Makefile `harvest-apply` 타깃. 단위 테스트 12케이스 추가(승격/휴지통 분리·충돌 시 무변경·idempotent 재실행·CLI `--apply --dry-run`/`--no-commit`). **실행 중 실버그 1건 발견·수정**(H-1, HARV-004의 기본인자 버그와 같은 패턴): `plan_apply`/`do_apply`가 `TRASH_DIR`을 전역으로 직접 참조해, 테스트가 `HV.ROOT`만 몽키패치하고 `TRASH_DIR`은 안 바꾼 경우 **실제 프로젝트의 `.trash/harvest/`에 테스트 파일(`alpha.md`/`beta.md`)이 실제로 쓰이는 사고** — 즉시 발견해 삭제(git 비추적 파일이라 정리만으로 충분), `trash_dir`을 `inbox_dir`/`notes_dir`처럼 명시 인자로 받도록 고치고 모든 테스트가 tmp_path 하위 경로만 쓰도록 재정비. 별도로 **CLI 레벨에서 실 커밋을 exercise하는 테스트는 위험하다는 것도 확인**: `commit()`은 명시 `root=` 없이 호출되면 `commit.py` 자신의 ROOT(실 프로젝트 경로)를 기본값으로 쓰는데, 이건 이 프로젝트 전 스크립트(new/review/stats/import_deonlv)가 공유하는 기존 관례라 harvest.py만 바꾸지 않음 — 대신 이 프로젝트의 다른 CLI 테스트들과 동일하게 `--no-commit`으로 우회, `commit()` 자체는 `tests/test_commit.py`가 `root=tmp_path` 명시로 이미 검증 중임을 재확인. pytest **139 passed**(127+12). **실 인박스로 dry-run 검증(H-1)**: 실제 28건(승격 0/휴지통 28/충돌 0) — 아직 아무것도 리뷰 안 된 상태라 전부 휴지통행임을 확인, 실제 실행(비-dry-run)은 전량 이동이라 사용자 확인 후 진행 예정. 폴백/하드코딩: 없음. |
| 2026-08-11 (M-Harvest 실행+HARV-003) | Claude | **① 실 인박스 28건 harvest-apply 실제 실행**: AskUserQuestion으로 "그대로 28건 전부 휴지통행" 선택받아 `harvest.py --apply` 실행 — dry-run 예측과 정확히 일치(승격0/휴지통28), 커밋 `f392da4`. 사용자가 직후 "저거 다 휴지통행 하는거 맞아?" 재확인 — 삭제 아니라 이동(되돌릴 수 있음)임을 재설명. **② HARV-003 `DONE`(옵션, 5/6)**: `--apply --dedup`(기본 OFF, `--enrich`와 같은 원칙) 추가. `find_duplicates()` — 승격 예정 항목을 기존 vault 노트와 KURE-v1 임베딩으로 비교해 `DEDUP_SIM_THRESHOLD`(0.92) 이상이면 새 노트 대신 `_append_reappearance()`로 기존 노트에 "## 재등장" 한 줄만 추가(origin 기준 idempotent). **임계값은 실측(H-1/A-4)**: 실 vault 73노트 vs 실 하베스트 후보 28개로 유사도 분포 측정 — 이 데이터셋엔 진짜 중복 쌍이 없었지만(vault 대비 최고 0.571), 후보끼리 같은 템플릿 문구로 서로 다른 사건인데 0.771까지 오르는 오탐 위험 쌍을 발견해 그보다 확실히 위인 0.92로 보수적으로 설정(정밀도 우선, CATEGORY/LINK_SIM_THRESHOLD와 같은 원칙 — "진짜 중복 실사례로 보정"이 아니라 "오탐 위험 실측 기반 보수적 설정"임을 명시, 실제 중복이 관측되면 재보정). 단위 테스트 9케이스(가짜 provider로 결정적 검증). pytest **148 passed**(139+9). **실데이터**: 새 하베스트 실행분 6건(이 슬라이스 자신의 커밋들)에 `--apply --dedup --dry-run` → 전부 미체크라 dedup 로직에 안 들어감(승격0/병합0/휴지통6) — 설계대로 정확히 동작. 폴백/하드코딩: 없음. **HARV-006(다른 프로젝트 확장)만 남음** — 사용자의 스캔범위 축소 결정 재확인 필요. |
| 2026-08-11 (복습 히트맵) | Claude | **복습 히트맵 + 골칫거리 노트 `DONE`**(사용자 지시, Anki leech/히트맵 아이디어). `review.py`에 `lapses`(q<3일 때만 누적, 절대 리셋 안 됨 — SM-2가 실패 시 ease는 안 건드리는 분기라 "얼마나 자주 틀렸는지" 셀 방법이 없었음) + `.review_log.jsonl`(append-only 복습 이력 — frontmatter `review.last`는 최신 한 점만 남기던 한계 보완, **이 로그 도입 이전 기록은 소급 복원 불가**) 신설. `build.py` 사이드바에 **복습** 패널(2D·3D 둘 다) — 최근 16주 히트맵(GitHub 기여도 그래프 스타일, 날짜별 집계를 `daily_review_counts()`로 빌드타임에 계산해 임베드) + lapses 상위 목록(클릭→포커스). 단위 테스트 17케이스(`tests/test_review.py` 신규 8 + `tests/test_build.py` 9). 실제로 가짜 이력/lapses를 브라우저에 주입해 히트맵 색상·목록·클릭 동작 확인(H-1). pytest **165 passed**(148+17). 커밋 `a98a722`. 폴백/하드코딩: 없음. |
| 2026-08-11 (3D 전체보기) | Claude | **3D "전체보기" 버튼 + 줌아웃 상한 `DONE`(검증 미완료로 명시)**. 사용자 실사용 보고: "3D 화면축소 너무 과하게 되고 노드 아무것도 안 보이는 화면밖까지 나감, 되돌리는 버튼 필요". `Graph.zoomToFit(1000,60)`(vendor 번들 실제 공개 API, 2D 전체보기 버튼과 동일 위치)로 복귀 버튼 추가 + `onEngineStop`(물리 레이아웃 정착 후 정확히 한 번 불리는 실제 콜백)에 `Graph.controls().maxDistance`(실제 레이아웃 최대 거리의 3배) 상한을 걸어 애초에 빈 허공까지 못 나가게 함. **검증 한계(A-5, 숨기지 않음)**: 이 세션 브라우저 프리뷰가 이 파일을 열 때 프레임을 합성 안 하는 상태라(스크린샷 자체가 매번 "합성 안 함"으로 실패) `requestAnimationFrame`도 애니메이션 카메라 이동도 전혀 동작을 안 해서, 동기 실행·`requestAnimationFrame`·`setTimeout` 세 가지 방식을 실제로 다 시도해봤지만 실제로 걸리는지 끝까지 확인 못 함 — `onEngineStop`이 API로서 실존하고 우리 코드가 올바르게 등록했다는 것만 소스 레벨 회귀 테스트로 잠금. 회귀 2케이스, 누적 **167 passed**. 커밋 `d7932d5`. **다음 세션에서 실제 브라우저 재확인 필요**(TODO.md에 명시). |
| 2026-08-12 (relink) | Claude+Codex | **볼트 전체 재연결(relink) `DONE`**. 실측: 볼트 73노트 중 34개 완전 고립 — topic 기반 링크는 배치 단위로만 작동하고, 배치 간 임베딩 연결(`ai_links`)은 실 65노트에 한 번도 적용된 적이 없었으며, M-Harvest 승격 노트는 링크가 항상 빈 배열. 설계를 사용자 승인 후 **OpenAI Codex CLI**(`codex exec -s workspace-write`, 이번엔 읽기전용 아니라 실제 코드 작성 권한)에 구현 위임. `scripts/relink.py` 신규 — `enrich.LINK_SIM_THRESHOLD`(0.7, IMPAI-002 실측값, `import_deonlv.py`에서 옮겨 공유) 재사용, topic 같으면 스킵·기존 수동 링크 존중·대칭 쓰기, `<!-- relink:start/end -->` 마커로 안전하게 본문 구간 교체(frontmatter 안 건드림, `build.py`의 기존 위키링크→엣지 파싱을 그대로 재사용). `vault.py`에 `extract_definition()` 공용 헬퍼 신설(harvest.py와 공유). **검토 중 발견·수정**: `LINK_SIM_THRESHOLD`를 옮기며 그 실측 근거 상세 주석이 옛 위치에 고아로 남았던 것을 실제 상수 옆으로 이동. 단위 테스트 4케이스. **실데이터**: dry-run → 새 연결 25쌍/변경 27개(예시 육안 확인상 전부 타당) → 사용자 확인 후 실제 실행 → **고립 노드 34→20개로 실제 감소**(엣지 141→166) 재빌드로 확인. 원래 예시로 들었던 "LLM 개념" ↔ "RAG·LangChain" 쌍은 실제 유사도 0.533으로 임계값 미달이라 여전히 안 이어짐 — 정직하게 기록(A-5). pytest **171 passed**(167+4). 커밋 `fd5df3e`+`a624ee1`. 부수적으로 `.claude/launch.json` 개발서버(`http://localhost:8420`, `dist/` 서빙) 신설(커밋 `44c2e42`) — 이후 3D 재검증 시도에도 썼으나 "브라우저 패널 미표시" 문제 자체는 서빙 방식과 무관함을 재확인. |
| 2026-08-12 (Review) | Codex | **복습 우선순위 큐 `DONE`**: `review.py`에 선택적 frontmatter `priority`(기본 0)를 도입하고 `due_in - priority` 정렬 키로 큐 순서를 가중했다. 기존 `due_in <= 0` 마감 필터는 유지해 미마감 카드가 priority만으로 들어오지 않게 했고, `--list`에는 양수 priority만 `· Pn`으로 표시했다. `tests/test_review.py`에 기본값·우선순위 역전·미마감 제외 3케이스 추가. `README.md`·`TODO.md`·`HISTORY.md` 갱신. 전체 pytest는 저장소 내부 basetemp에서 **174 passed**. 기본 명령은 Windows 임시 디렉터리 접근 거부로 setup error가 났지만 코드 테스트는 전부 통과. 실 볼트 `review.py --list`는 73개를 기존 연체일순으로 출력했고 실제 priority 필드 0개라 회귀 없음. `vault.py`·`build.py`·템플릿·실제 노트는 미변경. |
| 2026-08-12 (쿼리 검색) | Claude+Codex | **그래프 검색창 쿼리 문법 `DONE`**(Codex CLI 구현). `dist/graph.html`·`graph-3d.html` 검색창에 공백 기준 암묵적 AND 토큰 파서 추가 — `tag:값`, `due`/`ease`/`lapses`/`reps`/`degree`에 대한 `>`/`<`/`>=`/`<=` 비교, 인식 안 되는 토큰은 기존처럼 term 부분 일치로 폴백. **검토 중 발견·수정한 실버그**: 숫자 비교 파서가 `Number(n[field])`부터 계산한 뒤 `Number.isFinite()`로 "값 없으면 필터링 안 함"을 보장하려 했는데, JS `Number(null)`이 `0`이지 `NaN`이 아니라서(`due`는 복습 이력 없는 노드에서 실제로 null일 수 있음, `V.days_until_review()`가 `None` 반환) 이 가드를 통과해버려 "연체 0일"처럼 잘못 걸릴 뻔했다 — `Number()` 변환 전에 null/undefined를 먼저 걸러내도록 2D·3D 양쪽 수정, 회귀 테스트로 잠금. 새로 만든 개발서버(`http://localhost:8420`)로 실제 브라우저 JS 상태 직접 확인(H-1): `tag:llm`(기대2/실제2), `due<-30`(기대48/실제48), AND 결합(기대2/실제2), 일반 문자열 하위호환 전부 기댓값과 정확히 일치(2D·3D 둘 다). pytest **176 passed**(174+1 Codex+1 리뷰 중 추가). 커밋 `45432c9`. |
| 2026-08-12 (journal) | Claude+Codex | **데일리 노트 캡처(journal) `DONE`**(Codex CLI 구현). `.journal/YYYY-MM-DD.md`(git 비추적) 불릿을 `scripts/journal.py`가 M-Harvest의 기존 `write_inbox()`/`regen_inbox_md()`를 재사용해 `notes/_inbox/`·`INBOX.md`에 스테이징 — 새 파이프라인 안 만들고 `.harvest/state.json`의 `journal` 날짜별 불릿개수 워터마크만 추가해 기존 소스(git)와 나란히 증분 처리. **검토 중(직접 pytest 실행) 발견·수정한 실버그**: `harvest_journals()`가 상대경로 계산에 자기 모듈 전역 `ROOT`(항상 실 프로젝트 경로)를 참조해, `do_commit=False`를 줘도 `commit()` 호출 전에 무조건 실행되는 그 줄에서 `tmp_path` 기반 합성 테스트 2개가 `ValueError`로 죽음(실제 CLI 기본 경로는 항상 진짜 ROOT라 Codex의 실데이터 검증에선 안 드러났던 버그 — 합성 테스트와 실데이터 검증이 서로 다른 버그를 잡은 사례). `root=` 매개변수를 추가해 고치고 테스트 수정. 고친 뒤 실 볼트에 재검증: 테스트용 불릿 → dry-run(1개 확인) → `--no-commit` 실행 → `notes/_inbox/`·`INBOX.md` 실제 반영 확인 → 전부 원상복구(해시 대조로 확인). pytest **182 passed**(176+6). 커밋 `3423559`. |
| 2026-08-12 (그래프 시인성) | Claude | **노드 간격·라벨 축약 `DONE`**(사용자 실사용 피드백: relink 재보정으로 엣지 38→263개가 되며 기존 레이아웃이 너무 촘촘해짐). d3-force `charge`/`link.distance`/`collide` 조정 + 라벨 14자 축약(hover/클릭 상세엔 전체 제목 유지), 2D·3D 동일 적용. 실 브라우저에서 d3 시뮬레이션 400틱 강제 실행(rAF 의존 없이 최종 배치 확보)으로 실측: 기존 파라미터+전체 라벨 45쌍 겹침 → 신규 14자축약+파라미터 4쌍(2628쌍 중). 커밋 `af2e55e`. |
| 2026-08-12 (키워드 그래프) | Claude+Codex | **키워드 중심 그래프 `DONE`**(사용자 요청: "LLM 노드 클릭 → 관련 자료 전부 보기", Codex CLI 구현+Claude 실볼트 완성). `scripts/keywords.py` 신설 — 제목+`## 정의` 섹션만 스캔하는 규칙 기반 태그 백필(본문 전체/위키링크 섹션 스캔은 실측으로 실패 확인 — 다른 노트 제목이 오염원이었음) + 임베딩 centroid 보완. Codex 환경은 KURE-v1이 막혀(`WinError 10013`) 규칙 기반만 실 볼트 적용, Claude가 임베딩 보완을 이어받아 완료. **실 브라우저 검증 중 발견·수정한 버그 3건**: (1) 임베딩 보완이 "ml"/"dl"/"nlp"/"numpy" 같은 넓은 우산 개념을 18~49% 과다포함 — `mysql`(5개)/`numpy`(13개) 사이 자연스러운 gap 근거로 `max_embed_additions=8` 상한 신설, 116개 추가→11개로 정밀화. (2) 2D/3D 토글이 bipartite 노드 집합에 노트를 빠뜨려 클릭하면 실제로 "node not found" 예외로 깨져 있었음(정적 리뷰로는 못 잡았고 실제 클릭해보고 발견) — 키워드 노드+연결된 노트의 합집합으로 수정. (3) `build_keyword_graph()`가 `keywords.py`의 관리용 태그 제외 목록을 공유 안 해 "키워드:일자" 같은 죽은 노드가 새어나옴 — 상수 재사용으로 제거. 최종 실 볼트: 태그 33개 노트에 36개 추가(llm 2→8), 키워드 그래프 12노드/68엣지, 실 브라우저에서 토글→클릭→상세패널 정상 확인. pytest 191 passed. `KEYWORD_EMBED_THRESHOLD=0.65`/`max_embed_additions=8`은 llm 계열로만 실측(A-5, 일반화 미검증). |
| 2026-08-13 (그래프 3종 개선) | Claude | **`DONE`**(사용자 실사용 피드백 3건). (1) 연결된 노드 사이 거리를 고정값(130) 대신 `labelSpan` 함수(반지름+라벨 길이)로 계산 — 전날 수정이 전역 반발력만 키워 연결 *안 된* 노드만 멀어지게 했던 것을 사용자가 정확히 지적, 라벨 겹침 3/263쌍→0/263쌍(fresh 시뮬레이션 400틱 old-vs-new 비교로 실측). (2) `build_graph()`에 union-find로 연결 성분(`component`) id 부여, 2D에 성분 크기 2 이상마다 오오라(3개↑는 convex hull, 2개는 캡슐) — 클릭 시 현재 줌에서 이미 화면에 다 들어와 있으면 `fitCluster()`로 그 군집만 확대, 항상 특징(주요 태그 top5·날짜범위·노트목록) 패널 표시, 키워드 모드 전환 시 숨김. (3) 시작 화면 옵션(전체보기/최근 작업 노드) select 추가, `localStorage` 유지, 2D는 `sim.on("end.initial",...)`(자기 해제형이라 드래그 재가열 때 화면 안 되돌림) 3D는 기존 `onEngineStop`에 합침(`onEngineStopOnce`). 실 브라우저 검증: 군집 클릭 시 실제 확대(scale 0.055→0.123), 시작화면 select 즉시 반영, 키워드 모드 토글 시 오오라 숨김/복원, 콘솔 에러 0건. `svg.transition()` 애니메이션은 이 세션 프리뷰가 rAF를 안 돌려 검증 불가해 기존 "전체보기" 버튼과 같은 즉시 적용(`svg.call`)으로 통일. pytest 195 passed. |
| 2026-08-13 (군집 간격+설정 패널) | Claude+Codex | **`DONE`**(사용자 실사용 피드백 후속, Codex CLI 구현+Claude 실 브라우저 크로스검증). (1) 위 "그래프 3종 개선"의 `labelSpan` 링크거리 증가가 부작용으로 군집(연결 성분) 간 거리도 함께 늘렸음을 사용자가 지적 — 실측(fresh 시뮬레이션 400틱): charge -250→군집간 최소거리 294px, -350→673px, -520(기존)→745px, -700→1042px. 기본값 -520→-350, "군집 간격"(좁게/보통/넓게) 옵션 신설. (2) 고립 노드(어느 군집에도 안 속함) 발견성 — 사용자 질문 "어떻게 볼 수 있게 할 거야?"에 대응해 점선 테두리 시각 구분 + 클릭 즉시 포커스 이동하는 목록 추가. Claude가 "빈도" 패널에 평범한 리스트로 초안을 넣으려다 사용자가 "워드클라우드 형태가 맞지 않냐"고 반려, "ui/ux는 코덱스 CLI가 만들고 교차검증하라"는 지시에 따라 되돌리고 Codex에 위임. (3) 브랜드 바 `float:right` 레이아웃이 버튼 5개(빈도/키워드중심/복습/전체보기/⚙설정)로 늘며 찌그러지던 버그(사용자 스크린샷 제보)를 `display:flex;flex-wrap:wrap`으로 수정. 시작화면·군집간격 select와 고립 노드 목록을 기존 빈도/복습과 동일한 오버레이 패턴의 새 "⚙ 설정" 패널로 통합. 실측 로직(charge 프리셋 값)은 Codex가 그대로 유지, 배치만 재설계. 실 브라우저 검증: 브랜드 바 버튼 6개 겹침 0/화면 밖 이탈 0(2D·3D), 설정 패널 열기/ESC/바깥클릭 닫기, 고립 노드 5개 클릭→해당 노드 상세 정상 표시, select 새 위치에서 정상 동작(군집간격 "넓게"→실제 charge -520 확인), 콘솔 에러 0건. pytest 198 passed. |
| 2026-08-13 (3D 군집 오오라) | Claude+Codex | **`DONE`**(사용자 요청: "3D에서도 줌아웃 일정 이상 되면 오오라 생기게", Codex CLI 구현+Claude 크로스검증). Claude가 먼저 필요한 vendor API(`Graph.scene()`/`camera()`/`renderer()`/`onEngineTick()`, `THREE.Raycaster`/`SphereGeometry`/`MeshBasicMaterial`)를 grep으로 실존 확인 후 Codex에 브리핑. `vendor/three.min.js`가 애드온 없이 코어만 포함해 convex hull 대신 구(sphere)로 근사. `onEngineStopOnce()`에서 성분 크기 2 이상 군집마다 반투명 구 메시 생성, 카메라~centroid 거리가 레이아웃 평균 반경 3배 초과 시 표시(`Graph.controls()`의 실제 공개 `"change"` 이벤트로 카메라 이동마다 재판정), 클릭은 `Graph.onNodeClick`이 커스텀 메시엔 안 걸려 `THREE.Raycaster` 직접 구현. **Claude가 실 브라우저에서 발견·수정한 버그**: 이 세션 환경은 requestAnimationFrame이 안 돌아 3D 물리 시뮬레이션이 자연 안정화되지 않으므로, 노드에 결정론적 합성 좌표를 직접 대입하고 `createClusterAuras()`/`updateClusterAuraVisibility()`/`onClusterAuraClick()`을 직접 호출해 실측 — 이 과정에서 `THREE.Raycaster.intersectObjects()`가 `mesh.visible`을 확인하지 않는다는 걸 발견(숨긴 오오라도 클릭에 잡히고, 심지어 더 가까운 숨긴 오오라가 의도한 보이는 오오라보다 먼저 hit됨). `visibleAuras=clusterAuras.filter(m=>m.visible)`로 걸러서 수정, 이후 재측정해 정확히 의도한 군집이 특정됨을 확인. 확인된 것: 군집 4개(55·8·3·2명) 정상 생성, `Graph.scene()`에 실제 등록, 카메라 거리 기반 표시/숨김 정확히 토글, 키워드 모드 전환 시 숨김, 빈 곳 클릭해도 예외 없음. pytest 199 passed. **한계**: 실제 카메라 애니메이션·화면 렌더링은 기존 3D 항목들과 동일하게 실 브라우저 재확인 필요. |
| 2026-08-13 (M-Web WEB-001) | Claude | **`DOING`(1/5)**. 사용자가 Vercel 배포를 물어보며 시작한 대화가 "각자 자기 GitHub 저장소 연결 + 서버 없음 + 임베딩은 각자 로컬"로 스코프가 좁혀져 [plan_M-Web_20260813_1713.md](../plans/plan_M-Web_20260813_1713.md) 작성 후 착수. `web/github-client.js`(GitHub REST API — tree recursive fetch로 `notes/**/*.md` 목록, contents API로 파일별 base64 fetch+UTF-8 디코딩, PAT 선택적) + `web/index.html`(WEB-001 검증용 테스트 하니스). `.claude/launch.json`에 `web`(포트 8421) 추가. **실 검증**: 대상 저장소 `roroblack/MyKeyDict`가 public임을 먼저 확인(비공개였으면 PAT 없인 테스트 불가), 실 브라우저에서 실제 GitHub API 호출 — tree API로 89개 파일 발견(origin/main이 로컬 HEAD보다 17커밋 뒤라 로컬 73개와 다름, 예상된 차이), 15개 파일 fetch+한글 콘텐츠 디코딩 성공 확인 후 비인증 60/시간 한도를 실제로 초과시켜 rate limit 에러 경로까지 실측. **실측 중 발견한 것**: GitHub Contents API의 403(rate limit) 응답에 CORS 헤더가 없어 브라우저가 응답을 아예 못 읽고 "Failed to fetch"(네트워크 레벨 실패)로 뭉뚱그림 — `ghFetch()`의 `fetch()` 호출을 try/catch로 감싸 이 경우에도 "PAT 추가하라" 힌트가 나가도록 수정, 합성 mock으로 재검증. base64↔UTF-8 왕복(한글+이모지)도 직접 검증해 정확히 일치 확인. 다음: WEB-002(`vault.py` 파싱 JS 포팅). |
| 2026-08-14 (M-Web WEB-002) | Claude | **`DOING`(2/5)**. `web/vault.js` 신설 — `scripts/vault.py`(`iter_note_paths` `_`-prefix 제외, `split_frontmatter`, `extract_definition`, `days_until_review`)와 `scripts/build.py`의 `parse_note`/`collect`를 JS로 1:1 포팅. YAML은 `npm pack js-yaml`로 받은 UMD 브라우저 빌드(`web/vendor/js-yaml.min.js`, MIT) — 배포 디렉터리 구조가 아직 안 정해져 `web/`이 자체 완결적이도록 프로젝트 루트 `vendor/`가 아니라 `web/vendor/`에 둠. `days_until_review`는 JS Date의 로컬 타임존 함정을 피하려 전부 UTC(`Date.UTC`) 기준으로 계산, `Date.UTC`가 잘못된 날짜를 자동 정규화하는(Python은 `ValueError`) 차이도 재검증으로 막음. **검증(계획서 §3.3대로 Python vs JS 실측 대조)**: 실 볼트 노트 10개+`_index.md` 1개를 Python으로 기준 출력 뜨고 같은 원본 내용을 브라우저 JS 포트로 돌려 필드 단위 대조 — 제외 규칙(11→10, `_index.md` 정확히 제외) 일치, `parse_note` 9개 필드(`path` 제외 — OS 경로구분자 차이일 뿐 실버그 아님) 전부 완전 일치, `days_until_review` 10개 전부 일치, `extract_definition` 글자 수까지 정확히 일치. `web/index.html`을 파싱 결과(태그·링크수·복습 남은 일수·정의 미리보기) 표시로 갱신. **한계(A-5)**: JS 자동화 테스트 프레임워크 아직 없음 — 이번 검증은 브라우저 1회성 대조, 회귀 방지용 반복 실행 체계는 다음 슬라이스 과제. 다음: WEB-003(`build_graph`/`build_keyword_graph` 포팅). |
| 2026-08-14 (M-Web WEB-003) | Claude | **`DOING`(3/5)**. `web/build-graph.js` 신설 — `scripts/build.py`의 `build_graph()`(term/alias 키 매핑, 엣지 중복제거, 방향성 backlinks, degree, 고립 노드, union-find `component`)와 `build_keyword_graph()`(`keywords.py`의 `MANAGEMENT_TAGS` 제외, bipartite 키워드 그래프)를 JS로 포팅. **검증 범위를 실 볼트 전체(73노트)로 확대**: WEB-002는 10개 샘플로 충분했지만 그래프 구성은 노트 간 관계(엣지·backlinks·연결 성분)가 핵심이라 일부 샘플로는 의미 있는 대조가 안 됨 — Python `build.py`로 기준 출력을 JSON으로 뜨고 같은 원본 파일 73개를 브라우저 JS 포트(`collect`→`buildGraph`→`buildKeywordGraph`)로 전부 돌려 대조. 결과: 개수 일치(노드73·엣지263·고립5·깨진링크0·키워드노드12·키워드엣지68), 고립 노드 집합·엣지 263개 전부·노드 13개 필드 전부 완전 일치, **연결 성분(9개) 그룹핑까지 정확히 일치**(component id 자체는 두 구현에서 부여 순서가 달라 임의값이라 "어떤 노드끼리 같은 그룹인가"로 비교 — union-find 위상이 실제로 동일함을 확인), 키워드 그래프(노드·엣지)도 완전 일치. `web/index.html`에 그래프 통계(노드/엣지/고립/군집수/깨진링크/키워드) 표시 추가, `fetchAllNotes`를 로컬 실데이터로 스텁 교체해 실 GitHub 재호출 없이 fetch→parse→build 전체 흐름을 종단 검증(콘솔 에러 0건). 다음: WEB-004(기존 `HTML_TEMPLATE`/`HTML_3D`의 D3/Three.js 렌더링 코드를 fetch 기반 `DATA`에 연결). |
