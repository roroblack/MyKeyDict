# Keyword Vault

학습한 키워드를 마크다운으로 기록하고, 연결을 네트워크 그래프로 시각화하며,
SM-2 간격 반복으로 복습을 강제하는 개인 사전.
**어떤 외부 서비스가 종료돼도 영원히 혼자 돌도록** 설계했다.

## 설계 철학: file over app

Obsidian 의 CEO 가 말한 "file over app" 을 그대로 따른다 — 오래 남을 디지털 산출물은
네가 통제하는 파일이어야 하고, 개방 포맷이어야 한다. 그래서:

- **데이터**: 순수 마크다운(YAML frontmatter). Obsidian·VS Code·메모장 등 어디서나 열린다.
- **시각화**: D3.js 를 `graph.html` 에 **인라인 임베드**. CDN·인터넷·vendor 폴더 불필요.
  `dist/graph.html` 파일 하나만 있으면 10년 뒤에도 브라우저로 열린다.
- **로직**: Python 표준 라이브러리 + PyYAML 뿐. 빌드 도구·프레임워크 없음.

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
├── scripts/
│   ├── new.py            # 키워드 노트 생성
│   ├── build.py          # 단일 HTML 그래프 빌드 (D3 인라인)
│   ├── review.py         # 복습 큐 (SM-2)
│   └── stats.py          # 주/월/연 집계
├── vendor/d3.min.js      # D3 번들 (git 에 커밋 → 영속성 보장)
├── templates/keyword.md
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
```

(make 없이) `python scripts/build.py` 처럼 직접 실행해도 된다.

## 자동 커밋 (G1)

`new` 와 `review` 는 **기본으로 결과를 자동 git 커밋**한다(manus 프로토타입의 편의성을 이식).

- `new` → `add(Wnn): <term>`,  `review` → `review: N cards` 메시지로 커밋.
- **명시한 노트 경로만** 커밋한다(무관 파일 안 건드림).
- **git 저장소가 아니거나 git 이 없어도** 노트 생성·복습은 정상 동작하고, 커밋만 건너뛰며 경고를 남긴다.
- 자동 커밋을 끄려면: `make new T="..." NOCOMMIT=1` 또는 `python scripts/new.py "..." --no-commit`.

## 복습 (SM-2)

`review.py` 가 오늘 마감 키워드를 뽑는다. 회상 품질을 입력하면 다음 복습일이 정해진다.
`0` 모름 · `3` 어렵게 기억 · `4` 기억 · `5` 즉시. 3 미만이면 interval 이 1일로 리셋된다.

## 그래프 사용법

`build` 하면 두 파일이 생긴다. 우상단 링크로 서로 오간다.

**2D (`dist/graph.html`)**
- 노드 크기 = 연결 수 / 테두리 색 = 복습 상태(빨강 연체·노랑 임박·초록 여유)
- 노드 클릭 = 인접 강조 + 정의 + **백링크** 표시
- 본문 `[[위키링크]]` 클릭 = 해당 노드로 이동 / 상단 검색·태그 칩 필터

**3D (`dist/graph-3d.html`)** — 회전해서 보는 버전
- 드래그 = 회전 / 스크롤 = 줌 / 우클릭 드래그 = 이동
- 노드 클릭 = 카메라 포커스 + 우측 패널에 정의·백링크
- 노드 색 = 태그(클러스터), 복습 상태는 클릭 시 배지로 표시
- Three.js 기반(`vendor/3d-force-graph.min.js`)도 인라인 번들 → 인터넷 불필요

## Git 커밋 컨벤션

| prefix | 예 |
|---|---|
| `add(Wnn):` | `add(W26): Attention, Transformer` |
| `edit:` | `edit: Softmax 연결 추가` |
| `review:` | `review: 5 cards` |

`dist/` 는 빌드 산출물이라 `.gitignore`. `vendor/d3.min.js` 는 영속성을 위해 커밋한다.
GitHub Pages 로 그래프를 호스팅하려면 `.gitignore` 에서 `dist/` 줄을 지운다.

## 의존성

```bash
pip install pyyaml
```

빌드된 `graph.html` 은 **인터넷 없이** 동작한다. Python 도 빌드/복습 때만 필요하고,
이미 만든 `graph.html` 을 보는 데는 브라우저만 있으면 된다.
