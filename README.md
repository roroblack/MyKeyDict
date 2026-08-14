# Keyword Vault

학습한 키워드를 마크다운으로 기록하고, 연결을 네트워크 그래프로 시각화하며,
SM-2 간격 반복으로 복습을 강제하는 개인 사전.
**어떤 외부 서비스가 종료돼도 영원히 혼자 돌도록** 설계했다.

## 설계 철학: file over app

Obsidian 의 CEO 가 말한 "file over app" 을 그대로 따른다 — 오래 남을 디지털 산출물은
네가 통제하는 파일이어야 하고, 개방 포맷이어야 한다. 그래서:

- **데이터**: 순수 마크다운(YAML frontmatter). Obsidian·VS Code·메모장 등 어디서나 열린다.
- **시각화**: D3.js·Three.js 를 `graph.html`/`graph-3d.html` 에 **인라인 임베드**(번들은
  `vendor/`에 커밋해서 보관 — 빌드 시점에 CDN에서 받아오지 않는다). 완성된 HTML은 그 자체로
  독립적이라 **CDN·인터넷 접속이 전혀 필요 없다** — `dist/graph.html` 파일 하나만 있으면 10년
  뒤에도 브라우저로 열린다(실제로 네트워크 요청 0건임을 확인함, M4-002).
- **로직**: Python 표준 라이브러리 + PyYAML 뿐(핵심). 빌드 도구·프레임워크 없음.

## Obsidian 에서 카피한 것 / 안 한 것

Obsidian 은 closed-source(상업 라이선스 보유)다. 그래서 경계를 둔다.

| 카피함 (공개 패턴·데이터 포맷) | 카피 안 함 (저작권·상표) |
|---|---|
| 마크다운 vault 구조 | Obsidian 앱 UI 코드 |
| `[[위키링크]]` 문법 | Obsidian 로고·아이콘 에셋 |
| 자동 백링크 | 정확한 테마 픽셀 복제 |
| 그래프 뷰(force-directed) | Sync·Publish 등 유료 서비스 |
| SM-2 간격 반복(공개 알고리즘) | |

라이트 테마는 Obsidian "느낌"을 참고하되 픽셀 복제가 아닌 자체 구현이다.

## 폴더 구조

```
keyword-vault/
├── notes/2026/W26/*.md   # 연/주 단위 키워드 노트
│              └── _index.md  # 주간 롤업(G2, 파생 산출물) — make rollup 으로 생성
│         └── _inbox/*.md # M-Harvest 스테이징(status:new, 그래프·복습에서 자동 제외)
├── .harvest/state.json   # M-Harvest watermark(소스별 마지막 처리 커밋)
├── .journal/YYYY-MM-DD.md # 데일리 스크래치 메모(로컬 전용, git 제외)
├── .trash/harvest/*.md   # M-Harvest 미승격(harvest-apply 미체크) 보관 — 삭제 아님, git 이력에 남음
├── .review_log.jsonl     # 복습 이력(append-only) — 그래프 히트맵 패널이 소비. review.py 도입 이후만
├── INBOX.md              # M-Harvest 검토 체크리스트 (파생 산출물)
├── scripts/
│   ├── new.py            # 키워드 노트 생성
│   ├── build.py          # 단일 HTML 그래프 빌드 (D3 인라인)
│   ├── review.py         # 복습 큐 (SM-2)
│   ├── stats.py          # 주/월/연 집계 + 주간 롤업(G2) 생성
│   ├── commit.py         # G1 공용 git 커밋 헬퍼
│   ├── vault.py          # 공용 파싱 헬퍼(frontmatter/slug/마감일) — 위 스크립트들이 공유
│   ├── extract.py        # M-Import: DeonLv 글/index.html → 필드 추출 (의존성 0)
│   ├── notegen.py        # M-Import: 추출된 필드 → 노트 파일 생성(idempotent+dedupe)
│   ├── import_deonlv.py  # M-Import CLI (extract+notegen 오케스트레이션, --enrich 플래그)
│   ├── enrich.py         # M-Import-AI(옵션): KURE-v1 로컬 임베딩 + x600 Ollama 원격 생성
│   └── harvest.py        # M-Harvest: git 로그 스캔 → notes/_inbox/ 스테이징, --apply로 승격/휴지통
├── vendor/d3.min.js      # D3 번들 (git 에 커밋 → 영속성 보장)
├── templates/keyword.md
├── sources/              # 임포트 소스 체크아웃(clone 대상, .gitignore)
├── requirements.txt      # 핵심 의존성(pyyaml)
├── requirements-ai.txt   # 옵션 의존성(M-Import-AI Layer 1, 기본 설치엔 없음)
└── dist/graph.html       # 빌드 산출물 (단일 파일, .gitignore)
```

