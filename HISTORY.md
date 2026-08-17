# HISTORY.md — MyKeyDict 작업 기록

> 모든 작업 진행사항을 시간순으로 기록한다. 최신 항목이 위로 오도록 추가한다.
> 규칙은 [RULE.md](RULE.md) 참조.

---

## 2026-08-17 (WEB-006)

### M-Web WEB-006: 3D 그래프 웹페이지(`web/graph-3d.html`) 추가

- **위임**: Codex CLI에 위임(2D 때와 동일한 패턴 — `HTML_3D`에서 마크업 셸만 바이트 단위로 정밀 슬라이스
  추출, 벤더 스크립트 로드 순서(three → `THREE_TIMER_POLYFILL` → three-spritetext → 3d-force-graph)
  준수, 부트스트랩을 `<script>` 태그로 중첩시키지 않기 등 WEB-004에서 겪은 버그를 미리 브리핑).
  `scripts/build.py`·`web/graph-3d.js`는 건드리지 않음(둘 다 정적 빌드와 공유되는 파일이라 위임
  범위에서 명시적으로 제외), git commit도 위임하지 않고 직접 검토 후 커밋.
- **Codex 산출물 독립 검증**(자체 보고를 그대로 믿지 않고 매번 하던 방식대로 직접 재확인):
  pytest 200 passed(무관한 기존 실패 1건 — 아래 별도 기록), 신규/변경 파일 전부 NUL 바이트·UTF-8
  스윕 클린, `scripts/build.py`·`web/graph-3d.js`가 실제로 안 바뀌었음을 `git status`/`git diff`로
  재확인.
- **실 버그 발견·수정**: Codex가 추출한 `web/graph-3d.html` 셸에 `__GEN__` 플레이스홀더가 그대로
  남아있었다(2D 때는 WEB-004에서 `__GEN__`을 `저장소 <span id="repoLabel"></span> · 노드 크기 =
  연결 수`로 치환했는데, 3D 셸 추출 시 이 치환이 누락됨). 그런데 3D용 부트스트랩 스크립트는 2D와
  동일하게 `document.getElementById("repoLabel").textContent = repoStr;`을 실행하므로, `#repoLabel`
  요소가 없어 매번 `TypeError`가 던져지고 catch에 걸려 **그래프가 항상 로드 실패 화면만 뜨는** 상태였다.
  Codex의 정적 검사(grep 기반)로는 이 버그를 못 잡았다 — DOM에 특정 id 요소가 있는지는 텍스트
  패턴 매칭으로 안 보이고, Codex 본인도 "터미널 환경이라 실제 렌더링은 미검증"이라고 정직하게
  보고했었다. `web/graph.html`과 동일한 문구로 치환해 수정.
- **실 브라우저 검증**(이번엔 내가 직접, 신선한 탭): (1) 벤더 로드 순서만 따로 격리 검증하려고
  임시 테스트 하네스(`web/_test_3d_harness.html`, 검증 후 삭제·미커밋)를 만들어 가짜 `MKD_DATA` 3개
  노드로 `graph-3d.js`를 로드 — `THREE.Timer`·`ForceGraph3D`·`SpriteText` 전부 정상 로드,
  `#graph` 안에 캔버스 생성 확인, 콘솔 에러 0건("Ak.Timer is not a constructor" 재발 없음). (2)
  `roroblack/MyKeyDict` 실 저장소로 `graph-3d.html` 종단 테스트 — 노드 48개·엣지 76개 정상 fetch·
  파싱·렌더링, `repoLabel`에 저장소명 정상 표시(버그 수정 확인), 비인증 GitHub API 한도로 인한
  개별 파일 403은 기존에 이미 처리되는 정상 동작(errors 배열로 집계, 부분 데이터로도 렌더링 지속 —
  WEB-005에서도 동일 패턴 관찰됨). (3) `index.html`의 "연결" 버튼 클릭 → 결과 HTML에 `graph-3d.html`
  링크 포함 확인.
- **무관한 기존 테스트 실패 발견**(이번 작업과 무관, 별도 이슈로 남김): `tests/test_harvest.py::
  test_main_apply_real_run_moves_files_and_regenerates_inbox_md`가 `notes/2026/W33/alpha.md`
  존재를 assert하는데, 오늘 날짜(2026-08-17)는 ISO 33주차가 아니라 34주차라 실패. 주차 번호가
  하드코딩된 시한폭탄형 테스트 — 이번 3D 작업과 무관하므로 수정하지 않고 기록만 남김.
- **변경 파일**: `web/graph-3d.html`(신규), `web/index.html`(3D 링크 한 줄 추가),
  `web/vendor/{three.min.js,three-spritetext.min.js,3d-force-graph.min.js}`(신규, 프로젝트 루트
  `vendor/`와 SHA-256 동일 확인).

## 2026-08-14 (WEB-005)

### M-Web WEB-005: Vercel 배포 — https://mykeydict-web.vercel.app

- **배포**: `web/` 디렉터리를 그대로 Vercel 정적 프로젝트로 배포(`vercel link` + `vercel deploy`).
  서버리스 함수 0개, 빌드 단계 0개 — `web/`의 정적 파일 9개(HTML·JS·vendor)를 그대로 서빙. 새
  프로젝트의 첫 배포라 자동으로 production 별칭(`mykeydict-web.vercel.app`)이 잡혔다(명시적으로
  `--prod`를 준 게 아니라 Vercel의 기본 동작 — 빈 프로젝트의 첫 배포는 곧 production).
- **실 배포 사이트에서 종단 검증**: 이 시점엔 어제부터 이어진 GitHub 비인증 API 한도가 회복돼 있어
  실제로 `roroblack/MyKeyDict` 공개 저장소를 연결 — 진짜 GitHub API 호출(Vercel 엣지 IP, 로컬
  테스트와 무관한 새 한도)로 노트 fetch(부분적으로 다시 한도에 걸림 — 두 번째 fetch에서 secondary
  rate limit도 실측 확인, 정상적인 429 처리 확인), `index.html`→"그래프 보기"→`graph.html`까지
  실제로 이동해 부분 데이터(노드 49개)로도 그래프가 정상 렌더링됨을 확인. 신선한 탭에서: 노드 클릭
  시 정확한 상세 패널, 키워드 모드 토글 정상, 콘솔 에러 0건.
- **정리**: `index.html`의 남아있던 "WEB-003 test harness" 제목/문구를 실제 사용자용으로 정리하고
  재배포(`vercel deploy --prod`로 명시적으로 production에 재반영).
- **README**: "MyKeyDict Web — 누구나 자기 저장소로" 절 추가 — 쓰는 법(자기 저장소 준비 → 연결 →
  필요시 fine-grained PAT 발급 안내, Contents: Read-only로 범위 좁히기 포함) + 구조 설명(`web/`의
  각 JS가 어느 Python 모듈의 포트인지, `graph-2d.js`/`graph-3d.js`는 정적 빌드와 완전히 같은 파일을
  공유한다는 점).
- `web/.gitignore`(Vercel CLI가 `vercel link` 시 자동 생성 — `.vercel`·`.env*` 제외)도 커밋.
- pytest 201 passed(변경 없음, 배포 자체는 Python 테스트 대상 아님).
- **한계**: 지금은 preview/production 구분 없이 매 배포가 그냥 production 별칭을 갱신하는 흐름 —
  브랜치 기반 자동배포(GitHub 연동)는 아직 설정 안 함. 3D용 웹페이지도 아직 없음(WEB-004에서
  2D만 완성).

## 2026-08-14 (WEB-004)

### M-Web WEB-004: build.py의 D3/Three.js 렌더링 코드를 web/과 공유

- **배경**: 계획서(§3.3)는 "기존 D3/Three.js 렌더링 스크립트는 대부분 재사용 가능 — `DATA`를
  fetch 결과로 채우기만 하면 된다"고 전제했다. 실제로는 그 JS가 `scripts/build.py`의 Python
  삼중따옴표 문자열(`HTML_TEMPLATE`/`HTML_3D`, 도합 800줄 가까이) 안에 직접 박혀있어서, 재사용하려면
  그 JS 몸통을 별도 파일로 빼내는 리팩터링이 먼저 필요했다.
- **추출(스크립트 보조, 수작업 복붙 안 함)**: `MODE_2D_SCRIPT`/`MODE_3D_SCRIPT`가 이미 `<!--MODE_2D-->`
  마커로 스플라이스되는 구조였으므로, 이 둘을 미리 합쳐서 `web/graph-2d.js`/`web/graph-3d.js`로
  한 번에 추출했다. Python 스크립트로 정확한 줄 번호를 슬라이스하고, 추출 직후 원본 slice와
  바이트 단위로 동일한지 assert로 검증(수작업 전사 시 생기는 오타 위험 원천 차단).
- **DATA 주입 방식 변경**: 기존엔 Python이 JS 파일 텍스트 안의 `__DATA__`/`__REVIEW_LOG__`를
  문자열 치환했다. 이러면 웹 앱이 같은 파일을 쓰려면 런타임에 똑같은 텍스트 치환을 재구현해야 해서,
  대신 JS 쪽을 `const DATA = window.MKD_DATA;`/`const REVIEW_LOG = window.MKD_REVIEW_LOG;`로 바꿔
  전역 변수를 직접 읽게 했다. Python은 이제 JS 파일을 **그대로**(치환 없이) 읽고, 그 앞에
  `window.MKD_DATA={...};window.MKD_REVIEW_LOG={...};` 한 줄만 덧붙인다 — 웹 앱도 똑같이 이 전역만
  설정하면 되므로 두 갈래가 완전히 같은 파일을 로드한다.
- **실 브라우저에서 발견·수정한 버그**: 처음엔 그 부트스트랩 줄을 `<script>window.MKD_DATA=...;</script>`
  로 자체 `<script>` 태그로 감쌌는데, 이게 `HTML_TEMPLATE`의 **이미 열려있는** `<script>` 안에
  끼워넣어지는 자리라 `<script>` 태그가 중첩됐다 — 브라우저가 첫 `</script>`에서 조기 종료해버려서
  이후의 진짜 그래프 JS 전체가 그냥 HTML 텍스트로 취급되며 "Unexpected token '<'"로 그래프가 완전히
  깨졌다. 정적 검사(pytest)로는 안 잡히고 실제로 열어봐야만 보이는 버그 — `<script>` 태그를 빼고
  순수 JS 구문만 남기도록 수정, 재빌드해 실 브라우저(2D·3D 둘 다, 신선한 탭)에서 콘솔 에러 0건·
  `window.MKD_DATA`/`DATA` 정상 채워짐·키워드 모드·설정 패널 전부 정상 동작 확인. 회귀 테스트
  (`test_render_bootstrap_does_not_nest_script_tags`) 추가.
- **회귀 검증(리팩터링이 기존 정적 빌드를 안 깼는지)**: `git stash`로 리팩터링 전 코드를 복원해
  `dist/graph.html`/`graph-3d.html`을 한 번 빌드하고, 리팩터링 후 코드로 다시 빌드해 두 출력을
  바이트 단위로 diff — 공백 줄 1개(마커 스플라이스 방식 차이로 생긴 인공물, 기능적으로 무해) 외엔
  완전히 동일. 전체 pytest 199개(리팩터링 전과 같은 개수, 문자열 존재 검증 위주라 소스가 파일이든
  인라인 문자열이든 최종 HTML이 같으면 그대로 통과) + 신규 회귀 케이스 2개 = 201 passed.
- **웹 앱 페이지 신설**: `web/graph.html` = 추출한 HTML+CSS 셸(`HTML_TEMPLATE`의 마크업 부분,
  마찬가지로 원본과 바이트 대조 검증) + 저장소 fetch→파싱→그래프 구성 부트스트랩(localStorage의
  `mkd_web_repo`/`mkd_web_token` 사용, WEB-001~003이 이미 만든 함수 재사용) + `window.MKD_DATA`
  설정 후 `graph-2d.js`를 동적으로 로드. `web/index.html`(WEB-001~003 테스트 하니스)에 연결 성공 시
  "그래프 보기" 링크 추가.
- **실 검증**: 이 시점에 GitHub 비인증 API 한도(60/시간)가 아직 회복 안 돼 있어(`api.github.com/rate_limit`
  로 직접 확인), 실 GitHub 재호출 대신 실 볼트 73노트 데이터를 로컬에서 스텁으로 주입하는 임시 테스트
  페이지로 **렌더링 통합 자체**(WEB-004의 진짜 신규 부분)를 검증 — 실제 GitHub fetch 메커니즘은
  WEB-001에서 이미 실측 완료라 다시 부담 안 줌. 신선한 탭에서: 콘솔 에러 0건, 노드 73·연결 263·
  키워드 노드 12·고립 5 정상 표시, 키워드 모드 토글(63개로 전환 후 원복), 설정 패널 열림, 노드
  클릭 시 상세 패널에 정확한 제목("0511 학습 노트: MySQL DBMS 입문") 표시, 군집 오오라 4개 정상
  렌더링까지 확인. 검증에 쓴 임시 파일(`_test_graph_stub.html`, `_verify_graph_reference.json`)은
  삭제.
- vendor 라이브러리(d3.min.js)도 `web/vendor/`에 복사 — js-yaml과 같은 이유(WEB-002 참고)로
  `web/`이 배포 디렉터리 구조와 무관하게 자체 완결적이도록.
- **한계**: 3D(`web/graph-3d.html`에 해당하는 페이지)는 아직 안 만듦 — 2D만 이번 슬라이스에서 완성.
  실 GitHub 저장소로 `web/graph.html`을 열어보는 완전한 end-to-end(가짜 데이터가 아니라 진짜
  fetch)는 rate limit이 풀린 뒤 재확인 필요.
- pytest 201 passed(신규 2케이스).

## 2026-08-14 (WEB-003)

### M-Web WEB-003: build_graph/build_keyword_graph JS 포팅

- `web/build-graph.js` 신설 — `scripts/build.py`의 `build_graph()`(term/alias 키 매핑, 엣지
  중복제거, 방향성 backlinks, degree, 고립 노드, union-find 연결 성분 `component`)와
  `build_keyword_graph()`(`keywords.py`의 `MANAGEMENT_TAGS` 제외, 태그≥2개 노트만 키워드 노드,
  bipartite 엣지)를 JS로 1:1 포팅.
- **검증(계획서 §3.3): 실 볼트 전체(73개 노트)로 Python vs JS 완전 대조** — WEB-002 때는 10개
  샘플이었지만, 그래프 구성은 노트 간 관계(엣지·backlinks·연결 성분)가 핵심이라 일부 샘플로는
  의미 있는 검증이 안 돼 실 볼트 전체로 확장. Python `build.py`로 기준 출력(노드/엣지/고립/연결
  성분/키워드그래프)을 JSON으로 뜨고, 같은 원본 파일 73개를 브라우저 JS 포트(`collect`→`buildGraph`
  →`buildKeywordGraph`)로 전부 돌려 대조:
  - 개수 일치: 노드 73·엣지 263·고립 5·키워드 노드 12·키워드 엣지 68·깨진 링크 0(양쪽 동일).
  - 고립 노드 집합·엣지 집합(263개 전부)·노드 13개 필드(id/tags/tag/week/year/created/reps/ease/
    lapses/due/degree/backlinks/body) 전부 완전 일치.
  - **연결 성분(9개) 그룹핑까지 정확히 일치** — component id 자체는 두 구현에서 부여 순서가 달라
    임의값이라 직접 비교 대신 "어떤 노드끼리 같은 그룹인가"로 비교(정렬된 그룹 목록 대조), union-find
    로직이 실제로 동일한 위상을 만들어내는지 확인.
  - 키워드 그래프(노드 12개 필드·엣지 68개)도 완전 일치.
- `web/index.html`을 WEB-003용으로 갱신 — 파싱된 노트를 그래프로 구성해 통계(노드/엣지/고립/군집
  수/깨진 링크/키워드 노드·엣지)와 노드별 연결 수·군집 번호를 표시. 실제 GitHub 재호출 없이(전날
  rate limit 테스트로 이미 검증됨) `fetchAllNotes`를 로컬 실 데이터로 스텁 교체해 전체 UI 흐름
  (fetch→parse→build→렌더)을 종단 검증, 콘솔 에러 0건.
- 다음: WEB-004(기존 `HTML_TEMPLATE`/`HTML_3D`의 D3/Three.js 렌더링 코드를 이 fetch 기반 `DATA`에
  연결).

## 2026-08-14

### M-Web WEB-002: vault.py frontmatter 파싱 JS 포팅

- `web/vault.js` 신설 — `scripts/vault.py`(`iter_note_paths`의 `_`-prefix 제외 규칙, 정규식
  기반 `split_frontmatter`/`extract_definition`, `days_until_review`)와 `scripts/build.py`의
  `parse_note()`/`collect()`를 JS로 1:1 포팅. YAML 파싱은 `npm pack js-yaml`로 받은 UMD 브라우저
  빌드(`web/vendor/js-yaml.min.js`, MIT, D3/Three.js와 동일한 인라인 벤더 컨벤션 — `web/`이
  자체 완결적이도록 프로젝트 루트 `vendor/`가 아니라 `web/vendor/`에 둠, 배포 시 디렉터리 구조가
  아직 안 정해져서 서로 다른 서빙 루트를 가정하지 않으려는 선택).
- `days_until_review`는 JS Date의 타임존 함정을 피하려고 전부 UTC 기준(`Date.UTC`)으로 계산 —
  Python `datetime.date`가 타임존 없는 순수 달력 날짜인 것과 동일한 의미가 되도록. `Date.UTC`가
  잘못된 날짜(예: 13월)를 자동 정규화(Python은 `ValueError`)하는 차이도 값 재검증으로 막음.
