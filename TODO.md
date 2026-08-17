# TODO.md — MyKeyDict 러닝 체크리스트

> 작업할 사항이 생기면 여기에 추가하고, 끝내면 `[x]`로 체크하며 진행한다.
> 이건 **빠른 러닝 체크리스트**다. 상세 트래커(상태·의존성·완료기준)는
> [docs/todo_list/implementation_todo.md](docs/todo_list/implementation_todo.md), 규칙은 [RULE.md](RULE.md).
> Last updated: 2026-08-14

---

## 완료 (Done)

- [x] 그래프 검색창 쿼리 문법 추가 (`tag:` 및 `due`/`ease`/`lapses`/`reps`/`degree` 비교)
- [x] 데일리 저널 불릿을 M-Harvest 인박스에 증분 캡처하는 `journal` 기능 추가
- [x] **문서 갱신 누락 점검**(사용자 요청): `implementation_todo.md`에서 최근 기능 5개(히트맵·3D
  전체보기·relink·쿼리검색·journal) Progress Log 누락 발견·소급 추가, `integration_overview.md`
  §6 마일스톤 표가 최초 계획 이후 전부 `TODO`로 방치돼 있던 것 발견·현재 상태로 정정, README
  명령 요약 블록에 `harvest`/`harvest-apply`/`journal`/`journal-harvest` 누락 발견·추가. 버그
  리포트 자체(HISTORY.md 기록)는 점검 결과 문제없음. 상세: [HISTORY.md](HISTORY.md) 2026-08-12

- [x] 프로젝트 현황 분석 (claude/manus 프로토타입 비교)
- [x] 거버넌스 도입 — RULE.md / HISTORY.md / docs 4-folder
- [x] 통합 설계서 작성 (integration_overview) — 베이스=keyword-vault, 이식 G1~G3
- [x] M1 계획서 + 상세 트래커 작성
- [x] DeonLv 저장소 분석 (56글, 범주칩 확인) → 임포터 feasible 결론
- [x] 웹 리서치로 로컬 모델 선정 (임베딩 KURE-v1 / 생성 Qwen3 4B) → 보고서 2종
- [x] 생성 모델 정정: Qwen3 4B → **Gemma 4 E4B**(2026-04, Apache 2.0·멀티모달) → 리포트 §6b 추가
- [x] Layer 1 재확인: **KURE-v1 유지**(후속 없음), 경량대안 EmbeddingGemma→**BGE-M3/Qwen3-Embedding**로 정정(한국어 부적합) → 리포트 §6c
- [x] G5(워크스페이스 하베스터) 설계 채택: 하이브리드+인박스 리뷰 → overview G5·M-Harvest 마일스톤 추가
- [x] G4 + 마일스톤 M-Import / M-Import-AI 설계 반영 (overview·트래커·HISTORY)
- [x] 루트 TODO.md 신설
- [x] **[코드]** M1-001: keyword-vault 루트 승격(8노트) + 스모크 테스트(build.py 정상, graph.html 오프라인) ✅
- [x] **[코드]** 루트 git init + 초기 커밋(c164bac), prototype/ gitignore (M4-001 당겨옴)
- [x] **[코드] M1 완료**: commit.py + new/review 자동커밋 + Makefile/README. pytest 7 passed, H-3 5케이스, 보고서 2종 ✅
- [x] **[코드]** `new.py` 버그 2건 수정 (YAML 인젝션 — term에 콜론 있으면 파싱 실패 / 빈 slug).
  IMP-003 착수 전 선결. 회귀 7케이스, 누적 21 passed. 상세: [HISTORY.md](HISTORY.md) 2026-08-05.
- [x] **[코드]** `scripts/vault.py` 신설 — build/review/stats의 frontmatter 파싱·마감일 계산
  중복 3벌 통합. 회귀 8케이스, 누적 29 passed. 상세: [HISTORY.md](HISTORY.md) 2026-08-06.
