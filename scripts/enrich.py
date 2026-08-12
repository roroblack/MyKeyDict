#!/usr/bin/env python3
"""
M-Import-AI 보강 레이어 (IMPAI-001) — 옵션(I-6). 모델/네트워크 없으면 항상 우아하게 강등한다.

- **EmbedProvider** (Layer 1): KURE-v1(nlpai-lab/KURE-v1, sentence-transformers) — 이 머신 CPU에서
  로컬 실행. 0.6B급이라 GPU 불필요(plan_M-Import-AI D-AI-1).
- **LLMProvider** (Layer 2): Gemma 4 E4B — 이 머신에 GPU가 없어 **사용자 소유 GPU 워크스테이션
  (x600, RTX 4070 SUPER)의 Ollama**를 SSH 로컬포트포워딩 경유로 호출한다(D-AI-2). 사전 조건(호출부
  책임 아님, 사용자가 미리 열어둠): `ssh -f -N -L 11434:127.0.0.1:11434 x600`.

둘 다 "쓸 수 없으면 조용히 실패(None/False)" — 호출부(import_deonlv.py)가 Layer 0 결과를 그대로
쓴다. **LLM 출력은 항상 초안이다: 자동 커밋 절대 금지**(A-4 비결정성 대응, I-6) — 사람이 검토 후
커밋한다.

Ollama 호출은 반드시 `json.dumps(...).encode("utf-8")`로 직접 바디를 만들어 보낸다 — 셸 문자열
보간(예: `curl -d '...'`)으로 한글을 넘기면 Windows 콘솔 코드페이지에 의해 mojibake가 되고, 모델이
완전히 엉뚱한 답을 한다(실제로 재현·확인함, D-AI-4).
"""
import sys
import json
import urllib.request
import urllib.error

DEFAULT_EMBED_MODEL = "nlpai-lab/KURE-v1"
DEFAULT_LLM_HOST = "http://127.0.0.1:11434"
DEFAULT_LLM_MODEL = "gemma4:e4b"
# M-Import-AI Layer 1(IMPAI-002) topic 간 자동 연결 임계값. import_deonlv.py(같은 배치 내 연결)와
# relink.py(볼트 전체 재연결) 둘 다 이 값을 쓴다. 실 vault(65글, sources/DeonLv, 2026-08-10)로
# 실측해 정한 값(추측 아님, A-2) — 0.71 이상 상위 20쌍은 육안 확인 결과 전부 의미 있는 연결(예: 같은
# 날짜의 학습노트/회고 짝, 같은 개념(PCA·검증 등)을 다루는 글끼리). 반면 0.60~0.61 구간만 봐도
# 61쌍이 몰려있고 태반이 "둘 다 ML 관련 부트캠프 글"이라는 정도의 억지 매칭(예: "Matplotlib·Seaborn"
# <-> "MySQL DBMS 입문" 0.610) — 정밀도 우선으로 0.71에 가깝게 보수적으로 잡는다.
LINK_SIM_THRESHOLD = 0.7


class EmbedProvider:
    """KURE-v1 로컬 임베딩(Layer 1). sentence-transformers 미설치·모델 로드 실패 시 available()=False."""

    def __init__(self, model_name=DEFAULT_EMBED_MODEL):
        self.model_name = model_name
        self._model = None
        self._load_error = None

    def _ensure_loaded(self):
        if self._model is not None or self._load_error is not None:
            return
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as e:
            self._load_error = f"sentence-transformers 미설치: {e}"
            print(f"[enrich] {self._load_error} — Layer 1 강등", file=sys.stderr)
            return
        try:
            self._model = SentenceTransformer(self.model_name)
        except Exception as e:  # noqa: BLE001 — 모델 로드 실패 사유가 다양해 넓게 잡고 강등한다
            self._load_error = f"모델 로드 실패({self.model_name}): {e}"
            print(f"[enrich] {self._load_error} — Layer 1 강등", file=sys.stderr)

    def available(self):
        self._ensure_loaded()
        return self._model is not None

    def embed(self, texts):
        """texts(list[str]) -> 정규화된 임베딩 배열. available()=False면 None."""
        if not self.available():
            return None
        return self._model.encode(list(texts), normalize_embeddings=True)


class LLMProvider:
    """x600(개인 GPU 워크스테이션)의 Ollama, SSH 로컬포트포워딩 경유(Layer 2).

    이 클래스는 SSH 터널을 스스로 만들지 않는다 — 관리 복잡도·좀비 프로세스 위험을 피하려고
    의도적으로 뺐다(D-AI-2). 터널이 없으면 헬스체크가 실패해 조용히 강등된다.
    """

    def __init__(self, host=DEFAULT_LLM_HOST, model=DEFAULT_LLM_MODEL, timeout=60):
        self.host = host.rstrip("/")
        self.model = model
        self.timeout = timeout
        self._checked = False
        self._ok = False

    def _post(self, path, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            self.host + path, data=body,
            headers={"Content-Type": "application/json; charset=utf-8"},
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.load(resp)

    def available(self):
        """가벼운 헬스체크(짧은 타임아웃, 최초 1회만) — 터널/서버가 없으면 False."""
        if self._checked:
            return self._ok
        self._checked = True
        try:
            req = urllib.request.Request(self.host + "/api/version")
            with urllib.request.urlopen(req, timeout=5) as resp:
                json.load(resp)
            self._ok = True
        except (urllib.error.URLError, OSError, ValueError):
            print(f"[enrich] LLM({self.host}) 연결 안 됨 — Layer 2 강등 "
                  f"(SSH 터널 열려있는지 확인: ssh -f -N -L 11434:127.0.0.1:11434 x600)",
                  file=sys.stderr)
            self._ok = False
        return self._ok

    def _chat(self, prompt):
        if not self.available():
            return None
        try:
            resp = self._post("/api/chat", {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
            })
            return (resp.get("message") or {}).get("content", "").strip()
        except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
            print(f"[enrich] LLM 호출 실패 — 건너뜀: {e}", file=sys.stderr)
            return None

    def shorten_term(self, title):
        """DeonLv 글 제목(장황) -> 짧은 한국어 핵심 키워드. 실패 시 None(호출부가 원제목 유지)."""
        prompt = (
            f'"{title}"\n\n'
            "위는 블로그 글 제목이다. 이 글의 핵심을 나타내는 2~4단어짜리 짧은 한국어 키워드로 "
            "줄여라(지식 그래프의 노드 이름으로 쓸 것). 설명·따옴표 없이 키워드만 한 줄로 출력해."
        )
        result = self._chat(prompt)
        if not result:
            return None
        return result.strip().splitlines()[0].strip().strip("\"'")

    def draft_definition(self, term, context):
        """정의 초안 한두 문장. 실패 시 None(호출부가 Layer 0 정의 유지)."""
        prompt = (
            f'키워드: "{term}"\n관련 내용: {context}\n\n'
            "위 키워드를 지식 그래프 노트의 정의로 쓸 수 있게 한두 문장의 한국어로 설명해. "
            "설명 문장만 출력하고 다른 말은 하지 마."
        )
        return self._chat(prompt)