주 단위는 폴더(`YYYY/Wnn`), 월/연 단위는 `stats.py` 자동 집계로 관리한다.
ISO 주차가 월 경계를 걸치므로 월 폴더를 따로 두지 않는다.

## 키워드 노트 포맷

```yaml
---
term: Attention            # 노드 ID (유일)
aliases: [어텐션]
created: 2026-06-30
tags: [transformer, nlp]   # 첫 태그가 노드 색상
links: [Transformer, Softmax]  # frontmatter 참조 → 엣지
review: {last: 2026-06-30, interval: 1, ease: 2.5, reps: 0}
---
## 정의
한 줄 정의.

## 연결
- [[Transformer]] 의 핵심 연산이다.   # 본문 위키링크도 엣지가 된다
```

링크는 두 방식 모두 인식한다: frontmatter `links` + 본문 `[[위키링크]]`.
`[[Term|표시이름]]` 형태로 표시 텍스트를 바꿀 수 있다.

## 명령

```bash
make new T="Gradient Descent" TAGS=optimization LINKS=Backprop  # 이번 주 폴더에 생성 + 자동 커밋
make build      # dist/graph.html 갱신 (브라우저로 열기)
make review     # 오늘 마감 키워드 복습 (0-5 평가 → 다음 복습일 자동 기록) + 자동 커밋
make list       # 복습 마감 목록만
make stats      # 주/월/연 추가량 + 복습 상태
make test       # 단위 테스트 (commit.py 등)
make save M="add(W26): ..."   # build + git commit (일괄 저장)
make import SRC=sources/DeonLv          # DeonLv 노트 임포트 (아래 §임포터 참조)
make import-fetch                        # DeonLv 소스 clone/pull (네트워크 필요)
make rollup     # 주차별 _index.md 갱신 (아래 §주간 롤업 참조)
make harvest PROJECT=MyKeyDict SRC=. DRYRUN=1   # 워크스페이스 하베스터 미리보기 (아래 §M-Harvest 참조)
make harvest-apply DRYRUN=1     # INBOX.md 체크 반영 미리보기
make journal                     # 오늘의 데일리 저널 파일 생성/경로 확인 (아래 §데일리 노트 참조)
make journal-harvest DRYRUN=1    # 저널 새 불릿을 인박스 후보로 미리보기
make relink DRYRUN=1 # 볼트 전체 의미 연결 미리보기 (파일 안 씀)
make keywords DRYRUN=1 # 키워드 태그 자동 보강 미리보기 (파일 안 씀)
```

(make 없이) `python scripts/build.py` 처럼 직접 실행해도 된다.

## 사용 시나리오 (처음부터 끝까지)

**1. 첫 설치**
```bash
git clone <이 저장소>
pip install pyyaml
```

**2. 매일 쓰는 흐름 — 배우고, 보고, 복습한다**
```bash
make new T="Gradient Descent" TAGS=optimization LINKS=Backprop   # 배운 걸 노트로 (자동 커밋)
make build                                                        # dist/graph.html 갱신
# → 브라우저로 dist/graph.html 열어서 방금 추가한 노드 확인

make review                                                        # 오늘 마감된 걸 복습 (자동 커밋)
make rollup                                                        # 이번 주 뭘 배웠는지 요약 (자동 커밋)
```
`new`·`review`·`rollup` 전부 기본으로 자동 커밋한다 — 손으로 `git add`/`commit` 안 해도 된다.
매주 한 번씩 `make stats`로 전체 추이를 훑어보면 된다.