- **검증 방법(계획서 §3.3대로) — Python 출력 vs JS 출력 실 데이터 대조**: 실 볼트 노트 10개(다양한
  태그/링크/복습이력 조합) + `_index.md`(제외 규칙 검증용) 1개를 골라 Python `vault.py`/`build.py`로
  기준 출력을 JSON으로 뜨고, 같은 원본 파일 내용을 브라우저에서 JS 포트로 돌려 필드 단위로 대조:
  - `iter_note_paths` 제외 규칙: 11개 원본 중 10개만 통과(`_index.md` 정확히 제외) — Python·JS 일치.
  - `parse_note` 10개 전부 `term`/`aliases`/`tags`/`links`/`created`/`review`/`year`/`week`/`body`
    필드 완전 일치. `path`만 구분자 차이(Python 기준 스크립트가 Windows에서 돌아 `\`, JS는 GitHub
    API가 항상 쓰는 `/`) — 실제 버그 아님(Python 스크립트가 리눅스에서 돌았어도 `/`였을 것).
  - `days_until_review`: 10개 노트 전부 정확히 일치(0 mismatch), 고정된 오늘 날짜(2026-08-14)로 결정론적 비교.
  - `extract_definition`: 10개 전부 글자 수까지 정확히 일치.
- `web/index.html`을 WEB-002용으로 갱신 — fetch한 원본 파일을 `vault.js`로 파싱해 term/태그/링크
  수/복습 남은 일수/정의 미리보기를 표시(WEB-001의 "파일 목록만 보여주기"에서 발전).
- **아직 없음(솔직히 명시, A-5)**: JS 쪽 자동화 테스트 프레임워크가 아직 없음 — 이번 검증은 브라우저에서
  직접 실행한 1회성 대조였고 회귀 방지용으로 반복 실행되진 않음. 노트 수가 늘면 pytest 같은 자동 회귀
  체계가 필요할 것(다음 슬라이스에서 고려).
- 다음: WEB-003(`build_graph`/`build_keyword_graph`를 JS로 포팅).

## 2026-08-13

### M-Web WEB-001: GitHub 저장소 연결(정적, 서버 없음) — 계획서 [plan_M-Web_20260813_1713.md](plans/plan_M-Web_20260813_1713.md)

- **배경**: 사용자가 "Vercel 배포 가능?"으로 시작해, 대화 중 스코프를 직접 좁혀나감 — 브라우저
  임베딩 불필요(각자 로컬 컴퓨팅 자원으로), 멀티유저 "인증 시스템" 자체가 불필요(공유되는 상태가
  없으므로), 최종적으로 "정적 서버에서 가능한 구성으로" 확정. 결과: 서버 0개, 각자 GitHub PAT를
  자기 브라우저에만 저장해서 자기 저장소를 직접 읽는 구조.
- **신규**: `web/github-client.js`(GitHub REST API 클라이언트 — tree/contents fetch, PAT 선택적,
  base64→UTF-8 디코딩, rate limit 감지), `web/index.html`(WEB-001 테스트 하니스: owner/repo+PAT
  입력 → 연결 → 파일 목록/내용 표시). `.claude/launch.json`에 `web` 개발서버(8421) 추가.
- **실 검증(공개 저장소라 PAT 없이도 가능 — `roroblack/MyKeyDict`가 public임을 먼저 확인)**:
  실 브라우저에서 실제 GitHub API 호출 — tree API로 89개 노트 파일 발견(origin/main이 로컬 HEAD
  보다 17커밋 뒤처져 있어 로컬 73개와 다름, 예상된 차이), 15개 파일 실제 fetch+디코딩 성공(한글
  콘텐츠 글자 수까지 정상 확인). 이후 비인증 요청 한도(60/시간)를 실제로 초과시켜 rate limit 처리
  경로도 실제 GitHub 403 응답으로 검증.
- **실 테스트 중 발견한 것(추측 아님, 콘솔에서 직접 확인)**: GitHub Contents API의 403(rate limit)
  응답에는 CORS 헤더가 없어서, 브라우저가 응답 자체를 읽지 못하고 그냥 "Failed to fetch"(네트워크
  레벨 실패)로 뭉뚱그려버린다 — 정상 응답(2xx)에는 CORS가 있지만 에러 응답엔 없는 케이스. 이 때문에
  동시 요청 다수가 몰릴 때 일부는 깔끔한 403으로, 일부는 원인을 알 수 없는 "Failed to fetch"로
  나타남. `ghFetch()`의 `fetch()` 호출을 try/catch로 감싸 네트워크 레벨 실패에도 "PAT 추가하라"는
  동일한 힌트를 주도록 수정 — 합성 fetch 실패(mock)로 재검증.
- base64↔UTF-8 왕복 변환(한글+이모지 혼합 문자열)도 직접 검증 — 정확히 일치.
- **다음(WEB-002)**: `scripts/vault.py`의 frontmatter 파싱을 JS로 포팅.


### 3D 군집 오오라 (사용자 요청: "3D 환경에서도 줌아웃 일정 이상 되면 오오라 생기게")

- 2D에만 있던 "군집(연결 성분) 오오라" 기능을 3D에도 추가(Codex CLI 구현, 필요한 vendor API를
  Claude가 먼저 실측 확인 후 브리핑: `Graph.scene()`/`camera()`/`renderer()`/`onEngineTick()`,
  `THREE.Raycaster`/`SphereGeometry`/`MeshBasicMaterial` 전부 vendor 번들에 실제 존재 확인—
  `vendor/three.min.js`는 애드온이 없어 convex hull 대신 구(sphere)로 근사).
  `onEngineStopOnce()`(레이아웃 안정화 시점, 기존 `applyZoomOutCap`과 같은 훅)에서 성분 크기 2
  이상인 군집마다 반투명 구 메시 생성 → `Graph.scene()`에 추가.
- **표시 조건**: 카메라~그래프 centroid 거리가 레이아웃 평균 반경의 3배를 넘으면 표시(줌아웃 상태),
  가까우면 숨김 — `Graph.controls()`의 실제 공개 `"change"` 이벤트(OrbitControls 표준, vendor
  번들에서 `dispatchEvent({type:"change"})` 패턴으로 확인됨)로 카메라 이동마다 재판정.
- **클릭**: `Graph.onNodeClick`은 그래프 노드 전용이라 커스텀 메시엔 안 걸림 — `THREE.Raycaster`로
  직접 구현(`Graph.renderer().domElement`에 클릭 리스너, NDC 변환 후 raycasting). 맞으면 군집
  bounding sphere 기준으로 카메라 이동(`fitCluster3D`) + 특징 패널(주요 태그·날짜범위·노트목록,
  `showClusterInfo3D`) 표시. 키워드 모드 전환 시 숨김.
- **Claude가 실 브라우저에서 발견·수정한 버그**: 이 vendor 버전의 `THREE.Raycaster.intersectObjects()`
  는 `mesh.visible`을 확인하지 않는다(실측 확인 — 숨긴 오오라도 그대로 클릭에 잡힘, 심지어 카메라와
  더 가까운 숨긴 오오라가 의도한 보이는 오오라보다 먼저 hit되는 경우까지 있었음). `visibleAuras=
  clusterAuras.filter(m=>m.visible)`로 걸러서 넘기도록 수정 — 이게 없으면 줌인해서 오오라가 안
  보이는 상태에서도 클릭이 뚫고 들어가는 문제가 있었다.
- **검증 방법**: 이 세션 브라우저 프리뷰가 requestAnimationFrame을 안 돌려 3D 물리 시뮬레이션이
  실제로 안정화되지 않으므로(`onEngineStopOnce`가 자연 발화 안 함), 노드에 결정론적 합성 좌표를
  직접 대입한 뒤 `createClusterAuras()`/`updateClusterAuraVisibility()`/`onClusterAuraClick()`를
  직접 호출해 실제 THREE 오브젝트·raycasting 결과를 실측했다(애니메이션·카메라 전환 자체는 여전히
  검증 불가, 로직의 정확성만 확인). 확인된 것: 군집 4개(55·8·3·2명) 정상 생성해 `Graph.scene()`에
  실제 등록됨, 카메라 거리에 따라 표시/숨김이 정확히 토글됨, raycasting이 (수정 후) 의도한 군집을
  정확히 특정함, 키워드 모드 전환 시 숨김, 존재하지 않는 곳 클릭해도 예외 없음.
- pytest 199 passed(신규 2케이스: API 패턴+visible 필터 회귀).
- **한계(A-5)**: 실제 카메라 애니메이션·화면상 오오라 렌더링은 실 사용자 브라우저 재확인 필요
  (기존 3D 관련 항목들과 동일한 제약).


### 그래프 3종 개선 — 연결 노드 거리, 군집 오오라, 시작 화면 (사용자 실사용 피드백)

- **연결된 노드 사이 거리(라벨 겹침 재수정)**: 어제(2026-08-12)의 "노드 간격" 수정이 실제로는
  전역 반발력(charge)만 키워서 연결 *안 된* 노드 사이만 멀어지고, 정작 사용자가 지적한 "연결된
  노드끼리 라벨이 겹쳐 안 보이는" 문제는 그대로였음(사용자가 정확히 지적). `d3.forceLink`의
  `distance`를 고정값(130) 대신 두 노드의 "반지름+라벨 길이" 함수(`labelSpan`)로 바꿔 라벨이 긴
  노드끼리 연결되면 자동으로 더 멀리 배치되게 함. 실 브라우저에서 fresh 시뮬레이션 400틱으로
  old(130 고정) vs new(라벨 기반) 비교: 연결된 263쌍 중 라벨 겹침 3쌍 → 0쌍.
- **노드 군집(연결 성분) 오오라 + 클릭 확대**(사용자 요청: "군집 전체가 화면에 들어오면 클릭해서
  그 군집만 확대해서 보고 특징도 보고 싶다"): `build_graph()`에 union-find로 `component` id 부여.
  2D에 성분 크기 2 이상인 군집마다 연한 색 오오라(3개 이상은 convex hull, 2개는 캡슐 모양)를
  노드 뒤에 그림. 오오라 클릭 시: 현재 줌 상태에서 그 군집이 이미 화면 안에 다 들어와 있으면
  `fitCluster()`로 그 군집만 확대, 항상 상세 패널에 "특징"(주요 태그 top5, 날짜 범위, 노트 목록)을
  표시. 키워드 모드로 전환하면 오오라는 숨김(군집은 노트 그래프 개념).
- **시작 화면 옵션**(사용자 요청: "전체보기든 최근 작업 노드든 설정에서 고를 수 있게"): 사이드바에
  `<select>` 추가 — "전체보기"(기존 fitToView) / "최근 작업 노드"(note.created 최댓값 노드를 확대).
  `localStorage`에 저장해 다음 방문에도 유지. 2D는 `sim.on("end.initial", ...)`(자기 자신을
  해제하는 namespaced 리스너 — 드래그로 재가열될 때 사용자가 옮긴 화면을 되돌리지 않기 위함), 3D는
  기존 `onEngineStop` 콜백에 합쳐서(`onEngineStopOnce`) 첫 안정화 시점에 한 번만 적용.
- **실 브라우저 검증**: 라벨 겹침 재측정(위), 군집 오오라 4개 생성 확인·큰 군집(55개)/작은 군집(2개)
  각각 클릭해 특징 패널 정상 표시 확인, `fitToView()` 후 군집 클릭 시 실제로 그 군집만 확대되는 것
  확인(scale 0.055→0.123), 시작화면 select 값 변경 시 즉시 반영 확인(전체보기 ↔ 최근 노드),
  키워드 모드 토글 시 오오라 숨김/복원 확인, 콘솔 에러 0건.
- pytest 195 passed(신규 5케이스: 라벨 기반 거리 1, 군집 오오라 1, 시작화면 옵션 1, component id
  1, 기존 onEngineStop 테스트 갱신 1).
- **한계**: 군집 "이미 화면에 들어와 있는지" 판정은 현재 줌 변환의 사각형 바운딩 체크라 회전/스큐
  없는 2D 팬·줌에만 맞음(원래 이 그래프가 회전을 안 쓰므로 문제 없음). `svg.transition()` 기반
  애니메이션은 이 세션 브라우저 프리뷰가 requestAnimationFrame을 안 돌려서 검증 불가 — 즉시 적용
  (`svg.call`, 애니메이션 없음)으로 바꿔 기존 "전체보기" 버튼과 동일한 패턴으로 통일했다.

### 군집 간격 옵션 + "설정" 패널 신설 + 브랜드 바 레이아웃 버그 수정 (사용자 실사용 피드백, 후속)

- **군집 간격이 더 멀어짐(사용자 지적)**: 위 "그래프 3종 개선"의 `labelSpan` 기반 링크 거리
  수정이 연결 쌍 거리를 실질적으로 키워, 기존 `charge=-520`과 합쳐지며 전체 레이아웃 스케일이
  커졌고 그 부작용으로 서로 다른 군집(연결 안 된 성분) 사이 거리도 함께 멀어졌다. 실측(fresh
  시뮬레이션 400틱, 73노드/263엣지): charge -250→군집간 최소거리 294px, -350→673px,
  -520(기존)→745px, -700→1042px — 라벨 겹침에는 영향 없음(모든 값에서 연결쌍 겹침 0/263).
  기본값을 -520→-350으로 낮추고 "군집 간격"(좁게/보통/넓게) 옵션을 신설해 사용자가 직접 조절
  가능하게 함. 2D는 `sim.force("charge",...)`+재시작, 3D는 `Graph.d3Force("charge")`+
  `Graph.d3ReheatSimulation()`(둘 다 vendor 번들에 실제 존재 확인).
- **고립 노드 발견성**(사용자 질문: "군집에 속하지도 않는 노드가 생기면 어떻게 볼 수 있게 할
  거야?"): 노드 원에 점선 테두리(`stroke-dasharray`)로 시각 구분 추가 + 클릭해서 바로 찾아갈 수
  있는 목록을 설정 패널에 추가(`degree===0`인 노드, 이름순, 클릭→`goNode`로 포커스 이동).
- **"빈도" 패널에 평범한 리스트를 넣으려던 첫 시도는 사용자가 반려**: "빈도 시각화를 저렇게
  잡으면 어떻게 해? 워드클라우드 형태가 맞지 않아?"라는 지적에 따라 되돌리고, "ui/ux는 코덱스
  CLI가 만들게 하고 교차검증하라"는 지시대로 Codex CLI에 위임(실측 로직·프리셋 값은 그대로
  두고 배치·디자인만 재설계하도록 브리핑).
- **브랜드 바 레이아웃 버그**(사용자가 스크린샷과 함께 보고: "◈ Keyword Vault빈도키워드 중심복습
  전체보기3D ↗"처럼 버튼 텍스트가 다 붙어 찌그러짐): 원인은 `.freq-toggle{float:right}` — 버튼이
  5개(빈도/키워드 중심/복습/전체보기/⚙설정)로 늘면서 좁은 사이드바(330px)에서 float 레이아웃이
  깨짐. Codex가 `display:flex;flex-wrap:wrap`으로 교체.
- **"설정" 패널 신설**: 기존 `.legend`에 어색하게 끼워져 있던 시작화면·군집간격 select를 기존
  빈도/복습 오버레이와 동일한 패턴(`#settingsOverlay`, ESC·바깥클릭 닫기)의 새 패널로 이동, 고립
  노드 목록도 여기 포함.
- **실 브라우저 검증**(Claude, Codex 작업 이어받아): 브랜드 바 버튼 6개 겹침 0건·화면 밖 벗어남
  0건(2D·3D 둘 다), 설정 패널 열기/ESC/바깥클릭 닫기 정상, 고립 노드 5개 목록 정상 표시·클릭 시
  패널 닫히고 해당 노드 상세 정상 표시, 시작화면·군집간격 select가 새 위치에서도 정상 동작
  (군집간격 "넓게" 선택 시 실제 charge -520 적용 확인), 콘솔 에러 0건.
- pytest 198 passed(신규: 군집간격 옵션 1, 설정패널+고립노드발견 1, 브랜드바 flex 레이아웃 1).

## 2026-08-12

### 그래프 시인성 개선 — 노드 간격·라벨 축약 (사용자 실사용 피드백)

- 사용자 피드백: "노드들이 너무 따닥따닥 붙어있어서 시인성이 떨어진다", "키워드 글자가 너무 길다"
  (relink 재보정으로 엣지가 38→263개로 늘면서 기존 레이아웃 파라미터로는 더 촘촘해짐).
- 2D(`build.py` d3-force): `charge` -300→-520, `link.distance` 95→130/`strength` .55→.4,
  `collide` 반지름 `11+deg*2.2`→`26+deg*2.4`. 라벨은 14자+"…"로 축약하고 전체 제목은 SVG
  네이티브 `<title>`(hover 툴팁)로 유지 — 클릭 시 열리는 상세 패널도 여전히 전체 제목 표시.
- 3D(`SpriteText`)도 동일하게 14자 축약 적용(2D와 동일한 문제였음, 사용자는 2D 기준으로 지적).
- 실 브라우저에서 실측 검증(d3 시뮬레이션을 400틱 강제 실행해 rAF 의존 없이 최종 배치 확보):
  기존 파라미터+전체 라벨 = 라벨 겹침 45쌍/2628쌍, 신규 파라미터+축약 라벨 = 4쌍 — 약 11배 감소.
  원 자체 겹침(`forceCollide`)은 0. 클릭 시 상세 패널에 전체 제목 정상 표시 확인.
- pytest 184 passed(레이아웃/라벨 변경은 기존 스냅샷성 테스트 없음 — 이번엔 라벨/힘 파라미터
  자체를 단정하는 테스트를 추가하지 않음, 실측 검증으로 대체).

### SVG viewBox 음수 방어 (`dist/graph.html`)

- `scripts/build.py`의 `const W = window.innerWidth - 330`이 사이드바 폭(330px)보다 좁은 화면에서 음수/0이
  되어 `<svg viewBox>`가 깨지는 문제(TODO.md에 헤드리스 프리뷰 `innerWidth=0`으로 기록돼 있던 항목).
  `Math.max(200, window.innerWidth - 330)` / `Math.max(200, window.innerHeight)`로 clamp.
- 실 브라우저(dev server `http://localhost:8420`, 뷰포트 300x600 → `window.innerWidth=330`, 정확히 clamp가
  없으면 W=0이 되는 경계값)에서 재현·확인: `#graph`의 `viewBox` 속성이 `"0,0,200,660"`으로 정상 clamp됨.
- 회귀 테스트 `test_2d_svg_viewbox_clamps_against_negative_width` 추가. pytest 184 passed. `dist/` 재빌드
  (73노드/263엣지, relink 재보정 결과 반영).

### relink threshold recalibration and threshold separation

- Added `RELINK_SIM_THRESHOLD = 0.63` to `scripts/relink.py` and injected `sim_threshold` into `plan_relink()` and `do_relink()`. `enrich.LINK_SIM_THRESHOLD = 0.70` remains unchanged for import_deonlv batch topic linking.
- KURE-v1 measurements on 2,628 cross-topic/no-topic pairs from the 73-note vault: 0.70 produced 38 edges and resolved 0 isolated notes (20 remained); 0.64 produced 141 edges and resolved 13 (7 remained); 0.63 produced 173 edges and resolved 15 (5 remained). At 0.62, 34 more edges appeared but no additional isolated note was resolved, establishing 0.63 as the knee. The remaining 5 are intentionally isolated because no close matching topics exist in the vault.
- Codex's sandboxed environment could not download KURE-v1 (`WinError 10013`, network policy), so it implemented the code/tests/docs but could not apply the change to the real vault or verify the isolated-count drop itself.
- Claude then ran the verification directly (model access available in this session): `python scripts/relink.py --dry-run` matched the predicted edge set exactly, `python scripts/relink.py --no-commit` applied it (51 note files updated, symmetric `## 관련 (자동)` wikilinks via the existing marker mechanism), and `python scripts/build.py` rebuilt the graph confirming **73 nodes / 263 edges, isolated 20 → 5** — the exact predicted result. The 5 remaining isolated notes (Function Calling·Tool·ReAct 에이전트 루프, NAVER 뉴스 카테고리 분류, Vector DB·RAG·LangChain, 번역 모델 구조, 트랜스포머) match the predicted list precisely.
- pytest: 183 passed after the change.

### 문서 갱신 누락 점검 (R0-2 감사) — 사용자 요청

사용자가 "버그 리포트도 잘 하고 있지? 문서화 안되거나 갱신 누락된 문서들 잇나 체크"로 요청해
전체 문서 체계를 점검했다.

**버그 리포트 자체는 문제없음**: 이 세션에서 발견한 실버그(YAML 인젝션·write_rollups mkdir 누락·
should_skip 백업파일·THREE.Timer·2D/3D 줌·폴더 제외·write_inbox 기본인자·TRASH_DIR 전역참조·
`Number(null)` 강제형변환·journal ROOT 전역참조 등 10여 건)는 전부 HISTORY.md에 발견 경위·근본원인·
수정·회귀테스트까지 일관되게 기록돼 있었다.

**실제로 발견한 갱신 누락 2건**:
1. **`docs/todo_list/implementation_todo.md`(R0-2 상세 트래커)에 최근 기능 5개가 통째로 빠져
   있었다** — 복습 히트맵, 3D 전체보기 버튼, relink, 그래프 쿼리 검색, journal 캡처. `HISTORY.md`·
   `TODO.md`는 매번 갱신했지만 세 문서를 **세트로** 갱신해야 하는 R0-2를 실제로는 어겼다(Progress
   Log가 "M-Harvest 실행+HARV-003"에서 바로 "Review"로 건너뜀). Milestone Map·Current Focus·
   Progress Log 5건을 실제 커밋 해시·pytest 카운트와 대조해 소급 추가했다.
2. **`docs/init_plans/integration_overview.md` §6 마일스톤 표가 2026-06-30 최초 계획 이후 한 번도
   안 바뀌어서, M1~M4·M-Import·M-Import-AI·M-Harvest가 전부 실제로는 완료됐는데도 여전히 `TODO`로
   찍혀 있었다.** 이 프로젝트의 "원래 계획"을 보여주는 마스터 문서가 실제 진행 상황과 정면으로
   모순되고 있었던 것 — implementation_todo.md 기준으로 전부 바로잡고, 앞으로는 상태의 권위 있는
   출처가 implementation_todo.md임을 문서 안에 명시했다(재발 방지).

**부수적으로 고친 작은 것들**: README.md `## 명령` 빠른 참조 블록에 `harvest`/`harvest-apply`/
`journal`/`journal-harvest`가 아예 없었음(각 기능 섹션엔 있었지만 맨 위 요약엔 누락) — 추가.
`TODO.md` 헤더의 `Last updated`가 2026-08-11로 멈춰 있었고, "지금 할 일" 첫 항목이 "M-Harvest 착수
여부 결정 대기"처럼 이미 한참 지난 시점의 문구 그대로 남아 있었음 — 현재 상태로 재작성.

**의도적으로 안 고친 것**: `docs/plans/plan_M-Harvest_20260811_1140.md` 등 `docs/plans/`의 날짜가
박힌 계획서들은 "그 시점에 무엇을 결정했는지"를 보여주는 시점 스냅샷이라(git 커밋 메시지처럼)
이후 상황이 바뀌었다고 소급 수정하지 않았다 — 현재 상태는 항상 implementation_todo.md를 본다는
원칙과 일치.

폴백/하드코딩: 없음(문서만). 코드 변경 없어 pytest는 그대로 182 passed.

### 데일리 노트 캡처 — M-Harvest 인박스 연동

매일 떠오른 짧은 메모도 커밋 로그와 같은 검토→승격 흐름에 태울 필요가 있어
`.journal/YYYY-MM-DD.md`와 `scripts/journal.py`를 추가했다. 새 불릿은 `journal` 소스 후보로
변환한 뒤 기존 `write_inbox()`와 `regen_inbox_md()`를 재사용해 `notes/_inbox/`와 `INBOX.md`에
함께 스테이징한다. 이미 처리한 줄은 별도 상태 체계를 만들지 않고 `.harvest/state.json`의
`journal` 날짜별 불릿 개수 워터마크를 재사용해 재실행 시 새 줄만 잡도록 했다.

합성 데이터 테스트와 전체 pytest를 통과시켰고, 오늘 저널에 명백한 테스트용 불릿 2개를 넣어
dry-run에서 2개를 확인한 뒤 `--no-commit` 실제 실행으로 인박스 파일과 `INBOX.md` 반영을
확인했다. 검증 후 테스트용 `.journal/` 파일, 인박스 후보, `INBOX.md` 변경, 저널 워터마크를
모두 원상복구해 테스트 흔적을 남기지 않았다.

**검토 중(직접 `pytest tests/` 실행) 발견·수정한 실버그 1건**: `harvest_journals()`가 커밋용
상대경로를 계산할 때(`p.relative_to(ROOT)`) `journal.py` 자신의 모듈 전역 `ROOT`(항상 실 프로젝트
루트)를 참조했다 — `inbox_dir`/`inbox_md`/`state_file`은 전부 함수 인자로 격리 가능하게 잘
설계했는데, 이 계산에서만 빠졌다. `do_commit=False`로 호출해도 이 줄은 `commit()` 호출 전에
무조건 실행되기 때문에, 합성 테스트(`tmp_path` 기반 경로)가 이 경로를 타면 `ValueError`로
바로 죽었다(`tests/test_journal.py` 2케이스가 실패로 이를 잡아냄). 실제 CLI 사용(기본 인자,
전부 진짜 ROOT 아래)에서는 안 드러나는 버그라 Codex의 실데이터 검증에서는 걸리지 않았다 —
합성 단위 테스트와 실데이터 검증이 서로 다른 종류의 버그를 잡아낸 사례다. `root=ROOT` 매개변수를
추가해 `.relative_to()`와 `commit(..., root=root, ...)` 양쪽에 일관되게 쓰도록 고치고, 실패하던
테스트 2개에 `root=tmp_path`를 넘기게 수정. 고친 뒤 다시 실 볼트에 같은 방식(테스트용 불릿 →
dry-run → `--no-commit` 실행 → 실제 인박스/INBOX.md 반영 확인 → 전부 원상복구)으로 재검증했다.
pytest **182 passed**(176+6).

### 그래프 검색창 쿼리 문법 — 태그와 복습·연결 지표를 한 번에 필터링

`dist/graph.html`과 `dist/graph-3d.html`의 검색창에 공백 기준 암묵적 AND 쿼리를 추가했다(Codex CLI에
구현 위임). `tag:값`은 1차 태그 또는 전체 태그 배열을 검사하고, `due`/`ease`/`lapses`/`reps`/`degree`는
`>`, `<`, `>=`, `<=` 비교식을 지원한다. 예를 들어 `tag:ml ease<2`처럼 입력하면 두 조건을 모두 만족하는
노드만 남으며, 숫자가 잘못된 조건은 입력 중 화면이 갑자기 비지 않도록 조용히 무시한다. 기존 일반
문자열의 term 부분 일치와 사이드바 태그 칩 필터는 그대로 유지했다.

**검토 중 발견·수정한 실버그 1건**: 숫자 비교 파서가 `actual=Number(n[field])`부터 계산한 뒤
`Number.isFinite(actual)`로 "값이 없으면 필터링 안 함"을 보장하려 했는데, JS에서 `Number(null)`은
`0`이지 `NaN`이 아니라서(`Number.isFinite(0)===true`) 이 가드를 그냥 통과해버렸다. `due`는
`V.days_until_review()`가 복습 이력이 없는 노드에 대해 `None`(→ JSON `null`)을 그대로 돌려주는
필드라 실제로 null이 될 수 있다 — 고쳐지지 않았다면 복습 이력이 없는 노드가 `due<5`·`due<=0` 같은
조건에 "연체 0일"처럼 잘못 걸릴 뻔했다. `Number()` 변환 전에 `raw===null||raw===undefined`를 먼저
걸러내도록 2D·3D 양쪽 다 고치고 회귀 테스트로 잠갔다(지금 실 볼트 73노트는 전부 review가 있어 이
버그가 실제로 드러나진 않았지만, 코드 자체는 명백히 틀렸었다).

새로 만든 `dist/` 서빙용 개발서버(`.claude/launch.json`, `http://localhost:8420`)로 실제 브라우저
JS 상태를 직접 확인(H-1) — `tag:llm`(기대 2개/실제 2개), `due<-30`(기대 48개/실제 48개), 두 조건
AND 결합(기대 2개/실제 2개), 일반 문자열 하위호환("attention" 검색 정상)까지 2D·3D 양쪽에서 실제
필터링 결과가 기댓값과 정확히 일치함을 확인. 이전 세션에서 3D 줌 수정을 검증 못 했던 이유(Browser
패널이 화면에 실제로 표시 안 됨, `requestAnimationFrame`·애니메이션 카메라 이동 불가)는 이번에도
그대로 재현됨을 재확인(dev server로도 해결 안 됨 — 서빙 방식 문제가 아니라 패널 표시 여부 문제임이
한 번 더 실증됨) — 하지만 이번 기능은 애니메이션/렌더링에 의존하지 않는 순수 DOM/데이터 필터링이라
정상적으로 검증 가능했다. pytest **176 passed**(174+1 Codex+1 리뷰 중 추가).

### 복습 우선순위 큐 — 마감일과 중요도를 함께 반영

기존 `review.py` 복습 큐가 연체일수(`due_in`)만으로 정렬되어, 중요하지만 조금 밀린 카드가
많이 밀렸지만 덜 중요한 카드보다 뒤로 가는 문제가 있었다. 이를 보완하기 위해 노트
frontmatter에 선택적으로 `priority` 정수 필드를 허용하고, 값이 없으면 0으로 취급하도록
하위호환을 유지했다. 정렬 키는 `due_in - priority`로 두어 priority 1점이 가상 연체 1일처럼
작동하며, priority는 이미 큐에 들어온 카드의 순서만 바꾼다. 따라서 마감 전 카드는 priority가
높아도 기존 `due_in <= 0` 필터를 통과하지 못한다. `--list`에서는 priority가 양수인 경우에만
`· Pn`을 표시해 평소 화면을 지저분하게 만들지 않는다. `notegen.py`/`new.py` 템플릿,
`vault.py`, `build.py`, 실제 노트 데이터는 변경하지 않았다.

priority 기본값·우선순위 역전·미마감 카드 제외를 `tests/test_review.py`에 합성 데이터로 추가했다.
전체 테스트는 저장소 내부 basetemp에서 **174 passed**(기존 171 + 신규 3)였다. 사용자가
요청한 기본 `python -m pytest tests/ -q`도 실행했으나, 코드 실패가 아닌 기존 Windows 임시
디렉터리(`C:\Users\playdata2\AppData\Local\Temp\pytest-of-playdata2`) 접근 거부로
87 passed/87 setup errors가 발생했다. 동일 테스트를 저장소 내부 basetemp로 재실행해 전부
통과시켜 검증을 완료했다.

실 볼트에 `python scripts/review.py --list`를 실행해 73개 카드가 기존처럼 연체일순으로
출력되는 것을 확인했다. 실제 노트에는 `priority` 필드가 0개라 표시도 없었고, 노트 파일과
frontmatter는 수정되지 않았다. 폴백이나 하드코딩은 없었다.

### 볼트 전체 재연결(relink) — Codex CLI에 구현 위임, 실데이터 dry-run 검증
- 전날 진행 현황 정리 아티팩트에서 제안했던 다음 아이디어 중 "볼트 전체 재연결" 설계를 사용자가
  요청해 상세히 작성해뒀었다(실측: 볼트 73노트 중 34개 완전 고립 — topic 기반 링크는 배치 단위로만
  작동하고, 배치 간 임베딩 연결(`ai_links`)은 실제 65노트에 한 번도 적용된 적이 없었고, M-Harvest
  승격 노트는 링크가 항상 빈 배열로 태어난다는 게 원인). 사용자가 "다음 작업 코덱스 시켜서 ㄱ"로
  구현을 지시 — 이미 승인된 설계를 그대로 **OpenAI Codex CLI**(`codex exec -s workspace-write`,
  이번엔 읽기전용이 아니라 실제 코드 작성 권한)에 위임했다.
- **Codex가 구현한 것**: `scripts/relink.py` 신규 — `plan_relink`/`do_relink` 분리(파일 I/O 없는
  판단과 실제 쓰기를 나눈 이 프로젝트의 표준 패턴), `enrich.EmbedProvider`(KURE-v1) 재사용,
  `enrich.LINK_SIM_THRESHOLD`(0.7, IMPAI-002에서 실측한 값 — `import_deonlv.py`에 있던 상수를
  `enrich.py`로 옮겨 relink.py와 공유하도록 리팩터), topic 같으면 스킵·기존 수동 링크 존중·대칭
  쓰기·`<!-- relink:start/end -->` 마커로 안전하게 찾아 교체(제목 문자열 매칭 아님, idempotent),
  frontmatter는 안 건드림 — 설계서에 적어둔 대로 정확히 구현됐다. `scripts/vault.py`에
  `extract_definition()` 공용 헬퍼 신설(harvest.py의 기존 `_extract_definition`을 별칭으로 남겨
  하위호환 유지). 단위 테스트 4케이스(`tests/test_relink.py`, 가짜 provider로 결정적 검증).
  Makefile `relink` 타깃 + README `## 재연결` 절 + 커밋 컨벤션 표.
- **검토 중 내가 고친 것 1건**: `LINK_SIM_THRESHOLD`를 `enrich.py`로 옮기면서, 그 값의 실측 근거를
  설명하던 상세 주석(0.71 이상 20쌍 육안검증 vs 0.60~0.61대 억지매칭 61쌍 등, IMPAI-002의 실제
  증거)이 옛 위치(`import_deonlv.py`)에 고아로 남고 새 위치(`enrich.py`)엔 한 줄짜리 요약만 있었다
  — 근거 있는 임계값이라는 게 이 프로젝트에서 중요한 부분이라(A-2/A-4), 상세 주석을 실제 상수가
  있는 `enrich.py`로 옮기고 `import_deonlv.py`엔 옮겼다는 안내만 남겼다.
- **검토 중 못 고친 것**: Codex의 sandbox 프로세스가 `.pytest-tmp/`·`.pytest-tmp-relink/`·
  `.pytest-tmp-relink2/`·`.pytest-tmp2/` 4개 빈 스크래치 디렉터리를 프로젝트 루트에 남겼는데,
  `rm -rf`·PowerShell `Remove-Item -Force`·`takeown`·`icacls`·`cmd /c rd` 전부 "액세스가 거부됨"으로
  실패했다 — 일반 사용자 권한으로는 못 지우는 상태(sandbox가 제한된 토큰으로 만든 것으로 추정).
  깃에는 안 잡히지만(추적 안 됨, 커밋될 위험 없음) 실제로 지워지진 않았다는 걸 숨기지 않는다.
- **실데이터 검증(H-1)**: `python scripts/relink.py --dry-run`을 실제 볼트에 실행 — **노트 73개,
  새 연결 25쌍, 변경 27개**. 결과 예시를 육안 확인하니 전부 의미 있는 짝이었다(예: "Pandas 이상값
  탐지" ↔ "Matplotlib·Seaborn 시각화" ↔ "5주차 회고", "파이썬 머신러닝: model.fit()" ↔ "결정트리
  분석" ↔ "AI 모델 검증" 등 — 같은 학습 주간·같은 개념을 다루는 글끼리 정확히 묶였다).
- **정직하게 남긴 결과(A-5)**: 이 기능을 제안할 때 예로 들었던 정확히 그 쌍("LLM 개념과 API"
  ↔ "Vector DB·RAG·LangChain")은 **이번에도 연결되지 않았다** — 직접 계산해보니 실제 유사도가
  0.533으로 임계값(0.7)에 한참 못 미쳤다. 둘 다 topic 필드가 없어 topic-skip 때문도 아니고, 코드
  버그도 아니다 — "트랜스포머/BERT 파인튜닝 기초"와 "RAG로 벡터DB 검색을 LLM에 붙이는 아키텍처"가
  실제로는 임베딩 관점에서 그 정도로 가깝지 않다는, 정밀도 우선 설계의 정직한 결과다. 예로 들었던
  쌍 하나가 안 풀렸다고 기능이 잘못된 게 아니라 — 볼트 전체로 보면 25쌍이 새로 이어지는 실질적
  개선이 있었다는 걸 균형 있게 남긴다.
- pytest **171 passed**(167+4). `--dry-run`만 실행했고 실제 반영(비-dry-run)은 안 함 — 여러 실제
  노트 파일을 한꺼번에 바꾸는 작업이라 사용자 확인 후 진행. 코드는 아직 커밋 전(리뷰 중 수정한 게
  있어 검증 끝난 뒤 한 번에 커밋 예정). 폴백/하드코딩: 없음.

## 2026-08-11

### 3D "전체보기" 복귀 버튼 + 줌아웃 상한 — 검증 미완료로 남긴 사례
- 사용자 실사용 보고: "3D에서 화면축소 너무 과하게 되고 노드 아무것도 안 보이는 화면밖까지 나가짐,
  시점 되돌리는 버튼 필요". 2D엔 이미 있던 "전체보기" 버튼(2026-08-11 앞선 실버그 수정)을 3D에도
  추가하고, 근본 원인(3d-force-graph 기본 컨트롤이 줌아웃 상한이 없음)도 같이 손봤다.
- **"전체보기" 버튼**: `Graph.zoomToFit(1000, 60)` — vendor 번들에 실제 공개된 API로 확인
  (`zoomToFit:function(e,t,n)`가 실제 바운딩박스로 카메라를 맞춘다, 추측 아님).
- **줌아웃 상한**: 처음엔 "그래프 생성 직후 동기 계산"으로 시도했으나(초기 추정), 브라우저에서
  직접 열어 확인하는 과정에서 **세 번 다른 방식(동기 실행·requestAnimationFrame·
  setTimeout)을 실측해봤지만 전부 반영이 안 되는 것처럼 보였다** — 원인을 추적하다 이 세션의
  브라우저 프리뷰 도구 자체가 **이 파일을 열 때 화면을 실제로 합성(compositing)하지 않는 상태**
  (스크린샷 자체가 "페이지가 프레임을 합성하지 않음"으로 매번 실패)라는 걸 발견했다 — 그 결과
  `requestAnimationFrame`이 전혀 안 불리고, 애니메이션 카메라 이동(zoomToFit 포함)도 전혀
  안 먹혀서, **duration=0의 zoomToFit도, 임계값 조정을 통한 maxDistance 설정도 이 세션에서는
  끝까지 직접 확인하지 못했다.**
- **정직하게 남긴 최종 상태(A-5)**: `onEngineStop`(물리 레이아웃이 완전히 정착된 뒤 정확히 한 번
  불리는, vendor 번들에 실제 존재하는 콜백 — `onEngineStop:{default:function()...}`로 확인)에
  줌아웃 상한 계산을 걸었다. 이게 이 라이브러리를 쓸 때 정석적으로 맞는 훅이라고 판단했지만,
  **실제 사용자 브라우저(포그라운드에서 정상적으로 프레임을 그리는 상태)에서 재확인이 필요하다**
  — 이 세션은 "코드가 vendor의 실제 API로만 구성돼 있고 논리적으로 맞다"까지만 확인했지, "실제로
  작동한다"는 확인하지 못했다. "전체보기" 버튼 쪽도 같은 이유로 클릭 시 실제 카메라 이동은
  미확인 — 다만 버튼 자체의 존재·onclick 연결·zoomToFit 호출 코드는 소스 레벨로 확인됨.
- 단위 테스트 2케이스 추가(버튼 존재+API 실존 확인, onEngineStop 등록 패턴+API 실존 확인) —
  전부 소스 문자열 검증이라 "동작한다"가 아니라 "올바른 코드가 있다"까지만 보장한다는 한계를
  테스트 docstring에도 남겼다. pytest **167 passed**(165+2).
- 폴백/하드코딩: 없음. **다음 세션에서 실제 브라우저로 재확인 필요** — 특히 줌아웃 후 "전체보기"
  클릭이 실제로 카메라를 되돌리는지, 스크롤 줌아웃이 실제로 상한에서 멈추는지 둘 다.

### 복습 히트맵 + 골칫거리 노트 — Anki에서 가져온 아이디어 구현
- M-Harvest를 5/6에서 멈춘 직후, 진행 현황 정리 아티팩트에서 제안했던 "다음 아이디어" 중 사용자가
  "히트맵 아이디어부터 구현해줘"로 지목해 착수. Anki의 달력 히트맵 + leech(계속 틀리는 카드 자동
  표시) 기능을 이 프로젝트 데이터로 옮겼다.
- **진짜 히트맵을 그리려면 이력이 필요하다는 걸 구현 중 재확인**: frontmatter의 `review.review.last`는
  가장 최근 복습 한 점만 남기고 그 전 기록은 덮어써 사라진다 — "언제 얼마나 복습했는지" 누적 그림은
  이 필드만으로는 원리적으로 불가능했다. `.review_log.jsonl`(루트, append-only)을 신설해 `review.py`가
  매 복습마다 `{date, term, path, quality}` 한 줄을 남기도록 했다. **이 로그가 생기기 이전의 복습
  기록은 소급 복원할 수 없다**는 걸 README/코드 주석에 명시했다(A-4) — 과거를 지어내지 않는다.
- **leech(골칫거리) 카운터도 새로 추가해야 했다**: SM-2 원 알고리즘은 실패(q<3)해도 `ease`를 안
  건드리는 분기라(reps/interval만 리셋), 기존 필드만으로는 "얼마나 자주 틀렸는지"를 알 방법이
  없었다. `review.lapses`를 신설(q<3일 때만 +1, 성공해도 절대 안 줄어듦, Anki의 leech 카운터와
  동일한 의미)했다.
- `build.py` 사이드바에 **복습** 패널 추가(2D·3D 둘 다, M3의 "빈도" 패널과 같은 오버레이 UI 패턴
  재사용): 최근 16주를 GitHub 기여도 그래프 스타일(요일×주 그리드)로 보여주는 히트맵 + `lapses>0`인
  노트를 많이 틀린 순으로 나열하는 목록(클릭하면 그 노드로 포커스 이동). 빌드 시 `.review_log.jsonl`을
  날짜별 횟수로 집계해 `REVIEW_LOG` JS 상수로 임베드(단일 파일 원칙 유지 — 원본 로그가 아니라 집계만
  담아 파일 크기를 줄임).
- **검증**: 단위 테스트 17케이스(review.py의 lapses 계산·append_log 8케이스 신규 `test_review.py` +
  build.py의 daily_review_counts/노드 필드/렌더링 임베드 9케이스). 실제로 `dist/graph.html`·
  `dist/graph-3d.html`을 빌드해 브라우저에서 **복습** 버튼을 클릭해 패널이 뜨는지, 가짜 이력/lapses를
  주입해 히트맵 색상·골칫거리 목록·클릭→포커스가 실제로 동작하는지 JS로 직접 확인(콘솔 에러는 기존에
  알려진 무관한 viewBox 경고 1건뿐). pytest **165 passed**(148+17).
- 폴백/하드코딩: 없음. 다음: 사용자가 지목한 진행 현황 아이디어 목록 중 나머지(우선순위 큐 복습,
  데일리 노트 캡처 등)는 아직 착수 안 함.

### M-Harvest HARV-003 완료 — `--apply --dedup` (중복 병합, 5/6)
- HARV-005 완료 직후("이어서 ㄱ") 착수. Codex CLI 자문에서 권고했던 순서(`HARV-005 → HARV-003 →
  HARV-006`) 그대로 진행.
- **실측으로 임계값을 정함(H-1/A-4)**: 실 vault(73노트) vs 실 하베스트 후보(28개, 이미 `.trash/`로
  옮겨졌지만 내용은 그대로 보존돼 있어 재사용 가능)로 KURE-v1 유사도 분포를 직접 계산. 결과가
  M-Import-AI 때(CATEGORY/LINK_SIM_THRESHOLD)와 성격이 달랐다 — **이 데이터셋엔 "진짜 중복" 쌍이
  하나도 없었다**(vault 대비 최고 유사도 0.571, 후보들이 이 저장소 자신의 개발 메타-커밋이라 도메인
  노트와 주제가 아예 다름). 대신 **오탐 위험**은 실측됨: 후보끼리 비교하니 서로 명백히 다른
  사건인데 같은 템플릿 문구("M2 verification report + tracker close-out (4/4 DONE)" vs "M4 ...")를
  써서 0.771까지 올라가는 쌍이 나왔다 — 이걸 합치면 명백한 오류. 그래서 관측된 오탐 위험(0.771)보다
  확실히 위, 표현만 다르고 내용이 거의 동일한 수준에서만 걸리도록 **`DEDUP_SIM_THRESHOLD = 0.92`로
  보수적으로** 잡았다(H-6 정밀도 우선, LINK_SIM_THRESHOLD 주석과 같은 원칙) — 정직하게 말하면
  이건 "진짜 중복 실사례로 보정"이 아니라 "오탐 위험 실측 기반 보수적 상한"이고, 실제 중복이
  관측되면 재보정이 필요하다(코드 주석에 명시).
- **구현**: `harvest.py`에 `--dedup`(기본 OFF, `--enrich`와 동일 원칙 — sentence-transformers 여전히
  옵션 의존성) 추가. `find_duplicates()`(승격 예정 항목을 기존 노트 term+"## 정의" 본문과 KURE-v1
  임베딩으로 비교, `enrich.EmbedProvider` 재사용) → 임계값 이상이면 `plan_apply()`가 "promote" 대신
  "merge"로 분류. `do_apply()`가 `_append_reappearance()`로 대상 노트 본문 끝에 "## 재등장" 섹션(없으면
  새로 만듦)에 한 줄만 추가(origin이 이미 있으면 아무것도 안 함 — idempotent, frontmatter는 안
  건드림) 하고 인박스 원본만 삭제(새 파일 생성 없음).
- 단위 테스트 9케이스 추가 — `test_import_deonlv.py`의 `_FakeEmbedProvider` 패턴을 그대로 따르되,
  `find_duplicates()`가 `embed(existing) → embed(candidates)` 쌍으로 호출하고 `do_apply()`가 내부에서
  `plan_apply()`를 다시 부르면 이 쌍이 반복된다는 점 때문에 "호출 순서의 홀짝"으로 어떤 행렬을
  돌려줄지 구분하는 가짜를 새로 설계(단순 "텍스트 개수로 매칭"은 existing/candidate가 같은 개수일 때
  구별이 안 되는 문제가 있었음).
- pytest **148 passed**(139+9). 폴백/하드코딩: 없음.
- **실데이터 검증(H-1)**: HARV-003 작업 중 이 세션 자신의 커밋 6개가 새로 쌓여 `harvest.py`를 다시
  실행(watermark 증분) → 인박스 신규 6건 생성. `--apply --dedup --dry-run`으로 확인하니 전부
  미체크 상태라 dedup 로직 자체엔 안 들어가고 그대로 휴지통 후보로 분류됨(승격0/병합0/휴지통6) —
  설계대로("체크된 항목만" dedup 대상) 정확히 동작함을 확인.
- **HARV-003 완료(5/6)**. 남은 HARV-006(다른 프로젝트 확장 + 시크릿 배제)은 사용자가 명시적으로
  좁혀둔 스캔 범위 결정을 재확인해야 착수 가능.

### M-Harvest HARV-005 완료 — `make harvest-apply` (승격/휴지통, 4/6)
- 1차 슬라이스(HARV-001·002·004) 완료 직후 사용자 지시로 착수. 사용자가 "필요한 사항들 코덱스랑
  의논해서 진행"이라고 명시적으로 요청 — 로컬에 설치돼 있던 **OpenAI Codex CLI**를
  `codex exec -s read-only`(읽기 전용 샌드박스)로 실행해 현재 코드·보고서를 읽게 하고 다음 슬라이스
  우선순위·설계 리스크를 자문받았다. Codex의 권고(`HARV-005 → HARV-003 → HARV-006` 순서, 안정
  식별자로 매핑·목적지 존재 시 무조건 건너뜀·삭제 대신 `.trash/` 격리·idempotent 재실행)가 사전에
  검토하던 방향과 일치해 그대로 채택했다.
- **신규**: `harvest.py`에 `--apply` 추가. `parse_inbox_checklist()`(INBOX.md의 체크 상태를 origin
  기준으로 파싱 — term이 아니라 origin을 식별자로 쓴 이유는 같은 term이 여러 프로젝트/커밋에서
  나올 수 있어서), `plan_apply()`/`do_apply()`(체크된 항목은 `notegen.note_path()`로 승격하되
  목적지가 이미 있으면 **절대 덮어쓰지 않고 충돌로 건너뜀**, 미체크는 `.trash/harvest/`로 이동 —
  삭제 아님, git 이력에 남아 되돌릴 수 있음), `regen_inbox_md()`(INBOX.md를 다시 만들 때 기존 체크
  상태를 origin 기준으로 보존 — 안 그러면 apply 전에 `make harvest`를 한 번 더 돌렸을 때 이미 해둔
  체크가 리셋돼버림, 이 문제는 Codex 자문에서도 지적됐다). Makefile `harvest-apply` 타깃, README
  §M-Harvest·커밋 컨벤션 표 갱신. 단위 테스트 12케이스 추가(승격/휴지통 분리, 충돌 시 무변경 보존,
  idempotent 재실행, CLI `--apply --dry-run`/`--no-commit`).
- **실행 중 실버그 1건 발견·수정**(H-1, HARV-004의 `write_inbox(posts)` 기본인자 버그와 정확히 같은
  패턴): `plan_apply`/`do_apply`가 `inbox_dir`/`notes_dir`는 인자로 받게 해놓고 `TRASH_DIR`만
  모듈 전역으로 직접 참조했다. 테스트가 `HV.ROOT`만 몽키패치하고 `TRASH_DIR`은 안 바꾼 상태에서
  돌리자 **실제 이 프로젝트의 `.trash/harvest/`에 테스트 파일(`alpha.md`/`beta.md`)이 실제로 쓰이는
  사고**로 이어짐 — `find .trash -type f`로 즉시 발견해 삭제(git 비추적이라 정리만으로 충분),
  `trash_dir`을 명시 인자로 받도록 고치고 모든 테스트가 tmp_path 하위 경로만 쓰도록 재정비했다.
- **부수적으로 확인한 위험**: `--apply`(커밋 포함) 경로를 CLI 레벨에서 직접 테스트하려다,
  `commit()`이 `root=` 없이 호출되면 `commit.py` 자신의 ROOT(실 프로젝트 경로)를 기본값으로 쓴다는
  걸 재확인했다 — `HV.ROOT`를 몽키패치해도 `commit.py`의 ROOT는 안 바뀌어 실제로는 진짜 저장소에
  `git add`를 시도하게 된다(이번엔 경로가 안 맞아 안전하게 실패했지만, 우연히 겹쳤다면 진짜 커밋이
  생겼을 수 있다). 조사해보니 이건 이 프로젝트의 모든 스크립트(new/review/stats/import_deonlv)가
  공유하는 기존 관례라 harvest.py만 바꾸지 않고, 다른 CLI 테스트들과 동일하게 `--no-commit`으로
  우회했다 — `commit()` 자체는 `tests/test_commit.py`가 `root=tmp_path` 명시로 이미 안전하게
  검증 중임을 확인.
- **실 인박스로 dry-run 검증(H-1)**: `python scripts/harvest.py --apply --dry-run` → 실제 28건
  (승격 0 / 휴지통 28 / 충돌 0) — 지금까지 아무도 `INBOX.md`를 체크한 적이 없어 전량이 휴지통행으로
  계획됨을 확인, 설계대로 정확히 동작한다.
- pytest **139 passed**(127+12). 폴백/하드코딩: 없음.
- **실제 실행(비-dry-run)은 보류했다가, 보고서 작성 직후 사용자에게 직접 확인**: AskUserQuestion으로
  "지금 인박스 28건을 어떻게 처리할까요?"를 물었고 **"그대로 28건 전부 휴지통행"**을 선택받아 실제로
  `python scripts/harvest.py --apply` 실행 — dry-run 예측과 정확히 일치(승격 0 / 휴지통 28), 커밋
  `f392da4`(`harvest-apply: 0 promoted, 28 trashed`), `notes/_inbox/` 빈 상태·`.trash/harvest/` 28개
  파일 확인. 사용자가 실행 직후 "저거 다 휴지통행 하는거 맞아?"라고 재확인해 결과를 다시 보여주고
  삭제가 아니라 이동(되돌릴 수 있음, `.trash/harvest/*.md` 내용 그대로 보존 + `git revert`로도
  되돌릴 수 있음)임을 명확히 설명했다.
- 보고서 2종: [report_20260811_1247.md](docs/reports/report_20260811_1247.md)(+easy) — 작성 시점엔
  실행 보류 상태였고, 실제 실행은 이 항목에 후속 기록.
- **HARV-005 완료(4/6)**. 남은 HARV-003(중복 병합)·HARV-006(다른 프로젝트 확장)은 다음 슬라이스.

### M-Harvest 1차 슬라이스 완료 — 워크스페이스 하베스터 (HARV-001·002·004, 3/6)
- 사용자 지시("M-Harvest 진행해줘")로 착수. 착수 전 상위 `test_workspace/`를 실사 조사하니 실제
  프로젝트 17개(git 4·비git 13)가 있었고, 일부 이름이 민감해 보였다(`ssh_setting`,
  `auto_git_push`, `wg-home-domain.conf` 등 자격증명을 담고 있을 법한 이름). AskUserQuestion으로
  스캔 범위를 사용자에게 직접 물었고, **"지금은 MyKeyDict 자체로만 테스트"**를 선택 — 다른 실제
  프로젝트는 이번 슬라이스에서 전혀 건드리지 않았다(가장 보수적인 선택지).
- 계획서: [plan_M-Harvest_20260811_1140.md](docs/plans/plan_M-Harvest_20260811_1140.md).
- **신규**: `scripts/harvest.py` — `scan_source()`(git log만 사용, 읽기 전용·I-7, `last_commit`
  워터마크로 증분 스캔), `parse_commit()`(Conventional Commits `type(scope): desc` 파싱, body 첫
  문단을 정의 초안으로), `collect()`(post dict 생성, `origin="<project>@<short_sha>"`),
  `plan_inbox()`/`write_inbox()`(I/O 분리, notegen.render_note 재사용, slug 충돌 시 첫 것만 채택 +
  경고), `render_inbox_md()`(프로젝트별 그룹 체크리스트). `notegen.render_note()`에 `status` 필드
  지원 추가(하위호환 — 없으면 frontmatter에 안 실림).
- **단위 테스트**: `tests/test_harvest.py` 23케이스, 전부 실제 `git init`+커밋으로 만든 합성
  저장소로 검증(스캔·증분·watermark·인박스 생성·idempotent·slug충돌·소스 무변경 확인 등).
- **실데이터 검증(H-1)**: 실제 MyKeyDict 자신의 git 로그(당시 27커밋)로 실행 — 인박스 노트 27개
  생성, **전부 내가 직접 아는 실제 커밋 내용과 정확히 일치**함을 대조 확인. `INBOX.md` 체크리스트
  정상 생성. 재실행 시 신규 0건(idempotent) 확인.
- **실버그 2건 발견·수정** (둘 다 실데이터 검증 중 H-1이 잡아냄):
  1. `vault.iter_note_paths()`가 `p.name.startswith("_")`로 **파일명만** 검사하고 상위 폴더는
     안 봐서, `notes/_inbox/*.md`(폴더명만 `_`로 시작, 파일명은 아님)가 그래프 대상에서 안 걸러짐 —
     `build.py` 재실행 시 노드 수가 73→100으로 튀는 걸 보고 발견. 경로의 모든 구성요소
     (`p.relative_to(notes_dir).parts`)를 검사하도록 수정 + 회귀 테스트 추가.
  2. `harvest.py`의 `main()`이 `write_inbox(posts)`처럼 `inbox_dir` 인자를 생략하고 호출해 파이썬
     "기본값은 함수 정의 시점에 한 번만 고정된다" 함정에 걸림 — 테스트가 `HV.INBOX_DIR`을
     `tmp_path`로 몽키패치해도 실제로는 반영이 안 돼, 테스트 실행 중 **진짜 프로젝트의
     `notes/_inbox/`에 `alpha.md`/`beta.md` 두 파일이 실수로 쓰이는 사고**로 이어졌다. 즉시
     `ls`로 발견해 스트레이 파일 삭제 후, 호출부를 `write_inbox(posts, INBOX_DIR)` /
     `plan_inbox(posts, INBOX_DIR)`로 명시하도록 수정(`import_deonlv.py`의 기존 패턴과 통일).
- G1 패턴 재사용: `harvest(<project>): N candidates` 형태로 자동 커밋(explicit-path-only).
  Makefile `harvest` 타깃 + README §M-Harvest 신설.
- 커밋: 기능 코드 `2ede370`, 실행 중 발견된 최초 1건(기능 커밋 자체) 하베스트 결과
  `ae87c1b`("harvest(MyKeyDict): 1 candidates"), 커밋 연동 이전 수동 실행분 27건 스테이징
  `739d8b8`("harvest(MyKeyDict): 27 candidates (initial run, pre-commit-integration)").
- pytest **127 passed**(101+26: harvest.py 23 · notegen status 필드 2 · vault.py 폴더 제외 회귀 1).
  `build.py` 재빌드로 최종 확인: 노드 **73**/엣지 141(인박스 27개가 정확히 제외됨 — 폴더 제외
  버그 수정이 실데이터에 반영됨).
- 폴백/하드코딩: 없음.
- **범위 밖으로 명시**: HARV-003(중복 병합, KURE 유사도)·HARV-005(`make harvest-apply` 승격/휴지통
  + 신뢰도 자동승격)·HARV-006(다른 프로젝트로 확장 + include/exclude·시크릿 배제)은 다음 슬라이스로
  미룸 — 지금은 스테이징까지만, 다른 실제 프로젝트는 이번엔 전혀 스캔하지 않았다.
- 보고서 2종: [report_20260811_1159.md](docs/reports/report_20260811_1159.md)(+easy).
- **M-Harvest 1차 슬라이스 완료(3/6)**. 다음 슬라이스(HARV-003/005/006) 또는 다른 작업은 사용자
  선택 대기.

### 실버그 수정: 2D "축소해도 전체가 안 보임" + 3D "클릭하면 너무 확대됨"
- M-Harvest 착수 지시와 함께 사용자가 실제 사용 중 발견한 문제 2건을 같은 메시지로 보고. 즉시 조사·
  수정(M-Harvest보다 먼저 처리 — 이미 있는 기능이 불편한 채로 새 큰 기능을 얹는 것보다 우선).
- **3D: `focusNode()`의 고정 시야거리(`dist=90`)가 실제 레이아웃 스케일보다 훨씬 작았다.** 브라우저에서
  실제 노드 좌표를 읽어 확인: 노드 원점거리 중앙값 ~1160(범위 357~2150)인데 고정값 90은 그 8% 수준
  — 클릭하면 카메라가 노드 코앞까지 붙어 주변 맥락이 하나도 안 보였다(A-2, 추측 없이 실측). 수정:
  시야거리를 `avgScale*0.35`(그래프 전체 노드의 원점거리 평균의 35%)로 바꿔 레이아웃 스케일에
  비례하게 계산. 실측 검증: 이웃 노드 개수(dist 이내)가 클릭한 노드의 실제 degree와 정확히 일치—
  서로 다른 랜덤 시뮬레이션 결과(3D 힘 레이아웃은 페이지 로드마다 스케일이 달라짐, 359 vs 1155로
  확인됨)에서도 재확인.
- **2D: 줌 최소값(`scaleExtent` 0.3)이 실제 레이아웃 크기(3395×3492)보다 훨씬 작았다.** 계산해보니
  전체를 보려면 scale≈0.118이 필요한데 최소 허용치가 0.3이라 **원리적으로 도달 불가능**했다(수동
  줌으로도, 나중에 노드가 더 늘면 더 심해짐). 수정: 최소값을 0.05로 넉넉히 낮추고, **"전체보기"
  버튼**을 새로 추가 — 실제 노드 좌표의 바운딩박스를 계산해 정확히 맞는 배율로 한 번에 이동한다.
  브라우저에서 실제로 클릭해 검증: 73개 노드 전부의 화면 좌표가 뷰포트 안에 들어옴을 좌표 계산으로
  직접 확인. (구현 중 `.transition()`으로 부드럽게 애니메이션시키려 했으나 이 프리뷰 도구에서
  트랜지션이 실행되지 않는 걸 발견 — 즉시 적용 방식으로 단순화, 애니메이션 없이도 기능적으로 완전함)
- **회귀 잠금**: `tests/test_build.py`에 3케이스 추가(옛 좁은 scaleExtent로 안 돌아가는지, 전체보기
  버튼 존재, 3D 고정 dist로 안 돌아가는지). pytest **101 passed**(98+3).
- 폴백/하드코딩: 없음. 두 수정 다 하드코딩된 매직 넘버(90, 0.3)를 실측 기반 비례 계산으로 교체한
  것 — 오히려 하드코딩을 제거한 방향.
- 이 발견은 독립적인 버그 수정이라 별도 마일스톤 태스크 ID 없이 여기 기록한다.

### M4 완료 — 영속성·릴리스 검증 (원래 계획된 M0~M4 마일스톤 큐 전체 마감)
- 사용자에게 M-Harvest(큰 신규 기능)와 M4 마무리(가벼움) 중 선택지를 물어 M4로 진행.
- **M4-002(오프라인 영속성 검증)**: 계획 원안("인터넷 차단 후 열림 확인")보다 엄격한 방법을 썼다 —
  실 vault(73노트)로 재빌드한 `graph.html`/`graph-3d.html`을 브라우저로 열고 **네트워크 요청을 직접
  모니터링**. 2D는 자기 자신 `file://` 로드 1건 외 요청 0건, 3D는 그마저도 0건이었다. 그러면서도
  페이지는 완전히 정상 렌더링됨을 JS로 확인(3D: `window.THREE.Timer`/`ForceGraph3D` 둘 다 함수,
  화면 통계 노드73/연결141/연체48 — 실 데이터와 정확히 일치). 정적 grep 교차검증도 병행: 빌드된
  HTML의 모든 `https://` 문자열이 SVG XML 네임스페이스 URI이거나 벤더 코드 안의 저작권/citation
  주석(예: `// https://d3js.org v7.9.0 Copyright...`)뿐이었고, 실제 리소스를 요청하는
  `<script src=`/`<link href=`는 하나도 없었다. R0-5(file over app)의 핵심 약속이 실증됐다.
- **M4-003(README 최종화)**: 전체를 처음부터 끝까지 다시 읽다가 실제 결함 2건 발견(A-5, 숨기지
  않음): ① "CDN·인터넷·vendor 폴더 불필요"라고 써 있었는데, 몇 줄 아래 "폴더 구조" 섹션엔
  `vendor/d3.min.js`가 있고 "영속성 보장"이라고 설명 — 초안이 이후 설계와 안 맞게 방치된 모순이라
  정확한 서술로 교체. ② M3(빈도 시각화, 2026-08-10 완료)가 README에 **한 번도 언급되지 않았음**을
  발견해 섹션 신설. 추가로 "사용 시나리오"(설치→일상 흐름→선택:import→선택:enrich) 섹션을 새로
  만들었다.
- **M4-004(보고서 마감)**: 보고서 2종을 M4뿐 아니라 **원래 계획된 M0→M1→M2→M3→M4 마일스톤 큐 전체
  완료**를 표기하는 형태로 썼다(부가 마일스톤 M-Import·M-Import-AI 포함). 실측 프로젝트 현황: 노트
  73개(수기 8 + DeonLv 임포트 65), 커밋 25개(GitHub push 완료), pytest 98 passed. 세션 전체에서
  발견·수정한 실버그 5건(YAML 인젝션·rollup 디렉터리 누락·에디터 백업파일·**3D THREE.Timer**·범주
  최근접이웃 오분류)을 표로 색인 — 특히 3D 버그는 내부 검증 도구의 한계로 "미확인"으로 남겨뒀던 걸
  **사용자가 실제로 열어보고 재현 보고**해줘서 비로소 진짜 원인을 찾을 수 있었던 사례로 기록했다.
- pytest **98 passed**(변화 없음 — 순수 문서화/검증). 폴백/하드코딩: 없음.
- 보고서 2종: [report_20260811_1105.md](docs/reports/report_20260811_1105.md)(+easy).
- **M4 완료(4/4).** 원래 계획된 마일스톤 큐가 전부 끝났다. 다음은 사용자 선택 대기 —
  M-Harvest(워크스페이스 하베스터, 신규 큰 기능) 또는 보류 중인 마이그레이션
  ([plan_M-Import-AI-migration_20260810_1856.md](docs/plans/plan_M-Import-AI-migration_20260810_1856.md)).

### M-Import-AI 완료 — IMPAI-004: BGE-M3 A/B 비교 + 의존성 문서화 (마일스톤 4/4)
- 사용자 지시("IMPAI-004 진행해줘")로 착수. `enrich.py`의 `EmbedProvider`가 이미 임의 모델명을
  받도록 설계돼 있어(`EmbedProvider(model_name=...)`) 새 코드 없이 바로 A/B 가능했다.
- **실 A/B(H-1)**: 이 머신에 이미 캐시된 한국어 임베딩 모델들(`ko-sroberta-multitask`,
  `snowflake-arctic-embed-l-v2.0-ko`)이 있었지만 원 리서치가 명시적으로 지목한 후보가 아니라 범위에서
  뺐다. 원 리서치(`report_20260701_1046.md`)의 **폴백 후보 BGE-M3**를 새로 받아(2.3GB) 실 65글로
  비교: `CATEGORY_SIM_THRESHOLD=0.55` 기준 KURE-v1 10/13 통과, BGE-M3 11/13 통과. 하지만 **13건 중
  12건은 두 모델이 완전히 같은 범주를 선택**했다 — 유일한 차이("승승장구몰 AI 커머스 에이전트 통합
  캡스톤": KURE-v1은 회고, BGE-M3는 일자)는 제목만으론 어느 쪽이 맞는지 판별할 근거가 없는 진짜
  경계 사례였다.
- **결정**: **KURE-v1을 기본값으로 유지**한다. 12/13이 사실상 동일한 결과라 BGE-M3가 명확히 더
  낫다는 증거가 없고, KURE-v1은 이미 IMPAI-001~003에서 검증까지 끝났고 한국어 특화 모델로 원
  리서치의 1순위 추천이었다 — 바꿀 명확한 이유가 없으면 안 바꾼다(H-6). Qwen3-Embedding(원 리서치의
  "도전자")과의 비교는 **하지 않았다** — 로컬에 캐시돼 있지 않았고, BGE-M3 비교로 "모델 선택이 결과를
  크게 안 바꾼다"는 결론을 이미 얻어 추가 비교의 한계효용이 낮다고 판단(A-4, 범위 밖임을 명시).
- **의존성 문서화**: `sentence-transformers`(+전이 의존성 torch/numpy)가 RULE §5.2의 허용 기준
  3가지(구조적으로 대체 불가·없으면 진행 불가·영향범위 좁고 제거경로 분명)를 모두 충족함을
  [fallback_20260811_1039.md](docs/reports/fallback_20260811_1039.md)로 문서화. `requirements-ai.txt`
  신설(핵심 `requirements.txt`와 분리 — 기본 설치는 여전히 pyyaml 하나뿐, dependency-0 유지). 실제
  코드(`enrich.py`/`import_deonlv.py`)를 다시 확인해보니 이미 지연 임포트(`--enrich` 안 쓰면 절대
  안 불림)로 올바르게 격리돼 있었다 — 문서가 코드를 뒤늦게 따라잡은 것뿐, 코드 수정은 없었다.
- **README**: §M-Import-AI 신설(설치법·`--enrich embed|llm|both`·SSH 터널 설정법·Layer 2가 term을
  바꾸면 자동 커밋이 강제로 꺼진다는 것 설명). `Makefile`의 `import` 타깃에 `ENRICH=` 변수 추가.
  폴더 구조 다이어그램·의존성 절 갱신.
- pytest **98 passed**(변화 없음 — 이번 작업은 순수 문서화, 코드 변경 없음). 폴백/하드코딩: **있음**
  → `fallback_20260811_1039.md` 참조(§5.4).
- 보고서 2종: [report_20260811_1043.md](docs/reports/report_20260811_1043.md)(+easy).
- **M-Import-AI 마일스톤(IMPAI-001~004) 전체 `DONE`.** 다음 마일스톤은 사용자 선택 대기(M-Harvest/
  M4 마무리). 보류 중인 작업: 기존 임포트 실 65노트에 보강 소급 적용(계획서만 작성,
  [plan_M-Import-AI-migration_20260810_1856.md](docs/plans/plan_M-Import-AI-migration_20260810_1856.md)
  참조, 착수는 사용자 지시 대기).

## 2026-08-06

### `scripts/vault.py` 신설 — build/review/stats 파싱 중복 3벌 통합
- 분석 시점에 발견하고 범위 밖으로 미뤄뒀던 항목 착수(2026-08-05 HISTORY 참조): `build.py`
  `parse_note`, `review.py` `load`, `stats.py` `load_all` 세 곳이 frontmatter 정규식·`_`파일
  skip 규칙·복습 마감일 계산을 각자 따로 구현하고 있었다(`days_until_review`/`due_in`/
  `due_days` 세 벌 — 한 곳만 고치면 나머지가 조용히 어긋나는 구조).
- `scripts/vault.py` 신설: `iter_note_paths()`(정렬+`_`skip), `split_frontmatter()`(frontmatter/
  본문 분리, term 검증은 호출부 유지 — 스크립트마다 다른 skip 메시지를 살리기 위해), `WIKILINK_RE`,
  `days_until_review(review, today=None)`(단일 소스). `review.py`의 `due_in`은 이를 감싸서
  기존 계약(미설정/무효 → -9999)을 그대로 유지.
- `build.py`/`review.py`/`stats.py` 세 곳을 vault.py 사용으로 교체. 부수적으로 발견한 죽은
  코드도 같이 정리: `build.py`의 백링크 계산에 있던 항상-참 조건(`target not in [... backlinks[target]]`)
  제거, `render_3d`에 vendor 파일 존재 확인 추가(`render`와 비대칭이었음), 미사용 `re`/`defaultdict`
  import 제거, review.py의 미사용 `raw` 필드 제거(어디서도 안 읽힘).
- **검증(A-1, H-1)**: `tests/test_vault.py` 신규(8케이스: skip/정렬/split/마감일 계산 3분기/위키링크).
  전체 `pytest` **29 passed**(기존 21 + 신규 8). 실 vault 데이터로 `build.py`/`stats.py`/
  `review.py --list` 실제 실행 — 노드8/엣지10/연체8, M1 스모크 테스트 기준값과 동일(회귀 없음 확인).
- 폴백/하드코딩: 없음. 동작 변화 없음(순수 리팩터) — `term`검증 위치·에러 메시지·SM-2 로직 등은 그대로.

## 2026-08-07

> **날짜 라벨 정정(A-6, 2026-08-10에 발견)**: 이 날짜 헤더 아래 항목들(IMP-002~004)이 원래
> `## 2026-08-06` 헤더 밑에 잘못 이어붙여져 있었다 — 작성 당시 시스템이 보고한 날짜(2026-08-07)를
> 반영해 지금 바로잡는다. 각 항목의 실제 내용·시각순서는 그대로다.

### IMP-002 완료: index.html 범주칩 매핑
- M-Import 재개. index.html의 실제 마크업을 지어내지 않고(A-2) `raw.githubusercontent.com/
  roroblack/DeonLv/main/index.html`을 실제로 fetch해 확인: `<h2 class="grp">그룹명<span class="cnt">
  N편</span></h2>` 아래 `<li class="retro|day|prac|misc"><span class="tag">라벨</span>
  <a href="파일.html">...</a></li>` 구조. 4개 클래스가 정확히 회고/일자/실습/기타 4범주에 대응.
- `scripts/extract.py`에 추가(의존성 0 유지, 표준 `html.parser`만): `parse_index(html)` →
  `{파일명: 범주라벨}`, `category_of(filename, index_map)` → 없으면 None, `tags_for(filename,
  index_map)` → `[범주, 주제]`(범주 없으면 주제만) — 기존 규약("첫 태그=그래프 노드 색")대로 범주를
  첫 태그로 둠.
- **검증(A-1, H-1)**: `tests/test_extract.py`에 단위 5케이스 추가(합성 픽스처
  `tests/fixtures/deonlv/index.html`, 실제 구조를 축소 모사). **실데이터**: 실제 fetch한
  index.html(52개 글 전체)을 파싱해 회고10·일자31·실습7·기타4 확인 — 사이트 자체 `<span class="cnt">`
  표기와 정확히 일치. `index.html` 자기 자신·`_base64` 변형은 매핑에 없음(예상대로, index.html이
  원래 안 걸기 때문) 확인. 누적 `pytest` **34 passed**.
- 실제 index.html 원본 파일은 볼트 저장소에 커밋하지 않음(제3자 콘텐츠 — `sources/`를 gitignore
  하는 것과 같은 이유). 스크래치패드에서만 검증 후 폐기.
- 폴백/하드코딩: 없음. `category_of`가 미매핑 시 None을 반환하는 것은 폴백이 아니라 "모른다"를
  정직하게 알리는 것 — 기본 범주("기타")를 임의로 씌우지 않았다(A-4). 기본값 부여 여부는 IMP-003
  (노트 생성기)에서 태그 조립 시 결정.
- 다음: `IMP-003`(노트 생성기 — frontmatter+provenance, idempotent, dedupe).

### IMP-003 완료: 노트 생성기 + DeonLv 소스 구조 변화 발견
- `scripts/notegen.py` 신규: `build_links(posts)`(같은 topic끼리 연결, plan §4) · `render_note(post,
  links)`(yaml.safe_dump 기반 — new.py를 고친 것과 정확히 같은 이유로 콜론 포함 term 안전) ·
  `note_path`(created 날짜의 ISO 주차) · `plan_notes`/`write_notes`(판단과 실제 쓰기를 분리해
  `--dry-run`이 같은 로직을 재사용하도록, plan §7). idempotent(이미 있는 노트는 skip, `overwrite=True`만
  덮어씀)와 dedupe(배치 내 slug 충돌 시 첫 글만 쓰고 나머지 skip+경고, plan §5)를 모두 구현.
- **`slug()`/주차폴더 계산을 `vault.py`로 이동**: `new.py`(수동 생성)와 이 임포터가 다른 slug 규칙을 쓰면
  같은 term이 서로 다른 파일명으로 갈라져 idempotent 판단 자체가 무너진다 — 공유가 정확성 요건이었다.
- **검증(A-1, H-1, H-3)**: `tests/test_notegen.py` 13케이스(링크·YAML 안전성·provenance·idempotent·
  overwrite·slug충돌·plan_notes가 파일 I/O 안 함·build.py 통합 파싱). **실데이터 전체 파이프라인**: 실제
  DeonLv 글 5개(`.blog/ml`·`.blog/sql`·`.blog/python`에서 topic 섞어 fetch)를 `parse_index→parse_post→
  tags_for→write_notes→build.collect`로 끝까지 실행 — 콜론 포함 term 정상 파싱, 재실행 시 재작성 0건
  (idempotent 실증), 같은 topic("ml")인 두 글 사이에 엣지 1개 생성 확인. pytest **50 passed**(37+13).
- **부수 발견(A-4/A-5, 지어내지 않고 실제 fetch로 확인)**: DeonLv 소스가 2026-07-01 분석 이후 실제로
  바뀌었다. GitHub API로 확인: 글이 **56→67개**로 늘었고, 실제 파일이 `.blog/<topic>/*.html` 하위폴더
  구조(retro 16·ml 14·dl 10·llm 6·nlp 6·sql 5·analysis 4·crawling 3·python 3)로 재편됐다. 루트
  `index.html`은 옛 평평한 구조(52개)에 머물러 있어 **실제 파일 15개가 범주칩 없이 존재**(llm 폴더
  전체가 미등재 등) — IMP-002가 미매핑 파일에 `None`을 반환하도록 설계한 것(임의로 "기타"를 씌우지
  않음)이 우연이 아니라 지금 실전에서 바로 필요한 설계였음이 실증됨. `.blog/day0511_mysql_btree.old.html`
  1개(`.old` 패턴) 존재도 재확인(should_skip 회귀 없음).
- provenance `url` 필드는 `https://github.com/<owner>/<repo>/blob/main/<원본상대경로>` 형태로 조립
  (실제 curl로 200 확인). GitHub Pages URL(`roroblack.github.io/DeonLv/...`)은 후보에서 제외 —
  실제 요청해보니 라이브 Pages 사이트가 main 브랜치 index.html과 다른(더 최신으로 보이는) 콘텐츠를
  서빙 중이라(별도 배포 파이프라인 추정) 파일 단위 딥링크가 404였음(A-4: 확인된 사실과 추정 구분).
- 실데이터(index.html·post 5개)는 볼트 저장소에 커밋하지 않음(제3자 콘텐츠, 2026-08-06 IMP-002 항목과
  동일 정책). 폴백/하드코딩: 없음 — `render_note`의 `source="deonlv"` 기본값은 이 모듈이 DeonLv
  전용 임포터라는 맥락상 정당한 기본값이지 폴백이 아님(§5.1 정의상 "정상 경로 실패 시 비상 경로"가 아님).
- 다음: `IMP-004`(`import_deonlv.py` CLI — `.blog/**/*.html` **재귀 순회**로 설계해야 함, 위 구조 변화 참조).

### IMP-004 완료: import_deonlv.py CLI (M-Import 프레임워크 코어 완성)
- `scripts/import_deonlv.py` 신규 — extract.py(IMP-001/002)와 notegen.py(IMP-003)를 잇는 오케스트레이션.
  `collect_posts(src)`가 `--src` 아래를 `rglob("*.html")`로 **재귀** 순회(IMP-003 완료 시점에 발견한
  `.blog/<topic>/` 하위폴더 구조 변화에 대응, 폴더 깊이에 무관하게 동작), `should_skip`으로 `_base64`/
  `.old`/`index.html` 제외, 루트 `index.html`로 `parse_index`→`category_of`/`tags_for`를 적용하고
  provenance `url`을 `<repo_url>/blob/<branch>/<상대경로>` 형태로 조립한다.
- `main()`: `--dry-run`(파일 안 쓰고 `notegen.plan_notes()` 요약만 출력) · `--overwrite` · `--no-commit` ·
  `--repo-url`/`--branch`(기본값은 파라미터, extract.py의 `DEFAULT_YEAR`와 같은 성격 — 하드코딩 아님).
  실제 생성 후 `commit.py`로 G1 자동 커밋(`import(deonlv): N notes`, 명시 경로만).
- 부수 변경: `.gitignore`에 `sources/` 추가(D-I1 — 임포트 소스 체크아웃은 볼트에 안 넣음), `Makefile`에
  `import`(SRC/DRYRUN/OVERWRITE/NOCOMMIT)·`import-fetch`(clone/pull) 타깃, README에 "임포터(M-Import:
  DeonLv)" 절 + 폴더구조 트리 갱신(vault.py/extract.py/notegen.py/import_deonlv.py 반영, 그동안 M1
  시점 트리로 stale했음).
- **검증(A-1, H-1, H-3)**: `tests/test_import_deonlv.py` 8케이스(합성 소스트리 — 재귀순회·범주매핑·
  url조립·index.html없음 경고·dry-run이 파일 안 씀·idempotent 재실행·`--src`없음/글없음 종료).
  **실데이터 CLI 전체 실행**: 실제 DeonLv 글 5개를 격리된 임시 볼트(스크래치, 실 vault 미접촉)에 배치해
  `python scripts/import_deonlv.py` 그대로 실행 — dry-run(파일 0개 생성 확인) → 실제 실행(5개 생성) →
  재실행(idempotent, 재작성 0) → `--overwrite`(5개 재생성) → index.html 제거 후 실행(경고 출력 + 범주
  없이 진행) → **진짜 git 저장소에서 실행해 `import(deonlv): 5 notes` 커밋이 실제로 생성됨을 `git log`로
  확인** → `build.py` 실행해 노드5/엣지1 정상 빌드. 마지막에 실 리포지토리 `git status`로 `notes/`/`dist/`
  미접촉 재확인(격리 검증 절차 자체도 검증).
- pytest **58 passed**(50+8). 폴백/하드코딩: 없음. `DEFAULT_REPO_URL`/`DEFAULT_BRANCH`는 CLI 플래그로
  바꿀 수 있는 파라미터 기본값이라 하드코딩이 아님(extract.py의 기존 관례와 동일 — §5.1 정의상 하드코딩은
  "바꿀 수 없이 고정값을 박아 넣는 것").
- **M-Import 프레임워크 코어(IMP-001~004) 완성.** 남은 건 `IMP-005`: 실제 저장소 전체(2026-08-06 기준
  67글)로 검증하고 보고서 2종을 쓰는 마무리 작업뿐.
- 다음: `IMP-005`(실 검증 + 보고서 2종 + 트래커 마감).

## 2026-08-10

> 이 날짜부터는 실제로 `date` 명령을 실행해 확인한 시각이다(아래 각 항목 진행 중 재확인).

### M-Import-AI IMPAI-001~003 완료 — 로컬 모델 보강 (임베딩 범주분류·자동링크·term 축약)
- 사용자 지시("M-Import-AI 진행해줘")로 착수. 계획서 작성 전에 원 리서치(`report_20260701_1046.md`)의
  "로컬 = 이 머신" 가정을 재확인했더니 **이 머신엔 GPU가 없었다**. 사용자가 "gpu 필요한 거 있으면
  ssh 서버 x600 써서 해"라고 지시해 확인해보니 **x600(RTX 4070 SUPER 12GB)에 Ollama가 이미 설치돼
  있고 `gemma4:e4b`(9.6GB)도 이미 pull돼 있었다** — 원 리서치의 최종 추천 모델과 정확히 일치.
  `bge-m3`도 이미 있었음. 계획서 [plan_M-Import-AI_20260810_1752.md](docs/plans/plan_M-Import-AI_20260810_1752.md)
  작성(D-AI-1~6, 실측 근거).
- **IMPAI-001**: `scripts/enrich.py` 신규 — `EmbedProvider`(KURE-v1, 로컬 CPU, 0.6B라 GPU 불필요)·
  `LLMProvider`(x600 Ollama `/api/chat`, `ssh -f -N -L 11434:127.0.0.1:11434 x600` 터널 경유). 실행
  전 손으로 진단하다 실버그 2건 발견: (1) `gemma4:e4b` 태그의 Modelfile이 `TEMPLATE {{ .Prompt }}`로
  오버라이드돼 있어(과거 다른 용도로 커스텀한 것으로 추정) `/api/generate`가 지시를 완전히 무시함 →
  `/api/chat`만 사용. (2) `curl -d '...'`로 한글을 셸에 직접 넘기면 Windows 콘솔 코드페이지 때문에
  mojibake돼 모델이 완전히 엉뚱한(중국어) 답을 함 → `json.dumps(...).encode("utf-8")`로 직접 바디를
  만들어 `urllib`로 보내도록 구현. 둘 다 회귀 테스트로 잠금. 단위 11 + 실제 KURE-v1·x600으로 검증.
- **IMPAI-002**: `import_deonlv.apply_layer1_embed()` — 범주 없는 글에 범주 추론 + topic 달라도
  의미상 가까운 글 자동 링크. **최근접이웃 방식으로 시작했다가 실측에서 "NAVER 뉴스 카테고리 분류"가
  우연히 유사한 회고 글 하나 때문에 회고로 오분류되는 걸 발견** — 범주별 **centroid(평균 벡터)**와
  비교하는 방식으로 바꾸니 정확히 "일자"로 분류됐고, 진짜 회고 글 4개는 그대로 정확히 유지됐다.
  임계값도 실측: `CATEGORY_SIM_THRESHOLD=0.55`, `LINK_SIM_THRESHOLD=0.7`(cross-topic 유사도 상위
  20쌍(0.71~0.80)을 육안 확인해 전부 의미 있는 연결임을 확인한 반면, 0.60~0.61대만 봐도 61쌍이
  몰려있고 태반이 "둘 다 ML 부트캠프 글"이라는 정도의 억지 매칭이라 보수적으로 잡음). `notegen.
  build_links()`가 `ai_links` 필드를 topic 링크와 병합하도록 확장(하위호환).
- **IMPAI-003**: `import_deonlv.apply_layer2_llm()` — 긴 글 제목을 짧은 한국어 키워드로 축약하고
  원제목은 `aliases`로 보존. `notegen.render_note()`가 `aliases`를 무조건 `[]`로 하드코딩하던 버그도
  같이 고침. **I-6 안전장치 구현**: 생성 LLM이 term을 실제로 바꾸면 `main()`이 `do_commit`을 강제로
  끈다(비결정적 출력은 자동 커밋 금지).
- **실데이터 전체 실행(H-1)**: 실제 65글 전부에 `--enrich both` 적용 → 범주추론 10건·자동링크 25건·
  term축약 65건, slug충돌 0건. **품질 관찰(A-5, 숨기지 않음)**: 축약 결과를 전부 눈으로 검토하다
  생성 아티팩트 1건 발견 — "파이썬 결정트리·회귀트리 분석..."이 "결정트 분할 기준 질문 설계"로
  축약되며 "결정트리"의 "리"가 잘림. 이게 정확히 I-6(생성 LLM은 검토 후 커밋)이 막으려는 종류의
  문제라는 걸 실증 — 강제 no-commit 덕에 이 오류가 실 vault에 그대로 커밋될 뻔한 걸 막았다.
- **미해결(사용자 확인 대기)**: 이미 IMP-005로 임포트된 실 65노트에 이 보강을 적용하려면, term이
  바뀌면 slug(파일명)도 바뀌어서 지금의 "신규 임포트" 경로로는 **기존 파일은 그대로 두고 새 파일이
  추가로 생겨 중복**된다. "기존 노트를 제자리에서 갱신"하는 마이그레이션 코드가 아직 없다.
- pytest **98 passed**(83+15: enrich.py 11 + notegen.py 6 + import_deonlv.py 9... 실제로는 IMPAI-001
  커밋 시점 83, 이후 notegen 6 + import_deonlv 9 = 15 추가로 98). 커밋 `653a58d`(IMPAI-001),
  `09263b7`(IMPAI-002/003). 폴백/하드코딩: 없음. 다음 `IMPAI-004`(A/B 비교 범위 결정 + 의존성 문서화
  + 보고서 2종, 마일스톤 마무리) — 마일스톤 완료 전 사용자에게 실행 여부·마이그레이션 방향 확인 필요.

### IMP-005 진행 중: 실제 67글 dry-run → should_skip 버그 발견·수정
- 사용자 승인으로 실제 [roroblack/DeonLv](https://github.com/roroblack/DeonLv)를 `sources/DeonLv`에
  clone(`sources/`는 `.gitignore`) 후 `python scripts/import_deonlv.py --src sources/DeonLv --dry-run`
  실행(파일은 안 씀, notes/ 미접촉).
- **1차 dry-run 결과**: 후보 67글 → 생성 65 / slug충돌(skip) **2**. H-3 원칙대로 충돌 원인을 실제로
  파고듦: 세 파일이 전부 term `"0516-0519 회고: 카데이터 팀 '물로간다' 단위 프로젝트"`로 파싱됨 —
  `.blog/retro/retrospective_w4.html`(원본)과 에디터가 남긴 자동 백업 `retrospective_w4.
  backup_20260525_163146.html`·`retrospective_w4.backup_20260525_1818.html` 2개.
- **버그 발견**: `should_skip()`이 `.backup_<timestamp>.html` 패턴을 몰라서 세 파일 다 "글"로 통과시켰다.
  slug dedupe(첫 글 유지)가 안전망 역할을 하긴 했지만, `sorted(rglob(...))` 알파벳 정렬상 `"backup" <
  "html"`이라 **백업 파일이 원본보다 먼저 처리되어 원본 대신 백업이 채택**되는 역효과가 있었다(A-5,
  숨기지 않고 그대로 기록).
- **수정**: `scripts/extract.py`의 `should_skip()`에 `".backup" in base` 조건 추가. 회귀 테스트
  `test_should_skip_editor_backup_files`(발견된 실제 파일명 그대로 사용, 지어낸 케이스 아님) 추가.
- **재검증(A-1)**: 같은 dry-run 재실행 → 후보 **65글**(2개 정상 필터), 생성 65 / **slug충돌 0** /
  범주없음 13(기존 15에서 2 줄어듦 — 필터된 백업 2개가 애초에 index.html에도 없었던 것과 일치, 정합성
  확인). pytest **59 passed**(58+1).
- 아직 실제로 노트를 쓰지는 않았다(사용자 요청대로 dry-run까지만) — 다음은 사용자 확인 후 실제 임포트.

### IMP-005 완료: 실제 임포트 실행 — M-Import 마일스톤 전체 완료 (5/5)
- 사용자에게 "무엇이 어디에 어떻게 생기는지" 실제 렌더링된 노트 예시로 설명(노트 1개를 디스크에 안 쓰고
  `render_note()`로 미리보기 생성해 term/tags/links/provenance/정의를 그대로 보여줌) → 승인 받아 진행.
- **실제 임포트 실행**: `python scripts/import_deonlv.py --src sources/DeonLv` — 65개 노트 생성,
  G1 자동 커밋 `import(deonlv): 65 notes`(`58e1790`).
- **검증(A-1)**: `git show --stat`으로 정확히 65 files changed·1976 insertions·0 deletions 확인.
  기존 8노트(`attention.md`/`transformer.md` 등 정확한 원본 경로)에 대해 `git diff HEAD~2`가 완전히
  비어있음을 확인 — 임포트가 기존 콘텐츠를 전혀 건드리지 않았음을 실증.
- `build.py` 재실행: 노드 **73**(기존8+신규65) / 엣지 **141** / 깨진 링크 **0** / 고립 노드 34(여러
  글이 고유한 topic_of 토큰이라 다른 글과 안 이어짐 — topic_of가 파일명 접두어 기반이라 폴더명(진짜
  주제 그룹)과 어긋나는 기존 한계, 새 버그 아님).
- **브라우저로 실제 확인(A-1)**: `dist/graph.html`을 Chrome 프리뷰로 열어 DOM 텍스트에서 73개 타이틀
  전부·상단 통계(노드73/연결141/연체48)가 build.py 콘솔 출력과 정확히 일치함을 확인. 콘솔에 `<svg>
  viewBox` 음수값 에러 1건 관찰(`0,0,-330,0`) — `build.py`의 `W = window.innerWidth - 330`이 프리뷰
  환경의 `window.innerWidth=0`(로컬 file:// 정적 스냅샷 렌더링 한계로 추정)에서 음수가 되는 것으로
  보이나, **실제 사용자 브라우저(정상 뷰포트)에서도 재현되는지는 확인하지 못했다**(A-4, 단정 안 함) —
  `TODO.md`에 후속 확인 항목으로 남김. M-Import 범위 밖(build.py는 M1의 기존 코드, 이번 작업이 만든
  코드 아님)이라 지금 고치지 않음.
- pytest **59 passed**. 보고서 2종: [report_20260810_1506.md](docs/reports/report_20260810_1506.md)
  (+easy). 폴백/하드코딩: 없음.
- **M-Import 마일스톤(IMP-001~005) 전체 `DONE`.** 다음 마일스톤은 사용자 선택 대기(M2/M3/
  M-Import-AI/M-Harvest, `TODO.md` 참조).

### M2 완료: 주간 롤업 (G2)
- 사용자 지시("M2 진행해줘")로 착수. 계획서 [plan_M2_20260810_1514.md](docs/plans/plan_M2_20260810_1514.md)
  작성 후 구현. `scripts/stats.py`에 `group_by_week`/`render_rollup`/`write_rollups` 추가,
  `--rollup`/`--no-commit` 플래그. 기존 `main()`의 복습-상태 분류(연체/오늘/3일내/여유/미설정) 중복
  로직을 `_review_buckets()`로 통합(콘솔 대시보드와 롤업이 같은 함수 공유).
- **설계**: `_index.md`는 파생 산출물(I-1)이지만 `dist/`와 달리 `notes/` 트리 안에 두고 git에
  커밋한다(GitHub·Obsidian에서 바로 훑어보는 목적). `new.py`/`notegen.py`와 달리 idempotent-skip이
  아니라 **매번 덮어씀**(사용자가 안 만지는 파일이라). G1 재사용(`rollup: N weeks`, 기본 자동 커밋).
- **검증 중 실버그 발견·수정**: `tests/test_stats.py` 작성 중 `write_rollups()`가 부모 디렉터리
  생성 없이 바로 쓰다가 `FileNotFoundError`로 죽는 것을 발견 — 실 vault는 모든 주차 폴더가 이미
  있어서 안 드러났던 문제. `mkdir(parents=True, exist_ok=True)` 추가로 즉시 수정(notegen.py와 같은
  패턴). `tests/test_stats.py` 10케이스, pytest **69 passed**(59+10).
- **실데이터 검증(A-1)**: 실 vault(73노트·10주차)에 `--rollup` 실행 → 각 `_index.md`의 "이번 주 추가"
  합계가 콘솔 `stats.py` 전체(73)·주차별 분포와 전부 일치. `build.py` 재실행해 `_index.md`가 그래프
  파싱에서 정상 제외됨(노드73/엣지141 불변) 확인. `--no-commit` 없이 실행해 **실제 git 커밋**
  `rollup: 10 weeks`(`0048b2e`) 생성 — `git show --stat`으로 정확히 10개 파일·193줄만 변경 확인.
- `Makefile`(`rollup` 타깃)·`README.md`(§주간 롤업, 폴더구조, 커밋컨벤션 갱신). 폴백/하드코딩: 없음.
- 보고서 2종: [report_20260810_1520.md](docs/reports/report_20260810_1520.md)(+easy).
- **M2 완료(4/4).** 다음 마일스톤은 사용자 선택 대기(M3/M-Import-AI/M-Harvest).

### M3 완료: 빈도 시각화 (G3)
- 사용자 지시("M3 진행해줘")로 착수. 계획서 [plan_M3_20260810_1632.md](docs/plans/plan_M3_20260810_1632.md)
  작성 후 구현. `scripts/build.py`의 `HTML_TEMPLATE`(2D)·`HTML_3D` 양쪽에 "빈도" 토글 버튼 →
  오버레이 패널(기간 칩 + 태그/키워드 워드클라우드) 추가.
- **설계**: 외부 워드클라우드 라이브러리 없이 `flex-wrap`+`font-size`만으로 구현(의존성 0 유지).
  빈도 집계는 Python이 아니라 클라이언트 JS가 기존 노드 필드(`tag`/`year`/`week`/`created`/
  `degree`)에서 그때그때 계산한다(D-M3-1, 기간 선택이 상호작용적이라 서버 사전계산은 낭비). 태그
  빈도는 1차 태그(`n.tag`)만 센다(D-M3-2 — 전체 태그를 세면 기존 사이드바 필터 칩의 매칭 규칙과
  어긋나는 불일치가 생김). 키워드 "빈도"는 degree(연결 수)를 대용으로 쓴다(D-M3-3 — 노드ID=term이
  유일해 문자 그대로의 반복 횟수는 항상 1이라는 구조적 이유). 기존 태그필터 chip 생성 루프를
  `toggleTag()`로 리팩터해 클라우드 클릭과 사이드바 칩이 상태를 공유하게 함.
- **검증(A-1)**: 실 vault(73노트)로 재빌드 → 노드/엣지 수 회귀 없음(73/141). **2D는 브라우저에서
  JS를 직접 실행해 완전히 검증**: 패널 열기, 기간 칩 16개가 실 데이터(연1·월4·주10+전체)와 정확히
  일치하게 동적 생성됨, 특정 주(W26) 선택 시 그 주 소속 11개 노드만 클라우드에 표시, 태그 클릭 →
  `activeTags` 갱신+사이드바 칩 `.on` 동기화+그래프 dim(69/73)+오버레이 닫힘, 키워드 클릭 →
  `goNode` 호출+상세 패널 갱신+오버레이 닫힘, 닫기 버튼/배경클릭 확인. 콘솔 에러 0(기존 무관한
  viewBox 경고 1건만 재확인).
- **3D는 부분 검증(A-4, A-5 정직하게 기록)**: 프리뷰 도구에서 벤더 Three.js 번들 자체가 초기화
  실패(`ForceGraph3D is not defined`, 내가 안 건드린 벤더코드 133번째 줄에서 발생)해 실행이 막힘.
  M3 이전 버전과 직접 대조해 사전에 있던 문제인지 확인하려 했으나 **브라우저 도구가 반복적으로
  타임아웃**돼 대조는 완료 못 함. 대신 Node `--check`로 삽입한 인라인 스크립트(73,679자) 문법 검증
  통과 + 2D와 완전히 동일한 로직(코드 동일성)으로 대체 확인. 실제 데스크톱 브라우저 재확인은
  미완 — `TODO.md`에 후속 항목으로 남김(단정하지 않음).
- pytest **69 passed**(변화 없음 — 순수 프론트엔드 변경). 폴백/하드코딩: 없음.
- 보고서 2종: [report_20260810_1654.md](docs/reports/report_20260810_1654.md)(+easy).
- **M3 완료(4/4).** 이걸로 통합 설계서(integration_overview.md)의 원래 마일스톤 큐(M0→M1→M2→M3)를
  전부 마쳤다. 다음 마일스톤은 사용자 선택 대기(M-Import-AI/M-Harvest/M4 마무리).

### 실버그 수정: 3D 그래프가 M1부터 아예 렌더링된 적 없었을 가능성 — THREE.Timer 벤더 조합 버그
- 사용자가 실제 브라우저에서 `dist/graph-3d.html`을 열었더니 "안 나온다"고 보고. M3 보고서에 "3D는
  프리뷰 환경 한계로 미확인"이라고 남긴 게 실은 **진짜 버그를 놓친 것**이었을 가능성이 제기됨 —
  즉시 재조사.
- **근본 원인 확인(A-2, 지어내지 않고 실제 벤더 파일을 읽어서 확인)**: `vendor/three.min.js`는
  THREE **코어만** 담고 있고 `THREE.Timer`(원래 `examples/jsm/misc/Timer.js` 애드온, 코어에 없음 —
  `grep -c Timer vendor/three.min.js` = 0으로 실증)는 없다. `vendor/3d-force-graph.min.js`(1.80.0)는
  내부에 `Ak=window.THREE?window.THREE:{...자체 내장 THREE 사본...}` 형태로 "외부 THREE가 있으면
  무조건 그걸 쓰고, 없을 때만 자체 내장 사본으로 대체"하는 로직을 갖고 있는데, 이 프로젝트처럼
  "외부 THREE가 있긴 하지만 불완전"한 조합에서는 그 감지 로직이 속아서 없는 `Timer`를 그대로
  쓰려다 `new Ak.Timer`에서 `TypeError: Ak.Timer is not a constructor`로 죽는다 — 이후
  `ForceGraph3D` 정의 자체가 실패해 3D 그래프 전체가 안 뜬다.
- **범위**: `vendor/*.js`는 2026-07-03(M1)에 커밋된 뒤 한 번도 바뀌지 않았다. M1 HISTORY를 다시
  보니 3D는 "graph-3d.html **생성**" 만 확인됐고 실제로 **열어서 확인**했다는 기록은 없다(2D만
  "D3 인라인 확인"으로 명시) — 이 버그가 **M1 때부터 지금까지 한 번도 실제로 렌더링된 적이
  없었을 가능성**이 있다(A-4, 단정은 안 함 — 이번에 처음 실제 브라우저 실행으로 확인됐을 뿐).
- **수정**: `scripts/build.py`에 `THREE_TIMER_POLYFILL` 상수 추가, `render_3d()`가 `three.min.js`
  로드 직후·`three-spritetext.min.js`/`3d-force-graph.min.js` 로드 전에 삽입한다. 필요한 계약
  (인자 없는 생성자, `update()`가 `this`를 반환해 `.getDelta()` 체이닝 가능)은 추측이 아니라
  `vendor/3d-force-graph.min.js`의 실제 호출부(`new Ak.Timer`, `this.timer.update().getDelta()`)를
  직접 grep해서 그대로 추출했다(A-2). 기존 `THREE.Timer`가 있으면 안 덮어씀(`!window.THREE.Timer`
  가드) — 나중에 애드온 포함 벤더로 바뀌어도 안전.
- **검증(A-1)**: 재빌드 후 브라우저에서 실제 JS 상태 확인 — `window.THREE.Timer`가 `"function"`,
  `window.ForceGraph3D`가 `"function"`(이전엔 `undefined`/에러), `<canvas>` 1개 생성 + 실제 WebGL
  컨텍스트 획득 성공(`webglContextOk:true`), 페이지 본문에 통계(노드73·연결141·연체48)까지 정상
  렌더링됨. 이 프리뷰 도구에서 처음 봤던 콘솔 에러는 **탭에 남아있던 stale 로그**였음을 재확인(같은
  탭에서 재조사 중 새 코드 상태와 무관하게 예전 에러가 계속 보고됨 — 다른 방법으로 상태를 직접
  질의해 확인). M3에서 추가한 빈도 패널도 3D 페이지에서 정상 동작 확인(기간 칩 16개, 클라우드 정상).
  `canvasSize:[0,0]`은 이 프리뷰 도구의 뷰포트 0 한계로 남음(2D의 SVG viewBox 이슈와 같은 종류,
  실제 데스크톱 브라우저에서는 정상 크기).
- **회귀 잠금**: `tests/test_build.py` 신규 3케이스 — 폴리필이 `three.min.js` 다음·
  `3d-force-graph.min.js` 앞에 오는지(순서가 이 버그의 핵심이라 가장 중요), 기존 Timer를 안
  덮어쓰는지, 실제 호출 계약과 일치하는 메서드가 정의됐는지. pytest **72 passed**(69+3).
- 폴백/하드코딩: 없음(계약을 실제 코드에서 추출한 정상적인 호환성 패치).
- 이 발견은 M3 작업 범위 밖의 독립적인 버그 수정이라 별도 IMP/M 태스크 ID 없이 여기 기록한다
  (2026-08-05 `new.py` 버그 수정과 같은 성격).

## 2026-08-05

### 프로젝트 분석 중 발견한 버그 2건 수정 (`new.py`, IMP-003 착수 전 선결)
- 전체 코드 리뷰(요청) 중 실제 실행으로 확인된 결함 2건:
  1. **YAML 인젝션**: `new.py`가 frontmatter를 f-string으로 직접 조립(`term: {term}`)해서 term에
     `": "`(콜론+공백)가 들어가면 `yaml.safe_load`가 mapping으로 오인해 `ScannerError`.
     DeonLv 글 제목이 정확히 이 형태(`test_extract.py`의 실제 기대값 `"...분석: model.fit()..."`)라
     M-Import(IMP-003)가 바로 이 함정에 부딪힐 참이었음.
  2. **빈 slug**: `slug("***")` → `""` → 파일명이 `.md`.
- **수정**: `scripts/new.py` — `build_content()` 신설, `review.py`의 `write_review()`와 동일하게
  `yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, default_flow_style=False)` 사용.
  `slug()`는 빈 결과면 `"untitled"`로 폴백.
- **검증(A-1, H-1)**: 격리된 임시 볼트(scratchpad, 실 vault 미접촉)에서 실제 CLI 실행 —
  콜론 포함 term 생성 → `build.py` 정상 파싱(노드 1, 경고 없음, 이전엔 skip). `***` → `untitled.md` 생성 확인.
  `tests/test_new.py` 신규(회귀 7케이스: slug 3 + YAML 라운드트립 3 + build.py 파싱 통합 1).
  전체 `pytest tests/` **21 passed**(기존 14 + 신규 7).
- 폴백/하드코딩: 없음. 부작용: 신규 생성 노트의 리스트 YAML 스타일이 flow(`[a, b]`)→block(`- a\n- b`)로
  바뀜(review.py가 이미 재기록 시 쓰던 스타일과 통일 — build.py/review.py 파싱에는 영향 없음).
- 범위 밖으로 남긴 것(분석 시점 별도 제안, 미착수): `build.py`/`review.py`/`stats.py`의 frontmatter
  파싱 중복 3벌 통합(`vault.py`), `implementation_todo.md`의 Milestone Map ↔ 상세 테이블 불일치(R0-2).

## 2026-07-06

### 10:11 — M-Import 착수: 계획서 + IMP-001 추출 코어
- 계획서 [plan_M-Import_20260706_1011.md](docs/plans/plan_M-Import_20260706_1011.md) 작성: 소스=로컬 DeonLv 체크아웃
  (네트워크 분리 D-I1), 추출 규칙(term/정의/tags/links 우선순위), dedupe(`_base64`/`.old` 제외), idempotent 노트매핑.
- **IMP-001 `DONE`**: `scripts/extract.py` — 표준 `html.parser`만(의존성 0, I-4). 함수: `parse_post`(og:title→title→h1→
  파일명 폴백, meta description→og:description→h2 폴백 + 200자 트림), `should_skip`(_base64/.old/index), `topic_of`
  (day0527_ml_intro→ml), `date_of`(dayMMDD→날짜, year 파라미터 기본 2026).
- **검증(H-1)**: `test_extract.py` 7개 통과(누적 **14 passed**). 자체검토에서 h2 앵커 `#` 미제거 발견→헤딩도 `_clean` 적용,
  회귀로 잠금(H-4). **실데이터 3글**(day0527_ml_intro·day0511_mysql_btree·day0529_svm) 실제 파싱 → term·topic·
  created·정의 모두 정상(PYTHONIOENCODING=utf-8로 한글 확인).
- 관찰(A-4): term 이 **글 제목 전체**라 그래프 노드로는 장황. 짧은 핵심어 추출은 M-Import-AI(Gemma4) 몫으로 보류.
  h2 에 'CH010511' 등 아티팩트(링크/AI용이라 지금은 미사용). 폴백/하드코딩: **없음**(year 는 파라미터 기본값).
- 다음: `IMP-002`(index.html 범주칩 매핑). 보고서 2종은 M-Import 완료 시점.

## 2026-07-03

### 16:44 — M1 완료: G1 자동 커밋 (commit.py + new/review 통합)
- 계획서 [plan_M1](docs/plans/plan_M1_20260630_1748.md) 기준 M1-002~007 완료. M1 전체 `DONE`(7/7).
- 구현:
  - `scripts/commit.py` 신규 — `is_git_repo()`/`commit(paths, msg, enabled)`. **git 없으면 stderr 경고 1줄 + False**
    (예외 안 삼킴, A-5), **`git add -- <명시경로>` + `git commit -- <paths>`** 로 무관 파일 혼입 방지(H-6).
  - `new.py`: 생성 후 `add(Wnn): <term>` 자동 커밋(기본 ON, `--no-commit`). 생성은 git 무관 성공(D-2).
  - `review.py`: 세션 종료 시 갱신 노트만 `review: N cards` 일괄 커밋. **조기 `q` 종료 처리**(검토한 만큼만).
  - `Makefile`(test 타깃·NOCOMMIT 패스스루)·`README.md`(자동 커밋 절 추가).
- **검증(A-1 실제 실행)**: `pytest` **7 passed**(is_git_repo·비저장소·enabled=False·성공·무변경·명시경로격리·빈경로),
  build 회귀 OK(graph.html 재생성). **H-3 5케이스**(격리 임시 레포): 한글 term `어텐션`·git아닌폴더(안죽음)·
  `--no-commit`·중복거부·`review --all` 조기종료 커밋 — 전부 예상대로. 미추적 노트 안 건드림 재확인.
- 알려진 이슈(A-5): 콘솔 cp949 한글 mojibake(파일·로직은 정상, 표시만), `make` 미설치(python 직접 실행 폴백). 둘 다 후속.
- 보고서 2종: [report_20260703_1644.md](docs/reports/report_20260703_1644.md)(+_easy). 폴백/하드코딩: **없음**.
- 다음: **M-Import**(G4 DeonLv 임포터, 규칙 기반 추출 코어).

### 16:25 — M1 착수: 베이스 승격 + 토대 검증 + git init (첫 코드 작업)
- 사용자 승인("해봐")으로 1단계 시작. keyword-vault(claude 프로토타입)를 루트로 **승격**(복사):
  `notes/`(8노트)·`scripts/`·`templates/`·`vendor/`·`Makefile`·`requirements.txt`·`README.md`·`.gitignore`.
  `dist/`는 빌드 산출물이라 제외(build로 재생성), `prototype/`는 참조용으로 gitignore.
- **스모크 테스트(A-1, 실제 실행)**: Python 3.12.7 + pyyaml 6.0.1 확인. `python scripts/build.py` 정상 →
  **노드 8 / 엣지 10**, `dist/graph.html` 293KB(**D3 인라인 확인 → 오프라인 동작**) + graph-3d.html 생성.
  노드: Attention·Embedding·LSTM·Query-Key-Value·RFM·SHAP·Softmax·Transformer.
  (콘솔 print가 cp949로 mojibake 표시되나 생성 파일은 정상 — A-5. 향후 인코딩 폴리싱 여지.)
- **git init**(M4-001 당겨옴): main 브랜치, 초기 커밋 `c164bac`(30파일, vendor 포함·dist/prototype 제외). 트리 clean.
- 트래커: M1 `DOING`(1/7), M1-001·M4-001 `DONE`, 다음 `M1-002`(commit.py). 폴백/하드코딩: 없음.
- *보고서 2종은 M1 전체(commit.py·--commit 통합) 완료 시점에 작성 예정(R0-3).*

---

## 2026-07-01

### 14:49 — G5 추가: 워크스페이스 하베스터 (변경사항 → 키워드 → 별도 볼트 레포)
- 사용자 제안: 상위 작업폴더를 정하면 내부 프로젝트들의 **변경사항을 감지**하고, 거기서 **키워드를 잡아**
  **별도 키워드-노트 레포**에 **지속 업데이트**하는 기능.
- 그라운딩: 상위 `test_workspace/`에 프로젝트 10개. `jira_for_me`는 git 레포(커밋 `fix: bootstrap TDZ 버그 수정 +
  randomBytes 정적 import` → 키워드 풍부). 다수는 git 미초기화("plain") → 변경감지는 **git 로그 + 파일 폴백** 둘 다 필요.
- 설계: G4를 "임포터 프레임워크"로 승격하고 **소스 하나 추가**(DeonLv 블로그 ∥ 워크스페이스 개발활동, 같은 추출 파이프라인).
  키워드-볼트는 소스와 **분리된 독립 레포**(I-7), **증분 watermark**(I-8).
- 사용자 결정: **하이브리드**(고신뢰 자동 승격 + 저신뢰 인박스) + **인박스 리뷰**(`notes/_inbox/`·`status:new`·`INBOX.md`
  체크리스트로 확인·수정·삭제, `make harvest-apply`로 승격/휴지통). 추가 제안 채택: **중복 병합(KURE 유사도)**·
  **신뢰도 자동승격**·**`harvest:` git 격리**(auto_git_push 재사용 가능).
- 갱신: overview §3.2 **G5**·§5 **I-7/I-8**·§6 마일스톤(**M-Harvest**), 트래커 M-Harvest 6 task·Progress Log, TODO.md, 본 HISTORY.
  코드 변경 없음. 폴백/하드코딩 사용: 없음.

### 11:25 — Layer 1 임베딩 재확인 + 정정 (KURE-v1 유지, EmbeddingGemma 제외)
- 사용자 요청으로 KURE-v1 최신성 재조사. 모델 카드 확인: base **BGE-M3**, **0.6B**, 8192 컨텍스트, **MIT**, 2024 출시,
  **KURE-v2/후속 없음** → 한국어 특화 1순위 유지(사용자 가정 성립).
- **뉘앙스(A-4)**: KURE-v1은 2024 모델. 범용 다국어 최신 **Qwen3-Embedding**(Apache 2.0, MTEB 다국어 상위, 0.6B/4B)이
  실데이터에선 앞설 수 있는 도전자 → 확정 전 A/B 필요.
- **정정(A-5)**: 앞서 경량 대안으로 적은 **EmbeddingGemma-300M은 한국어 검색 점수 매우 낮음**(HF 공식 토론) → 한국어 부적합.
  경량/대안을 **BGE-M3 / Qwen3-Embedding-0.6B**로 교체.
- **정정된 Layer 1**: 1순위 KURE-v1 / 도전자 Qwen3-Embedding 0.6B·4B / 폴백 BGE-M3. 최종은 IMPAI-002/004 A/B.
- 갱신: `report_20260701_1046.md` §6c(재확인·정정·출처), overview G4 결정줄, 트래커 M-Import-AI 주석·IMPAI-002, TODO.md, 본 HISTORY. 코드 변경 없음.

### 11:10 — 생성 모델 정정 (Qwen3 4B → Gemma 4 E4B)
- 사용자 지적으로 재조사: 직전 Layer 2 추천 "Qwen3 4B"가 한 세대 구식이었음(A-5 정정). 현행 최신 세대는
  **Gemma 4**(2026-04-02, **Apache 2.0**, Gemini 3 연구 기반)와 Qwen 3.5/3.6.
- **정정 결정**: Layer 2(정의 초안) 기본 = **Gemma 4 E4B**(4.5B 유효/8B 총, 128K, **텍스트+이미지+오디오**,
  Apache 2.0) — DeonLv 스크린샷 캡션 보너스. **한국어 텍스트 대안 = Qwen 3.5/3.6 4B**(소스들이 CJK 출력은
  Qwen 우위로 평가). 최종은 IMPAI-004 소규모 A/B. **Layer 1(범주 분류·연결)은 KURE-v1 그대로** — Gemma 4는 생성 LLM이라 임베딩을 대체하지 않음.
- 갱신: `report_20260701_1046.md` §6b(추가 정정·출처), overview G4 결정줄, 트래커 M-Import-AI 주석·IMPAI-003, TODO.md, 본 HISTORY. 코드 변경 없음.

### 10:46 — G4 설계(DeonLv 임포터 + 로컬 모델) + 모델 리서치
- 사용자 저장소 [roroblack/DeonLv](https://github.com/roroblack/DeonLv) 분석: GitHub Pages 학습 블로그,
  고유 글 **56개**(+`_base64` 36·`.old` 1 중복). 각 글에 `og:title`·`meta description`·`CH 01~08` 헤딩 등
  구조화 메타. `index.html`에 **범주 칩 존재**(일자31·회고10·실습7·기타4). "선택한 범주별 표시"는
  keyword-vault **기존 태그 필터**에 이 범주/주제를 태그로 실어 그대로 구현 가능 → **feasible** 결론.
- **웹 리서치**로 로컬 모델 선정(2026-07 스냅샷): 범주 분류·연결(Layer 1)=**KURE-v1**(한국어 특화,
  경량 대안 EmbeddingGemma-300M) / 정의 초안(Layer 2, 옵션)=**Qwen3 4B**(Ollama). 전부 **로컬**이라
  file-over-app(R0-5) 유지. 보고서 2종: [report_20260701_1046.md](docs/reports/report_20260701_1046.md)(+_easy).
- 설계 반영: overview에 **G4** 이식 항목 + **I-6**(모델은 옵션 보강 레이어) 추가, 마일스톤 개요에
  **M-Import**(규칙 기반)·**M-Import-AI**(모델 옵션) 삽입. 트래커에 두 마일스톤 9개 task 추가.
- 사용자 지시 반영: 루트 **[TODO.md](TODO.md)** 신설 — 작업할 사항을 체크리스트로 누적·체크하며 진행.
  RULE §4에 규칙 추가(TODO.md는 상시 러닝 체크리스트, `implementation_todo.md`는 상세 트래커).
- **상태**: G4 설계·리서치 `DONE`. 코드 변경 없음. 폴백/하드코딩 사용: 없음.

---

## 2026-06-30

### 17:48 — 프로젝트 거버넌스 도입 + 통합 계획 수립 (M0)
- 프로젝트 현황 분석: `prototype/`에 두 후보(claude/keyword-vault, manus/keyword_dictionary) 존재.
  베이스로 **claude/keyword-vault** 채택 결정(file-over-app·키워드=파일·`[[링크]]`·SM-2·D3 인라인 그래프).
  manus에서 **자동 git 커밋·주간 롤업·워드클라우드**를 이식 대상으로 선정. 상세 비교는
  [docs/init_plans/integration_overview.md](docs/init_plans/integration_overview.md).
- Modulyth 컨벤션을 차용해 거버넌스 체계 도입:
  - [RULE.md](RULE.md) 생성 — 절대규칙(R0-1~R0-5, file-over-app 승격), 할루시네이션 방지(A-1~A-6),
    하네스 기법(H-1~H-7), 보고서 2종, 폴백 정책, 체크리스트.
  - [HISTORY.md](HISTORY.md) 생성(본 파일).
  - `docs/{init_plans,plans,reports,todo_list}/` 구조 생성.
- 통합 계획서 작성: [docs/plans/plan_M1_20260630_1748.md](docs/plans/plan_M1_20260630_1748.md).
  진행 추적판: [docs/todo_list/implementation_todo.md](docs/todo_list/implementation_todo.md).
- **상태**: M0(거버넌스·계획) `DONE`. 코드 통합(M1~)은 미착수 — 계획서 승인 후 진행.
- 검증: 문서 생성만 수행, 코드 변경 없음. 폴백/하드코딩 사용: 없음.
### 키워드 중심 그래프 (사용자 요청: "LLM 노드 클릭 → 관련 자료 전부 보기")

- **배경**: 사용자가 실사용 중 "지금 그래프는 노트 제목이 노드인데, 내가 원한 건 'LLM' 키워드 노드를
  클릭하면 관련 프로젝트·글이 다 나오는 그림이었다. 지금처럼 보여줄지 내가 말한 것처럼 보여줄지
  옵션으로 골라야 하지 않겠냐"고 명확히 요청. 조사 결과 기존 `tags:` frontmatter가 너무 희박함(볼트
  73노트에서 distinct 태그 51개 중 38개가 노트 1개에만 붙음 — 예: "llm" 태그가 2개 노트에만 있는데
  실제 LLM 다루는 노트는 7개 이상)을 확인, 태그 백필이 먼저 필요하다고 판단.
- **설계 실측(Claude)**: 본문 전체(위키링크 섹션 포함)를 스캔하는 naive 방식은 실패로 확인 —
  `## 연결`/`## 관련 (자동)` 섹션의 위키링크 텍스트(다른 노트의 제목)를 본문 내용으로 잘못 집계해
  "llm" 태그가 2→21개로 폭증, 그중 다수가 완전히 무관(MySQL/크롤링 노트 등). 제목+`## 정의` 섹션만
  스캔하도록 범위를 좁히자 2→5개로 정밀해짐(전부 육안 검증상 타당). 임베딩 centroid 보완도 "llm"
  하나로 실측(시드 5개 0.755~0.834, 관련 노트 0.643~0.663, 일반 ML/DL 꼬리 0.60대)해 `0.65`를
  임계값 후보로 제시.
- **구현(Codex CLI, 설계 문서 기반 위임)**: `scripts/keywords.py` 신설 — 규칙 기반 백필(제목/정의
  스코프, alias 매핑, 관리용 태그(`일자`/`회고`/`실습`/`기타` 등) 제외) + 임베딩 centroid 보완
  (`KEYWORD_EMBED_THRESHOLD=0.65`, 시드 2개 이상인 키워드만). `build.py`에 `build_keyword_graph()`
  (태그≥2개 노트만 키워드 노드로) + 2D/3D `graphModeToggle` 버튼(노트 중심 ↔ 키워드 중심 완전 전환,
  겹쳐 보여주지 않음). Codex 환경은 KURE-v1 다운로드가 막혀(`WinError 10013`) 규칙 기반만 실 볼트에
  적용(22개 파일, 태그 25개, llm 2→5)하고 임베딩 보완은 못 함.
- **Claude가 이어받아 발견·수정한 버그 3건** (전부 실 브라우저/실 볼트 검증으로 발견 — 정적 리뷰만
  으론 못 잡았을 것들):
  1. **임베딩 보완이 너무 광범위**: "llm"/"react"/"transformer"처럼 좁은 개념은 1~4%만 추가했지만
     "ml"/"dl"/"nlp"/"numpy" 같은 넓은 우산 개념은 같은 0.65 임계값에서 18~49%(13~36개 노트)를
     쓸어담음 — vault 대부분이 ML/DL 관련이라 centroid가 변별력을 잃음. `mysql`(5개 추가)과
     `numpy`(13개 추가) 사이 자연스러운 gap을 근거로 `max_embed_additions=8` 상한 신설 — 초과하는
     키워드는 임베딩 보완 전체를 스킵(부분 적용은 상위 N개를 임의로 자르는 것이라 더 자의적).
     상한 적용 후 재실측: 116개 추가 → 11개로 정밀화, 전부 육안 검증상 타당(예: "numpy" 노트에
     "mysql" 태그가 붙은 건 그 노트가 실제로 "크롤링/DB로 모은 데이터"를 다룬다고 정의부에 명시돼
     있어 타당).
  2. **키워드 모드 토글이 실제로는 깨져 있었음**: `ns`(시뮬레이션에 넣는 노드 집합)를 키워드 노드만
     으로 채워서, 키워드↔노트 bipartite 엣지가 가리키는 노트가 노드 집합에 없어 `d3.forceLink`가
     "node not found"로 즉시 예외를 던짐(2D)/`Graph.graphData()`가 `n.count`/`n.degree` 없는 노트에
     NaN 크기를 매김(3D). 실 브라우저에서 토글 버튼을 실제로 클릭해보고서야 발견 — 정적 코드 리뷰
     만으론 놓쳤다. `ns`를 키워드 노드 + 키워드에 실제로 연결된 노트만 필터링한 합집합으로 수정,
     2D는 키워드/노트를 `d.keyword` 플래그로 구분해 별도 shape(사각형/원)로 렌더링하도록 재작성.
  3. **관리용 태그가 키워드 노드로 새어나옴**: `build_keyword_graph()`가 `keywords.py`의
     `MANAGEMENT_TAGS`(일자/회고/실습/기타 등) 제외 목록을 공유하지 않아 "키워드:일자" 같은 죽은
     노드가 생성됨 — 같은 상수를 재사용해 제거.
  4. (사소) 토글 시 사이드바 통계(`#s-n`/`#s-e`)가 갱신 안 돼 키워드 모드에서도 "노드 73/연결 263"
     처럼 노트 모드 숫자가 그대로 남아있던 것도 함께 수정.
- **최종 실 볼트 검증**(Claude, 실 브라우저 + 강제 재빌드): 태그 백필 총 33개 노트/36개 태그
  추가(Codex 규칙 22 + Claude 임베딩보완 11), llm 2→8개 연결. 키워드 그래프 = **12 키워드 노드 /
  68 엣지**(관리용 태그 제외 후). 실 브라우저에서 토글→"llm" 클릭→"노트 8개" 정상 표시, 콘솔 에러
  0건, 사이드바 통계 정상 갱신 확인. pytest 191 passed(신규 5케이스: 임베딩 상한 1, 관리태그 제외 1,
  기존 3).
- **알려진 한계(A-5, 숨기지 않음)**: `KEYWORD_EMBED_THRESHOLD=0.65`와 `max_embed_additions=8`은
  둘 다 "llm" 계열 실측 위주로 보정됨 — 다른 도메인/키워드에 그대로 일반화된다는 보장은 없음.