- [x] **M-Import 완료** (IMP-001~005): DeonLv 규칙 기반 임포터 전체. `extract.py`(파싱+범주매핑)·
  `notegen.py`(노트생성)·`import_deonlv.py`(CLI). **실제 65글 임포트 완료** — vault 노트 8→73개,
  `import(deonlv): 65 notes` 커밋. 실행 중 실버그 1건 발견·수정(에디터 백업파일 미필터). pytest 59
  passed. 보고서: [report_20260810_1506.md](docs/reports/report_20260810_1506.md)(+easy) ✅
- [x] **M2 완료** (주간 롤업, G2): `stats.py`에 `--rollup` 추가, 실 vault 10주차 전부 `_index.md`
  생성 + 실제 `rollup: 10 weeks` 커밋. 검증 중 실버그 1건 발견·수정(부모 디렉터리 미생성). pytest 69
  passed. 보고서: [report_20260810_1520.md](docs/reports/report_20260810_1520.md)(+easy) ✅
- [x] **M3 완료** (빈도 시각화, G3): `build.py`(2D+3D)에 태그/키워드 워드클라우드 오버레이 패널,
  외부 라이브러리 없이 flex-wrap 구현. 보고서: [report_20260810_1654.md](docs/reports/report_20260810_1654.md)(+easy) ✅
- [x] **실버그 수정**: 3D 그래프(`graph-3d.html`)가 M1부터 실제로는 한 번도 렌더링된 적 없었을 수
  있는 벤더 조합 버그 발견·수정. `vendor/three.min.js`에 없는 `THREE.Timer`를 `3d-force-graph.min.js`
  가 있다고 착각해 죽던 문제(`Ak.Timer is not a constructor`) — `build.py`에 폴리필 추가. 사용자의
  실 브라우저 보고로 발견. 회귀 3케이스, 누적 72 passed. 상세: [HISTORY.md](HISTORY.md) 2026-08-10 ✅
- [x] **M-Import-AI IMPAI-001~003**: `enrich.py`(KURE-v1 로컬 임베딩 + x600 GPU서버 Ollama 원격
  생성) + `import_deonlv.py`에 `--enrich embed|llm|both` 통합. 실 65글 전체 실행 — 범주추론10·
  자동링크25·term축약65, slug충돌0. 실행 중 진짜 버그 3건 발견·수정(Ollama Modelfile 커스텀 템플릿,
  Windows 셸 UTF-8 mojibake, 최근접이웃 오분류→centroid로 교체). 생성 결과에서 잘림 아티팩트 1건
  발견해 "생성 LLM은 검토 후 커밋" 규칙(강제 no-commit)이 실제로 필요함을 실증. pytest 98 passed.
  상세: [HISTORY.md](HISTORY.md) 2026-08-10 ✅
- [x] **M-Import-AI 완료(IMPAI-004)**: 실 A/B로 KURE-v1 vs BGE-M3 비교 — 13건 중 12건 동일 결과라
  **KURE-v1 기본값 유지**. `requirements-ai.txt` 분리 + `fallback_20260811_1039.md`(RULE §5 근거) +
  README §M-Import-AI. pytest 98 그대로. 보고서: [report_20260811_1043.md](docs/reports/report_20260811_1043.md)(+easy) ✅
- [x] **M4 완료 — 원래 계획된 M0~M4 마일스톤 큐 전체 마감**: 오프라인 영속성을 네트워크 모니터링으로
  실제 확인(요청 0건, R0-5 실증). README 재검토 중 실제 모순("vendor 폴더 불필요") + 누락된 M3
  섹션 발견·수정, §사용 시나리오 신설. 보고서: [report_20260811_1105.md](docs/reports/report_20260811_1105.md)(+easy) ✅
- [x] **실버그 수정**: 사용자 실사용 보고 2건 — 3D 클릭 시 과도한 확대(고정 시야거리 90이 실제
  레이아웃 스케일보다 8% 수준밖에 안 됨) + 2D 최소 줌으로도 전체가 안 보임(scaleExtent 0.3이 필요한
  0.118보다 큼). 둘 다 고정 매직넘버를 실측 레이아웃 스케일 비례 계산으로 교체, 2D엔 "전체보기"
  버튼도 추가. 회귀 3케이스, 누적 101 passed. 상세: [HISTORY.md](HISTORY.md) 2026-08-11 ✅