**3. (선택) 외부 학습 블로그 한 번에 임포트**
```bash
make import-fetch                          # 소스 clone
make import SRC=sources/DeonLv DRYRUN=1     # 뭐가 생길지 미리보기
make import SRC=sources/DeonLv              # 실제 생성 + 자동 커밋
make build                                  # 그래프에 반영
```

**4. (선택, 옵션) 로컬 AI로 더 보강**
```bash
pip install -r requirements-ai.txt
make import SRC=sources/DeonLv ENRICH=both  # 범주·연결 자동 추론 + term 축약
# term이 바뀌었으면 자동 커밋이 꺼져 있다 — 결과를 확인한 뒤 직접 git add/commit
```

## 자동 커밋 (G1)

`new` 와 `review` 는 **기본으로 결과를 자동 git 커밋**한다(manus 프로토타입의 편의성을 이식).

- `new` → `add(Wnn): <term>`,  `review` → `review: N cards` 메시지로 커밋.
- **명시한 노트 경로만** 커밋한다(무관 파일 안 건드림).
- **git 저장소가 아니거나 git 이 없어도** 노트 생성·복습은 정상 동작하고, 커밋만 건너뛰며 경고를 남긴다.
- 자동 커밋을 끄려면: `make new T="..." NOCOMMIT=1` 또는 `python scripts/new.py "..." --no-commit`.

## 복습 (SM-2)

`review.py` 가 오늘 마감 키워드를 뽑는다. 회상 품질을 입력하면 다음 복습일이 정해진다.
`0` 모름 · `3` 어렵게 기억 · `4` 기억 · `5` 즉시. 3 미만이면 interval 이 1일로 리셋되고,
`review.lapses`(Anki의 leech 카운터에 해당)가 1 늘어난다 — 절대 리셋 안 되고 계속 누적된다.

노트 frontmatter에 선택적으로 `priority` 정수(기본값 0)를 지정할 수 있다. 마감된 카드끼리
`due_in - priority` 순으로 정렬하므로, priority가 높은 중요한 카드가 먼저 나온다.

**복습 이력**: 매 복습을 `.review_log.jsonl`(루트, append-only)에 한 줄씩 남긴다 — frontmatter의
`review.last`는 가장 최근 한 점만 남기고 덮어써지므로, "언제 얼마나 복습했는지" 누적 이력은 이
로그가 유일한 소스다. **이 파일이 생기기 이전 복습 기록은 소급 복원할 수 없다.** `build.py`가 이
로그를 집계해 그래프 사이드바의 **복습** 패널에 최근 16주 히트맵(GitHub 기여도 그래프 스타일)과
`lapses > 0`인 "골칫거리 노트" 목록(자꾸 틀리는 카드 — 클릭하면 그래프에서 바로 포커스)을 보여준다.

## 재연결 (relink)

`relink.py`는 `term + ## 정의`를 KURE-v1 임베딩해 볼트 전체의 의미상 가까운 노트를 다시 연결한다.
기존 topic 연결과 사람이 만든 링크는 존중하고, 새 연결은 frontmatter가 아니라
`<!-- relink:start -->`/`<!-- relink:end -->` 사이의 `## 관련 (자동)` 본문 구간에 양쪽 노트 모두 쓴다.
구간은 매번 재계산해 교체하므로 idempotent이며, 임베딩 모델이 없으면 아무것도 쓰지 않고 종료한다.

```bash
python scripts/relink.py --dry-run       # 실제 변경 없이 연결 후보만 확인(권장)
python scripts/relink.py --no-commit      # 확인 후 본문 반영, 자동 커밋 없음
make relink DRYRUN=1
```

## 주간 롤업 (G2)

