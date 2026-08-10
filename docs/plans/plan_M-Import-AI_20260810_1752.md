# MyKeyDict — M-Import-AI 계획서: 로컬 모델 보강 (Layer 1/2)

> **일시**: 2026-08-10 17:52
> **선행**: M-Import(5/5)·M2·M3 완료. 실 vault 73노트로 검증 가능.
> **근거**: [report_20260701_1046.md](../reports/report_20260701_1046.md)(모델 선정 리서치),
> [integration_overview.md](../init_plans/integration_overview.md) §3.2 G4·I-6
> **규칙**: [RULE.md](../../RULE.md) — R0-5(file over app), I-6(모델은 옵션 보강 레이어)

---

## 1. 목표 (수직 슬라이스)

M-Import(Layer 0, 규칙 기반)가 이미 만든 노트를 **로컬/사용자 소유 모델로 보강**한다.
- **Layer 1 (임베딩)**: 범주 자동분류 + 관련 키워드 자동 `[[링크]]`.
- **Layer 2 (생성, 옵션)**: DeonLv 글 제목 전체(장황)를 짧은 핵심 키워드로 축약 + 정의 초안.
  M3에서 남겨둔 "고립 노드 34개·term 장황" 문제를 직접 해결한다.

**핵심 불변식(I-6, 변경 없음)**: 뷰어(`graph.html`)와 기본 임포터(Layer 0)는 모델 없이 그대로
동작한다. 모델 출력은 **초안**이고 사람이 검토 후 커밋 — 자동 커밋 금지(A-4 비결정성 대응).

## 2. 착수 전 재조사 — 사용 가능 환경 확인 (H-1, 실행해서 확인)

원 리서치(report_20260701_1046)는 "로컬 = 이 머신"을 가정했다. 실제로 확인해보니 환경이 달랐다
— 계획을 실측 근거로 다시 세운다(A-4/A-5).

| 항목 | 원 가정 | 실측 결과 |
|---|---|---|
| GPU | 이 머신에 있다고 가정 안 함(경량 모델 위주) | **이 머신엔 GPU 없음.** 대신 사용자가 **LAN의 다른 워크스테이션(`x600`, SSH 접속 가능)에 RTX 4070 SUPER(12GB VRAM)**를 보유 — 사용자 지시("gpu 필요하면 ssh 서버 써") |
| Layer 2 실행 도구 | Ollama(로컬 설치 가정) | x600에 **Ollama가 이미 설치·실행 중**(`ollama list`로 확인), 게다가 **`gemma4:e4b`(9.6GB)가 이미 pull돼 있음** — 원 리서치의 최종 추천과 정확히 일치. `bge-m3`(1.2GB, Layer 1 폴백 후보)도 이미 있음 |
| Layer 1 실행 환경 | 별도 설치 필요 가정 | 이 머신(로컬)에 이미 `sentence-transformers`/`torch`(CPU)가 설치돼 있음(`pip show`로 확인) — **KURE-v1은 0.6B급이라 CPU로도 충분**, x600까지 갈 필요 없음(§3 D-AI-1) |

## 3. 설계 결정 (전부 실측 근거)

- **D-AI-1 (Layer 1은 이 머신 CPU에서)**: KURE-v1(0.6B)은 이미 설치된 `sentence-transformers`로
  로컬 CPU 추론이면 충분하다(노트 수백 개 규모에서 초 단위). x600 SSH 왕복 지연을 피한다.
- **D-AI-2 (Layer 2는 x600의 Ollama로, SSH 로컬포트포워딩 경유)**: 이 머신에 GPU가 없고 x600에
  **이미 필요한 모델이 준비돼 있으므로**, 새로 뭔가를 받거나 설치할 필요가 없다. 연결은
  `ssh -f -N -L 11434:127.0.0.1:11434 x600`로 로컬 `127.0.0.1:11434`를 x600의 Ollama API에
  터널링 — **provider 코드는 자기가 터널을 만들지 않는다**(관리 복잡도·좀비 프로세스 위험 회피).
  터널이 없으면 헬스체크 실패 → Layer 0으로 강등 + 안내 메시지.
- **D-AI-3 (R0-5 재해석 — 문서화 필요)**: "로컬"의 원래 취지는 "클라우드 제3자 API에 데이터를 안
  보낸다"(R0-5)였다. x600은 **사용자 본인이 소유·SSH로 직접 접속하는 개인 워크스테이션**이라
  이 취지를 어기지 않지만, "이 머신 안에서 전부 끝난다"는 기존 가정과는 다르다 — 네트워크·SSH
  가용성이라는 **새 종류의 의존성**이 생긴다는 걸 명시한다. README/HISTORY에 남긴다.