- [x] **복습 히트맵 + 골칫거리 노트**(사용자 지시, Anki 아이디어): `review.py`에 `lapses`(leech
  카운터, q<3일 때만 누적·절대 리셋 안 됨) + `.review_log.jsonl`(append-only 복습 이력, frontmatter
  `review.last`는 최신 한 점만 남기던 한계 보완) 신설. `build.py` 사이드바에 **복습** 패널 추가 —
  최근 16주 히트맵(GitHub 기여도 그래프 스타일) + lapses 상위 골칫거리 노트 목록(클릭→포커스).
  이 로그 도입 **이전** 복습 기록은 소급 복원 불가(명시). 2D·3D 브라우저에서 실제 클릭해 렌더링
  확인. pytest 17케이스 추가, 누적 165 passed. 상세: [HISTORY.md](HISTORY.md) 2026-08-11 ✅
- [x] **볼트 전체 재연결(relink)**(설계는 사용자 승인 후 Codex CLI에 구현 위임): KURE-v1 의미
  비교로 topic 간 연결을 재계산하고, 본문 관리 구간(`<!-- relink:start/end -->`)에 양방향
  위키링크를 idempotent하게 기록. **실데이터**: 실 볼트 dry-run → 새 연결 25쌍/변경 27개, 예시
  전부 육안 확인상 타당. pytest 171 passed. 실제 반영(비-dry-run)은 사용자 확인 대기. 상세:
  [HISTORY.md](HISTORY.md) 2026-08-12 ✅
- [x] **복습 우선순위 큐**: 선택적 `priority`로 마감 카드 정렬 가중치 추가, 테스트·문서화 및 실 볼트 `--list` 회귀 확인 ✅

## 지금 할 일 (Now)

- [x] **relink threshold recalibration**: `RELINK_SIM_THRESHOLD=0.63` 신설(0.70은 import_deonlv용으로 그대로 유지),
  `sim_threshold` 파라미터 주입. Codex 구현 후 Claude가 실 볼트에 직접 적용·검증: `--dry-run`이 예측 엣지셋과
  일치, `--no-commit` 적용 후 노트 51개 갱신, `build.py` 재생성 결과 **73노드/263엣지, 고립 20→5** (예측치와 정확히 일치).
  남은 5개(Function Calling·Tool·ReAct·NAVER 뉴스분류·Vector DB/RAG·번역모델구조·트랜스포머)는 볼트 내 근접 주제
  없어 의도적 고립. pytest 183 passed. 상세: [HISTORY.md](HISTORY.md) 2026-08-12 ✅

- [x] **그래프 시인성 개선**(사용자 실사용 피드백: "노드 너무 따닥따닥, 키워드 글자 너무 길다"):
  2D d3-force 파라미터 조정(charge/link distance/collide 반지름) + 14자 라벨 축약(hover 툴팁/
  클릭 상세패널엔 전체 제목 유지), 3D도 동일 적용. 실 브라우저 실측(400틱 강제 실행): 라벨 겹침
  45쌍→4쌍(2628쌍 중). 상세: [HISTORY.md](HISTORY.md) 2026-08-12 ✅

- [x] **키워드 중심 그래프**(사용자 요청: "LLM 노드 클릭 → 관련 자료 전부 보기"): `scripts/keywords.py`
  신설(제목+정의 스코프 규칙 백필 + 임베딩 centroid 보완, 관리용 태그 제외), `build.py`에 2D/3D
  노트↔키워드 전환 토글 추가. Codex 구현 위임 후 Claude가 실 볼트 임베딩 보완 적용 + 실 브라우저
  검증 중 버그 3건 발견·수정(임베딩 보완이 ml/dl/nlp 같은 넓은 개념을 과다포함 → 상한 신설,
  토글이 bipartite 노드 집합 누락으로 실제로는 깨져있었음, 관리용 태그가 키워드 노드로 새어나옴).
  최종: 키워드 12개/엣지 68개, llm 2→8개 연결. pytest 191 passed. 상세: [HISTORY.md](HISTORY.md) 2026-08-12 ✅