`make rollup`을 돌리면 각 주차 폴더에 `_index.md`가 생긴다 — 그 주에 추가한 키워드 목록(태그 포함)과
그 키워드들의 **현재**(오늘 기준) 복습 상태를 한눈에 보여준다. GitHub나 Obsidian에서 `notes/2026/W26/`
폴더를 열면 바로 보인다.

- **파생 산출물**이다 — 데이터의 원본은 여전히 키워드 노트뿐이고, `_index.md`는 언제 지워도 `make
  rollup`으로 다시 만들 수 있다(직접 편집하지 말 것).
- `new.py`/`import_deonlv.py`가 만드는 노트와 달리 **매번 덮어쓴다**(idempotent-skip 아님) — 사용자가
  손대는 파일이 아니라서다.
- 기본으로 자동 커밋(`rollup: N weeks`). `make rollup NOCOMMIT=1`로 끌 수 있다.
- "그 주에 추가한 키워드"만 다룬다. "그 주에 실제로 복습한 이력"은 이 인덱스의 범위 밖이다(복습
  상태는 항상 "지금 기준"). 복습 이력 자체는 `.review_log.jsonl`에 쌓이고 그래프의 **복습** 패널
  (히트맵)에서 보여준다 — 다만 `_index.md`가 그 로그를 소비하진 않는다.

## 그래프 사용법

검색창은 `tag`, `due`, `ease`, `lapses`, `reps`, `degree` 필드의 비교식(`>`, `<`, `>=`, `<=`)과 태그 조건을 지원한다. 예를 들어 `tag:ml ease<2`처럼 공백으로 묶으면 모든 조건을 만족하는 노드만 남는다.

`build` 하면 두 파일이 생긴다. 우상단 링크로 서로 오간다.

**2D (`dist/graph.html`)**
- 노드 크기 = 연결 수 / 테두리 색 = 복습 상태(빨강 연체·노랑 임박·초록 여유)
- 노드 클릭 = 인접 강조 + 정의 + **백링크** 표시
- 본문 `[[위키링크]]` 클릭 = 해당 노드로 이동 / 상단 검색·태그 칩 필터

**3D (`dist/graph-3d.html`)** — 회전해서 보는 버전
- 드래그 = 회전 / 스크롤 = 줌 / 우클릭 드래그 = 이동
- 노드 클릭 = 카메라 포커스 + 우측 패널에 정의·백링크
- 노드 색 = 태그(클러스터), 복습 상태는 클릭 시 배지로 표시
- Three.js 기반(`vendor/three.min.js`·`three-spritetext.min.js`·`3d-force-graph.min.js`)도
  전부 인라인 번들 → 인터넷 불필요

**빈도 시각화 (G3)** — 사이드바 상단의 **"빈도"** 버튼(2D·3D 둘 다). 누르면 오버레이 패널이 뜬다.
- **기간 칩**(전체/연/월/주)을 실제 데이터에서 자동으로 만든다. 클릭하면 그 기간으로 범위를 좁힌다.
- **태그 클라우드**: 그 기간에 등장한 태그를 빈도(글자 크기)로 보여준다. 클릭하면 사이드바의 태그
  필터와 완전히 같은 방식으로 그래프에 적용된다.
- **키워드 클라우드**: 연결 수(degree)를 "빈도" 대신 써서 크기를 정한다 — 노드 ID(=term)는 유일해서
  문자 그대로의 반복 횟수는 항상 1이라, 대신 "얼마나 중심적인 키워드인가"를 보여준다. 클릭하면 그
  노드로 포커스 이동.
- 외부 워드클라우드 라이브러리 없이 순수 flex-wrap + font-size로 구현했다(의존성 0 유지).

**복습 히트맵** — 사이드바 상단의 **"복습"** 버튼(2D·3D 둘 다).
- **히트맵**: 최근 16주를 GitHub 기여도 그래프 스타일(요일×주)로 보여준다. 칸에 마우스를 올리면
  그날 복습 횟수. `.review_log.jsonl`을 build.py가 집계한 것 — 이 로그가 생기기 전 복습은 안 잡힌다.