- **D-AI-4 (Ollama 호출은 반드시 Python에서 UTF-8 바이트로)**: 진단 중 `curl -d '...'`를 Windows
  git-bash에서 그대로 실행했더니 한글이 mojibake로 전송돼 모델이 완전히 엉뚱한(중국어) 답을
  했다(콘솔 cp949 문제와 같은 종류, 이 프로젝트에 이미 있던 교훈). Provider는 절대 셸 문자열
  보간으로 한글을 넘기지 않고 `json.dumps(...).encode("utf-8")`로 바디를 만들어 `urllib`/`requests`
  로 직접 보낸다.
- **D-AI-5 (`/api/chat` 사용, `/api/generate` 아님)**: `gemma4:e4b` 태그의 Modelfile이
  `TEMPLATE {{ .Prompt }}`(원시 패스스루)로 오버라이드돼 있어(이 사용자가 과거 다른 용도로 커스텀한
  것으로 추정) `/api/generate`에 생 prompt를 보내면 지시를 무시하고 아무 말이나 이어쓴다. 실측 결과
  `/api/chat`(`messages` 배열)은 올바르게 지시를 따른다 — **`/api/chat`만 쓴다**.
- **D-AI-6 (우아한 강등, I-6 그대로 유지)**: 임베딩 모델 로드 실패(패키지 없음/다운로드 실패) 또는
  LLM 헬스체크 실패 시 예외로 안 죽고 경고 + Layer 0 결과 그대로 반환. `--enrich` 플래그로 옵션 켬
  (기본 꺼짐).

## 4. 산출 / 변경 파일

```
scripts/enrich.py         # 신규 — EmbedProvider(KURE-v1, 로컬)·LLMProvider(x600 Ollama, --enrich llm)
scripts/import_deonlv.py  # --enrich embed|llm|both 플래그 추가, enrich.py 결과를 post dict에 병합
tests/test_enrich.py      # 신규 — provider 인터페이스(모델 없을 때 강등 포함) 단위 테스트
README.md                 # §M-Import-AI 사용법 + x600 터널 설정 안내
requirements.txt          # sentence-transformers 추가 여부 검토(§5 폴백/의존성 정책 적용)
```

## 5. 의존성 정책 적용 (RULE §5)

- `sentence-transformers`(+torch, CPU)는 **Layer 1을 켤 때만** 필요한 옵션 의존성이다. 기본
  임포터(Layer 0)·뷰어는 여전히 의존성 0(I-4 불변). `requirements.txt`에 무조건 추가하지 않고
  `requirements-ai.txt`(신규, 옵션)로 분리하거나 README에 "옵션 설치" 절로 안내한다 — 결정은
  구현 중 확정.
- LLM(Layer 2)은 **새 Python 패키지가 필요 없다**(표준 라이브러리 `urllib`만으로 Ollama REST API
  호출). 대신 **x600(개인 GPU 서버) 가용성**이라는 인프라 의존성이 생긴다 — §3 D-AI-3에 따라 문서화.

## 6. 검증 계획

- 단위 테스트: provider가 모델/네트워크 없을 때 예외 없이 `None`/Layer 0 강등 반환하는지(H-3).
- 실데이터(H-1): 실 vault의 term 5~10개로 Layer 2 축약을 실제로 돌려 결과가 실제로 짧고 의미가
  맞는지 사람이 확인. Layer 1로 실제 임베딩 유사도 기반 링크 후보를 몇 개 생성해 타당성 확인.
- **자동 커밋 절대 금지** — 모델 출력은 항상 사람 검토 후 별도 커밋(A-4, I-6).

## 7. Task 분해 (트래커 IMPAI-001~004 정합)

- **IMPAI-001**: provider 인터페이스(`enrich.py`) + `--enrich embed|llm` 플래그, 모델/네트워크 없으면
  Layer 0 강등. ← **이번 착수**
- **IMPAI-002**: Layer 1 임베딩(KURE-v1, 로컬 CPU): 범주 자동분류 + 관련 키워드 자동 링크(실데이터로
  후보 A/B는 시간 되면, 없으면 KURE-v1 단독 채택 사유 기록).
- **IMPAI-003**: Layer 2 생성(x600 Ollama `gemma4:e4b`): term 축약 + 정의 초안, 검토 후 커밋.
- **IMPAI-004**: 소규모 비교 + 의존성/인프라(SSH GPU) 문서화 + 보고서 2종.

## 8. 완료 체크리스트

- [ ] `enrich.py` provider 인터페이스 + 강등 로직 + 단위 테스트
- [ ] Layer 1(KURE-v1) 실데이터로 범주분류·자동링크 후보 생성 확인
- [ ] Layer 2(x600 Ollama) 실데이터로 term 축약 확인, 자동 커밋 없음 재확인
- [ ] README(옵션 설치·SSH 터널 안내) + requirements 분리
- [ ] 검증 + 보고서 2종 + 트래커/HISTORY (SSH 인프라 의존성 명시)