- [x] **그래프 3종 개선**(사용자 실사용 피드백): (1) 연결된 노드 사이 거리를 라벨 길이 기반으로
  자동 계산(고정 130 → `labelSpan` 함수) — 어제 수정이 연결 안 된 노드만 멀어지게 했던 것을
  바로잡음, 라벨 겹침 3/263쌍→0/263쌍. (2) 노드 군집(연결 성분)에 오오라 표시 + 화면에 군집
  전체가 들어와 있을 때 클릭하면 그 군집만 확대 + 주요 태그·기간 등 특징 표시. (3) 시작 화면
  옵션(전체보기/최근 작업 노드)을 설정에서 선택, localStorage로 유지. 실 브라우저 검증 완료
  (군집 클릭 시 실제 확대: scale 0.055→0.123, 콘솔 에러 0건). pytest 195 passed. 상세:
  [HISTORY.md](HISTORY.md) 2026-08-13 ✅

- [x] **군집 간격 옵션 + 설정 패널 + 브랜드 바 버그 수정**(사용자 실사용 피드백 후속): 군집 간격이
  더 멀어진 원인(labelSpan 부작용) 규명 + 기본 charge -520→-350 + 좁게/보통/넓게 옵션 신설.
  고립 노드 시각 구분(점선) + 설정 패널에서 클릭해 바로 찾아가는 목록 추가. 브랜드 바 버튼이
  5개로 늘며 float 레이아웃이 찌그러지던 버그(사용자 스크린샷 제보)를 flexbox로 수정. UI/UX는
  사용자 지시대로 Codex CLI가 구현 → Claude가 실 브라우저 크로스검증(버튼 겹침 0건, 설정 패널
  열기/ESC/바깥클릭 닫기, 고립 노드 클릭→포커스, select 새 위치에서 정상 동작 전부 확인).
  pytest 198 passed. 상세: [HISTORY.md](HISTORY.md) 2026-08-13 ✅

- [x] **3D 군집 오오라**(사용자 요청: "3D에서도 줌아웃 일정 이상 되면 오오라 생기게"): Codex CLI가
  구현(vendor API 실측 근거는 Claude가 사전 확인·브리핑), 성분 크기 2 이상 군집마다 반투명 구
  메시, 카메라~centroid 거리가 레이아웃 평균 반경 3배 넘으면 표시, 클릭 시 raycasting으로 군집
  확대+특징 패널. Claude가 실 브라우저에서 노드에 합성 좌표를 직접 대입해 로직 검증 중 버그 발견·
  수정: 이 vendor 버전 `Raycaster.intersectObjects()`가 `mesh.visible`을 무시해 숨긴 오오라도
  클릭에 잡히던 문제 → `visibleAuras` 필터 추가. pytest 199 passed. 실제 카메라 애니메이션은
  기존 3D 항목들과 동일하게 실 브라우저 재확인 필요. 상세: [HISTORY.md](HISTORY.md) 2026-08-13 ✅

- [x] **M-Web WEB-001**(사용자 지시, 설계서 [plan_M-Web_20260813_1713.md](docs/plans/plan_M-Web_20260813_1713.md)):
  GitHub 저장소를 정적/서버 없이 연결하는 첫 슬라이스. `web/github-client.js`(tree/contents fetch,
  PAT 선택적) + `web/index.html`(테스트 하니스). 실 공개 저장소(`roroblack/MyKeyDict`)로 검증:
  89개 노트 파일 발견, 15개 실제 fetch+UTF-8 디코딩 성공, rate limit(60/시간) 실제로 넘겨서 에러
  처리 경로까지 검증. GitHub 403 응답에 CORS 헤더가 없어 "Failed to fetch"로 뭉뚱그려지는 것을
  실측 발견, 힌트 메시지 추가로 수정. 다음: WEB-002(vault.py 파싱을 JS로 포팅). 상세:
  [HISTORY.md](HISTORY.md) 2026-08-13 ✅