- **골칫거리 노트**: `review.lapses`(회상 품질 0~2를 준 횟수, 절대 안 줄어듦)가 1 이상인 노트를
  많이 틀린 순으로 나열한다. 클릭하면 그 노드로 포커스 이동 — Anki의 leech 카드 개념을 가져온 것.

**키워드 중심 그래프** — 사이드바 상단의 **"키워드 중심"** 버튼(2D·3D 둘 다)으로 노트 중심 ↔
키워드 중심 뷰를 완전히 전환한다(둘을 겹쳐 보여주지 않음).
- 키워드 노드는 2개 이상의 노트에 붙은 태그만(1개짜리는 죽은 노드라 제외), 관리용 태그(일자/회고/
  실습/기타 등)도 제외.
- 키워드 노드 클릭 = 그 키워드가 붙은 노트 목록이 상세 패널에 표시, 그래프에서도 하이라이트.
- `make keywords`(또는 `python scripts/keywords.py`)로 노트 제목/`## 정의` 섹션을 스캔해 태그를
  자동 보강한다(본문 전체나 위키링크 섹션은 스캔 안 함 — 다른 노트 제목이 오염원이 될 수 있어서).
  임베딩 모델을 쓸 수 있으면 유사도 기반 보완도 함께 수행한다.

**노드 군집(연결 성분) 오오라** — 서로 연결된 노드 뭉치마다 연한 색 오오라가 배경에 표시된다.
- **2D**: 줌아웃해서 군집 전체가 화면에 다 들어와 있을 때 그 오오라를 클릭하면 그 군집만 확대해서
  보여주고, 상세 패널에 그 군집의 주요 태그(top5)·날짜 범위·노트 목록이 뜬다. 아직 화면에 다 안
  들어와 있으면 확대 없이 정보만 표시.
- **3D**: 카메라가 일정 거리 이상 멀어지면(레이아웃 평균 반경의 3배) 반투명 구 형태로 나타난다.
  클릭하면 그 군집으로 카메라가 이동하고 2D와 동일한 특징 패널이 뜬다.

**⚙ 설정 패널** — 사이드바 상단의 **"⚙ 설정"** 버튼(2D·3D 둘 다, 빈도/복습과 같은 오버레이 패턴).
- **시작 화면**: 페이지를 처음 열었을 때의 화면 — "전체보기"(기본, 전체 그래프가 한눈에) 또는
  "최근 작업 노드"(`created`가 가장 최근인 노트로 확대). `localStorage`에 저장돼 다음에도 유지.
- **군집 간격**: 서로 다른 노드 군집(연결 성분) 사이 거리 — 좁게/보통(기본)/넓게. 바꾸면 그래프가
  바로 다시 배치된다.
- **고립 노드**: 어느 군집에도 안 속한 노드(그래프에서 점선 테두리로도 구분됨) 목록. 클릭하면
  바로 그 노드로 이동한다.

## MyKeyDict Web — 누구나 자기 저장소로 (M-Web)

`web/`은 이 그래프 뷰어를 **다른 사람도 자기 GitHub 저장소로 쓸 수 있게** 만든 정적 웹 앱이다.
서버가 없다 — 브라우저가 GitHub API와 직접 통신하고, 그래프 구성(파싱·엣지·연결 성분 계산)도 전부
브라우저 안에서 일어난다. 우리 쪽 서버·DB는 어떤 데이터도 보지 않는다.

**쓰는 법**:
1. 이 저장소의 `notes/` 폴더 구조(YAML frontmatter + `## 정의`/`## 연결` 섹션)를 쓰는 자기 GitHub
   저장소를 준비한다(이 프로젝트를 fork하거나, 같은 구조로 직접 만들어도 된다).
2. 배포된 `index.html`을 열고 `owner/repo`를 입력한다. **공개 저장소면 그걸로 끝** — 아무 토큰 없이
   바로 연결된다(단, GitHub 비인증 API 한도가 시간당 60회라 노트가 많으면 중간에 막힐 수 있다).
3. 비공개 저장소거나 더 넉넉한 한도가 필요하면 GitHub에서 **fine-grained personal access token**을
   발급한다:
   - GitHub → Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token
   - **Repository access**를 대상 저장소 하나로만 좁힌다(전체 저장소 접근 금지)
   - **Permissions → Contents**를 **Read-only**로만 준다(쓰기 권한 불필요)
   - 발급된 토큰을 `index.html`의 PAT 입력창에 붙여넣는다 — 이 브라우저의 `localStorage`에만
     저장되고 어떤 서버로도 전송되지 않는다(코드는 `web/github-client.js` 참고, 검증 가능).
4. "그래프 보기"를 누르면 실제 그래프(`graph.html`)로 이동한다. 임베딩이 필요한 기능(relink 자동
   연결, keywords 태그 백필)은 각자 로컬에서 `python scripts/relink.py`/`scripts/keywords.py`를
   먼저 돌려 그 결과를 저장소에 커밋해둬야 보인다 — 웹 앱은 그 결과를 읽기만 하고, 임베딩 자체는
   실행하지 않는다.

**구조**: `web/vault.js`가 `scripts/vault.py`를, `web/build-graph.js`가 `scripts/build.py`의
`build_graph`/`build_keyword_graph`를, `web/graph-2d.js`/`graph-3d.js`가 실제 D3/Three.js 렌더링
코드를 그대로 포팅한 것이다 — 후자 둘은 `scripts/build.py`가 정적 `dist/graph.html`을 만들 때도
**같은 파일**을 읽어서 쓴다(따로 유지보수 안 함).

## 임포터 (M-Import: DeonLv)