- [x] **M-Web WEB-002**: `web/vault.js` 신설 — `vault.py`/`build.py`의 frontmatter 파싱·
  `_`-prefix 제외 규칙·정의 추출·복습 마감일 계산을 JS로 포팅(YAML은 `web/vendor/js-yaml.min.js`).
  **검증**: 실 볼트 노트 10개(+제외돼야 할 `_index.md` 1개)를 Python으로 기준 출력 뜨고 같은 원본을
  브라우저 JS 포트로 돌려 필드 단위 대조 — 제외 규칙·term/aliases/tags/links/created/review/year/
  week/body 전부 일치(path만 OS 경로구분자 차이, 실버그 아님), `days_until_review` 10개 전부 일치,
  `extract_definition` 글자 수까지 정확히 일치. JS 자동화 테스트 프레임워크는 아직 없음(정직하게
  명시 — 이번 검증은 1회성 브라우저 대조). 다음: WEB-003(`build_graph`/`build_keyword_graph` 포팅).
  상세: [HISTORY.md](HISTORY.md) 2026-08-14 ✅

- [x] **M-Web WEB-003**: `web/build-graph.js` 신설 — `build.py`의 `build_graph`(엣지·backlinks·
  degree·고립 노드·union-find 연결 성분)와 `build_keyword_graph`(관리태그 제외, bipartite 키워드
  그래프)를 JS로 포팅. **검증 범위 확대**: WEB-002는 10개 샘플이었지만 그래프 구성은 노트 간 관계가
  핵심이라 실 볼트 **전체 73개 노트**로 Python vs JS 대조 — 노드/엣지/고립/키워드그래프 개수 일치,
  엣지 263개 전부·노드 13개 필드 전부 완전 일치, **연결 성분 9개 그룹핑까지 정확히 일치**(id 자체는
  임의값이라 그룹 단위로 비교). `web/index.html`에 그래프 통계 표시 추가, 로컬 실데이터 스텁으로
  fetch→parse→build 전체 흐름 종단 검증. 다음: WEB-004(기존 D3/Three.js 렌더링 코드 연결). 상세:
  [HISTORY.md](HISTORY.md) 2026-08-14 ✅

- [x] **M-Web WEB-004**: `build.py` 안에 800줄 가까이 박혀있던 D3 렌더링 JS를 `web/graph-2d.js`/
  `web/graph-3d.js`로 추출(원본과 바이트 대조 검증)해서 정적 빌드와 웹 앱이 같은 파일을 공유하게
  함. DATA 주입을 텍스트치환에서 `window.MKD_DATA`/`window.MKD_REVIEW_LOG` 전역 읽기로 바꿔 웹 앱도
  런타임 치환 없이 그대로 로드 가능. **실 브라우저에서 발견한 버그**: 부트스트랩을 자체 `<script>`
  태그로 감쌌더니 이미 열린 `<script>` 안에 중첩되며 브라우저가 조기 종료 — 정적 테스트로는 안 잡히고
  직접 열어봐야 보이는 버그, 수정 후 재확인(회귀 테스트 추가). `git stash`로 리팩터링 전후 빌드
  출력을 바이트 대조(공백 1줄 빼고 동일) + `web/graph.html` 신설(fetch→구성→렌더 전체 페이지) 후
  실 볼트 73노트 데이터로 렌더링 통합 검증(키워드모드·설정패널·군집오오라·노드클릭 전부 정상).
  pytest 201 passed. 3D 웹페이지·실 GitHub 완전 종단검증(rate limit 회복 후)은 남음. 상세:
  [HISTORY.md](HISTORY.md) 2026-08-14 ✅

- [x] **M-Web WEB-005**: `web/`을 Vercel에 정적 배포 — **https://mykeydict-web.vercel.app**
  (서버리스 함수 0개, 빌드 단계 0개). rate limit이 회복된 뒤라 실 배포 사이트에서 진짜 GitHub
  API로 `roroblack/MyKeyDict` 공개 저장소를 연결→"그래프 보기"→실제 그래프 렌더링까지 종단 확인
  (노드 클릭·키워드 모드 정상, 콘솔 에러 0건). `index.html`의 남은 개발용 문구 정리 후 재배포.
  README에 "MyKeyDict Web" 절 추가(자기 저장소 연결법, fine-grained PAT 발급 안내 포함). M-Web
  전체 5/5 완료. 상세: [HISTORY.md](HISTORY.md) 2026-08-14 ✅