외부 학습 블로그([roroblack/DeonLv](https://github.com/roroblack/DeonLv))의 글을 규칙 기반으로
파싱해 노트를 생성한다. **모델 없이**(html.parser만, 의존성 0) — 로컬 AI 보강은 별도 M-Import-AI.

```bash
make import-fetch                         # sources/DeonLv 로 clone/pull (네트워크 필요)
make import SRC=sources/DeonLv DRYRUN=1    # 미리보기 — 파일 안 씀
make import SRC=sources/DeonLv             # 실제 생성 + 자동 커밋(import(deonlv): N notes)
make import SRC=sources/DeonLv OVERWRITE=1 NOCOMMIT=1
```

- `--src` 아래를 재귀적으로 순회한다 — 소스 폴더 구조(현재는 `.blog/<topic>/*.html`)가 바뀌어도 그대로 동작.
- 범주(회고/일자/실습/기타)는 소스 루트 `index.html`의 칩에서 가져온다. `index.html`에 없는 글은
  범주 없이 주제 태그만 붙는다(임의로 기본 범주를 씌우지 않음).
- **idempotent**: 이미 있는 노트는 기본적으로 건드리지 않는다(`OVERWRITE=1`이면 덮어씀).
- **dedupe**: 서로 다른 두 term이 같은 파일명(slug)으로 겹치면 첫 글만 쓰고 나머지는 경고와 함께 건너뜀.
- 소스는 읽기만 한다 — `sources/`는 `.gitignore`(볼트 저장소에 남의 콘텐츠를 넣지 않음).

## M-Import-AI (로컬 모델 보강, 옵션)

임포트 시 **한 번만** 실행하는 선택적 보강 레이어. 기본 임포터·뷰어는 이거 없이도 완전히 동작한다
(I-6) — 안 켜면 지금까지와 똑같다. 클라우드 API는 안 쓴다(R0-5) — 전부 로컬/개인 소유 하드웨어.

```bash
pip install -r requirements-ai.txt   # Layer 1(임베딩)에만 필요, 기본 설치엔 없음(§의존성)
python scripts/import_deonlv.py --src sources/DeonLv --enrich embed   # Layer 1만
python scripts/import_deonlv.py --src sources/DeonLv --enrich llm     # Layer 2만
python scripts/import_deonlv.py --src sources/DeonLv --enrich both    # 둘 다
```

- **Layer 1(임베딩, `--enrich embed`)** — [KURE-v1](https://huggingface.co/nlpai-lab/KURE-v1)(한국어
  특화, 0.6B, 이 머신 **CPU**에서 로컬 실행, GPU 불필요). 두 가지 일을 한다: ① `index.html`에
  범주칩이 없는 글에 범주를 추론(가장 가까운 범주의 **centroid**와 비교 — 최근접이웃 방식은 노이즈에
  약해서 실측 후 바꿈), ② topic 토큰이 달라도 의미상 가까운 글을 자동으로 `[[링크]]`. 결과가
  결정적(같은 입력 → 같은 결과)이라 자동 커밋을 막지 않는다.
- **Layer 2(생성, `--enrich llm`)** — Gemma 4 E4B. 이 프로젝트 환경엔 GPU가 없어서, **사용자 소유
  GPU 워크스테이션(x600)의 Ollama**를 SSH 터널로 호출한다:
  ```bash
  ssh -f -N -L 11434:127.0.0.1:11434 x600   # 미리 열어둘 것 — enrich.py 가 스스로 만들지 않음
  ```
  긴 글 제목을 그래프 노드용 짧은 한국어 키워드로 축약하고, 원제목은 `aliases`로 보존한다.
  **비결정적 출력이라 term을 실제로 바꾸면 자동 커밋을 강제로 끈다** — 결과를 사람이 검토(생성
  아티팩트가 섞일 수 있다 — 실제로 "결정트리"가 "결정트"로 잘리는 사례가 있었다)한 뒤 직접
  커밋해야 한다(I-6).
- **강등**: 모델·터널·네트워크가 없으면 예외 없이 조용히 Layer 0(규칙 기반) 결과 그대로 진행한다.
  `--enrich` 자체를 안 주면 이 레이어는 아예 관여하지 않는다.

## 데일리 노트 (journal)

짧은 스크래치 메모는 루트의 `.journal/YYYY-MM-DD.md`에 `- ` 불릿으로 적는다. 파일을 만들고
경로만 출력하려면 `make journal`을 실행한다. 에디터는 자동으로 열지 않는다.

```bash
make journal-harvest DRYRUN=1  # 새 불릿 후보 미리보기
make journal-harvest           # notes/_inbox/에 스테이징 + INBOX.md 갱신
make journal-harvest NOCOMMIT=1
```

`journal-harvest`는 기존 M-Harvest의 `write_inbox()`와 `regen_inbox_md()`를 그대로 재사용하고,
`.harvest/state.json`의 `journal` 날짜별 불릿 개수 워터마크로 이미 처리한 줄을 건너뛴다. 저널 원문은
사적인 미완성 메모일 수 있으므로 `.journal/` 자체는 git에 커밋하지 않는다. 생성된 후보는 기존과
같이 `INBOX.md`에서 검토한 뒤 `make harvest-apply`로 승격한다.

## M-Harvest (워크스페이스 하베스터)

다른 개발 프로젝트의 **git 커밋 이력**에서 키워드 후보를 뽑아 `notes/_inbox/`에 스테이징하고, 검토
결과(`INBOX.md` 체크)를 본 `notes/`에 반영한다. 본 `notes/`에는 **절대 바로 안 섞인다** — `_inbox/`는
`_`로 시작하는 폴더라 그래프·복습에서 자동으로 제외된다(같은 관례를 `_index.md`가 이미 씀).

```bash
make harvest PROJECT=MyKeyDict SRC=. DRYRUN=1   # 미리보기 — 파일 안 씀
make harvest PROJECT=MyKeyDict SRC=.            # 실제 스테이징 + INBOX.md 갱신 + 자동 커밋
make harvest PROJECT=MyKeyDict SRC=. LIMIT=50   # 처음 실행 시 과거 이력이 너무 많으면 개수 제한

make harvest-apply DRYRUN=1                     # INBOX.md 체크 반영 미리보기 — 파일 안 옮김
make harvest-apply                              # 체크→notes/ 승격, 미체크→.trash/harvest/ 이동 + 자동 커밋
make harvest-apply DEDUP=1                      # 승격 예정 중 기존 노트와 거의 같은 건 "재등장"으로 병합
```

- **소스는 읽기 전용**(`git log`만) — 어떤 프로젝트를 가리키든 그 저장소에 아무것도 안 쓴다(I-7).
- **증분**: `.harvest/state.json`에 프로젝트별 마지막 처리 커밋을 저장 — 재실행하면 새 커밋만 스캔.
- **검토→반영**: 루트 `INBOX.md`에서 체크한 항목을 `make harvest-apply`가 본 `notes/`(주차 폴더)로
  옮긴다. 미체크 항목은 삭제가 아니라 `.trash/harvest/`로 이동(git 이력에 남아 되돌릴 수 있음).
  목적지에 이미 같은 이름의 노트가 있으면 **절대 덮어쓰지 않고** 인박스에 그대로 남겨 건너뛴다.
  `make harvest`를 다시 돌려도(재스캔) 이미 해둔 체크는 origin 기준으로 보존된다.
- **중복 병합(`DEDUP=1`, 옵션)**: 체크된 항목이 기존 노트와 임베딩(KURE-v1) 유사도로 거의 같으면
  새 노트를 만들지 않고 기존 노트에 "## 재등장" 한 줄만 덧붙인다(원문·frontmatter는 그대로 보존,
  같은 origin이 이미 있으면 다시 안 붙임). `sentence-transformers`가 없으면 조용히 건너뛴다
  (`--enrich`와 같은 원칙, 안 줘도 기본 승격/휴지통 동작은 그대로). **임계값(0.92)은 실측 기반이지만
  진짜 중복 실사례로 보정한 게 아니라 오탐 위험(서로 다른 사건이 비슷한 문구를 써서 유사도가 높게
  나오는 경우)의 상한을 보수적으로 잡은 값**이다(`scripts/harvest.py`의 `DEDUP_SIM_THRESHOLD` 주석
  참조) — 정밀도 우선.
- **범위**: 커밋 메시지 기반 추출 + 승격/휴지통/중복 병합까지 구현됐다. 다른 프로젝트로 확장·
  시크릿 배제는 다음 슬라이스로 명시적으로 미뤄뒀다 — 지금은 **자기 자신(이 저장소)으로만
  테스트**하는 걸 권장한다(다른 프로젝트를 가리키면 그 커밋 메시지가 그대로 노트가 된다).

## Git 커밋 컨벤션

| prefix | 예 |
|---|---|
| `add(Wnn):` | `add(W26): Attention, Transformer` |
| `edit:` | `edit: Softmax 연결 추가` |
| `review:` | `review: 5 cards` |
| `import(deonlv):` | `import(deonlv): 5 notes` |
| `rollup:` | `rollup: 10 weeks` |
| `harvest(<project>):` | `harvest(MyKeyDict): 27 candidates` |
| `harvest-apply:` | `harvest-apply: 3 promoted, 1 merged, 5 trashed` |
| `relink:` | `relink: 12 notes updated` |

`dist/` 는 빌드 산출물이라 `.gitignore`. `vendor/*.js`(D3·Three.js 등)는 영속성을 위해 전부 커밋한다.
GitHub Pages 로 그래프를 호스팅하려면 `.gitignore` 에서 `dist/` 줄을 지운다.

## 의존성

```bash
pip install pyyaml                    # 핵심 — new/build/review/stats/import 전부 이거면 됨
pip install -r requirements-ai.txt    # 옵션 — M-Import-AI Layer 1(임베딩)에만 필요
```

빌드된 `graph.html` 은 **인터넷 없이** 동작한다. Python 도 빌드/복습 때만 필요하고,
이미 만든 `graph.html` 을 보는 데는 브라우저만 있으면 된다. `requirements-ai.txt`는 M-Import-AI를
쓸 때만 설치하면 된다(근거: [fallback_20260811_1039.md](docs/reports/fallback_20260811_1039.md)).