- [x] **M-Web WEB-006(애드혹, 계획서 범위 밖)**: `web/graph-3d.html` 신설(Codex CLI 위임, 2D와
  동일 패턴). **직접 검증 중 발견·수정한 실버그**: 추출된 셸에 `__GEN__`이 안 치환돼 `#repoLabel`
  요소가 없었는데 부트스트랩이 그 요소를 참조해 매번 `TypeError`로 그래프가 항상 로드 실패 —
  Codex의 정적 grep 검사로는 못 잡히는 종류(실 렌더링 필요), 2D와 동일 문구로 치환해 수정. 실
  브라우저에서 벤더 로드 순서(격리 하네스)와 `roroblack/MyKeyDict` 실 저장소 종단(노드48·엣지76)
  둘 다 검증, `index.html`의 3D 링크도 동작 확인. pytest 200 passed(무관한 기존 실패 1건 — 아래
  별도 기록). Vercel 재배포는 아직. 상세: [HISTORY.md](HISTORY.md) 2026-08-17 ✅
- [ ] **[무관, 별도 기록]** `tests/test_harvest.py::test_main_apply_real_run_moves_files_and_regenerates_inbox_md`가
  `notes/2026/W33/...` 경로를 하드코딩해 assert — 오늘(2026-08-17)이 ISO 34주차가 되며 실패하는
  시한폭탄형 테스트. WEB-006 검증 중 발견, 이번 작업과 무관해 미수정.

- [ ] **[결정 대기]** M-Harvest는 5/6까지 완료(HARV-006만 남음 — 아래 항목, 스캔범위 재확인 필요).
  "진행 원장 & 다음 아이디어" 아티팩트의 제안 항목(히트맵·relink·우선순위 큐·쿼리검색·journal)도
  전부 구현·검증 완료. 남은 후보: 읽은 글 하이라이트 하베스팅(실 데이터 없어 검증 애매)·"실험적"
  (File System Access API, 오프라인 약속과 긴장) 착수 여부 — 사용자 결정 필요.
- [ ] **[보류, 사용자 지시로 나중에]** 기존 임포트 실 65노트에 M-Import-AI 보강(범주·링크·term축약)
  소급 적용 — 계획서만 작성해둠, 착수는 나중에:
  [plan_M-Import-AI-migration_20260810_1856.md](docs/plans/plan_M-Import-AI-migration_20260810_1856.md).
  term 변경 시 파일명(slug)도 바뀌어 "신규 임포트" 경로로는 기존 파일을 안 건드리고 새 파일만 추가돼
  중복된다 — rename + backlink 갱신 + 커밋 격리를 다루는 별도 마이그레이션 코드가 필요.
- [x] `dist/graph.html`의 SVG viewBox 콘솔 에러 — `W = window.innerWidth - 330`이 사이드바 폭(330)보다
  좁은 화면(모바일 폭, 헤드리스 프리뷰의 innerWidth=0 등)에서 음수/0이 되던 문제. `Math.max(200, ...)`로
  clamp. 실 브라우저(dev server, 300x600 뷰포트)에서 innerWidth=330 재현 후 viewBox가 "0,0,200,660"으로
  정상 clamp되는 것 확인. 회귀 테스트 추가, pytest 184 passed. ✅
- [ ] **[재확인 필요]** 3D 그래프의 "전체보기" 버튼(`Graph.zoomToFit`)과 줌아웃 상한
  (`onEngineStop`에 건 `Graph.controls().maxDistance`) — 이 세션의 브라우저 프리뷰가 프레임을
  합성 안 하는 상태라 실제 동작을 끝까지 확인 못 함(코드는 vendor의 실제 API로만 구성돼 있고
  소스 레벨 회귀 테스트는 통과). 실제 브라우저에서: (1) 스크롤로 멀리 줌아웃해도 상한에서 멈추는지,
  (2) 그 상태에서 "전체보기" 클릭하면 카메라가 실제로 돌아오는지 확인. 상세: [HISTORY.md](HISTORY.md) 2026-08-11.

## 예정 (Backlog)

### M1 — 베이스 승격 + G1 자동 커밋 ✅ 완료
- [x] keyword-vault 본체를 루트로 복사 승격 ✅ (+ git init, 스모크 테스트)
- [x] `scripts/commit.py` (git 없으면 경고+건너뜀)
- [x] `new.py`/`review.py`에 `--commit/--no-commit`
- [x] Makefile·README 갱신
- [x] `tests/test_commit.py` + build 회귀 (7 passed)
- [x] 자체검토(H-3 5케이스) + 보고서 2종 + 트래커/HISTORY

### M-Import — DeonLv 임포터 (규칙 기반, 의존성 0) ✅ 완료
- [x] HTML 파서 (og:title/h1→term, description→정의, CH 헤딩→핵심) ✅
- [x] 범주 태깅 (index 범주칩 + 파일명 주제) ✅
- [x] 노트 생성 (notes/…/term.md + 링크) ✅
- [x] `import_deonlv.py` CLI + `make import` + graph 범주 필터 확인 ✅
- [x] 검증 + 보고서 2종 + 트래커/HISTORY — 실제 65글 임포트, pytest 59 passed ✅

### M-Import-AI — 로컬 모델 보강 (옵션, x600 GPU서버 연동) ✅ 완료
- [x] provider 인터페이스 + `--enrich embed|llm` (모델 없으면 강등) ✅
- [x] Layer 1 임베딩(KURE-v1): 범주 자동분류(centroid) + 자동 링크 — 실 65글로 검증 ✅
- [x] Layer 2 생성(Gemma 4 E4B, x600 Ollama): term 축약 (검토 후 커밋, 강제 no-commit 구현) ✅
- [x] 소규모 모델 비교(BGE-M3, 실 A/B — KURE-v1 유지 결정) + 의존성/인프라 문서화 + 보고서 2종 ✅

### M-Harvest — 워크스페이스 하베스터 (G5, 별도 볼트 레포에 지속 업데이트) — 5/6 완료
- [x] 소스 스캐너 + 변경 감지 (git 증분, watermark) ✅ *(non-git 파일 폴백은 다음 슬라이스로 축소)*
- [x] 변경→키워드 추출 (커밋메시지 기반, M-Import 코어 재사용) ✅ *(경로·README 기반은 다음 슬라이스)*
- [x] 중복 병합 (`--apply --dedup`, KURE 유사도 → 기존 노트에 재등장 append) ✅ (기본 OFF, 옵션 의존성 — 임계값 0.92는 오탐 위험 실측 기반, 진짜 중복 실사례는 아직 못 봄)
- [x] `notes/_inbox/` 스테이징 + `INBOX.md` 체크리스트 ✅ (실 27커밋으로 검증, `_` 폴더 그래프 제외 버그 수정)
- [x] `make harvest-apply` (체크→승격, 미체크→휴지통) ✅ (신뢰도 자동승격은 신호 없어 범위 밖)
  - [x] **실 인박스 28건에 실제 실행 완료**(승격0/휴지통28, 커밋 `f392da4`) — 사용자 확인 후 진행
- [ ] 다른 프로젝트로 확장 시 include/exclude·시크릿 배제 + 실 워크스페이스 검증 + 보고서 2종 — 다음 슬라이스(HARV-006, 사용자의 스캔범위 축소 결정 재확인 필요)

### M2 — 주간 롤업(G2) ✅ 완료
- [x] `stats.py` 주차 집계 → `notes/YYYY/Wnn/_index.md` 생성 + `make rollup` ✅

### M3 — 빈도 시각화(G3) ✅ 완료
- [x] `build.py` 인라인 워드클라우드/빈도 패널 (외부 도구 0) ✅

### M4 — 영속성·릴리스 ✅ 완료
- [x] 루트 `git init` + 오프라인 graph.html 열림 검증(네트워크 모니터링으로 실증) + README 최종화 ✅
