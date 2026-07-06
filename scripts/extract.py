#!/usr/bin/env python3
"""
DeonLv 글(HTML) → 필드 추출 코어 (M-Import Layer 0, 규칙 기반).

표준 라이브러리(`html.parser`)만 사용한다 — 의존성 0 (RULE I-4, R0-5).
이 모듈은 M-Harvest(G5)도 재사용하는 **추출 코어**다.

핵심 함수:
- should_skip(filename): 중복/비글 파일(_base64, .old, index.html) 여부.
- topic_of(filename):    파일명에서 주제 토큰(ml, mysql, dl…) 추출.
- date_of(filename, year): 파일명 dayMMDD → 날짜.
- parse_post(html, filename, year): 글 1개 → {term, definition, topic, created, origin, headings}.

범주(회고/실습/일자/기타)는 index.html 매핑(IMP-002)에서 주입하고, 글 간 링크는 노트 생성기(IMP-003)에서
같은 topic 끼리 잇는다. 이 모듈은 **파일 하나에서 뽑을 수 있는 것**만 책임진다.
"""
import re
import html as _html
import datetime
from html.parser import HTMLParser

# 블로그 글의 기본 연도(파일명에 연도가 없다). CLI/호출부에서 바꿀 수 있는 기본값 — 하드코딩 아님(파라미터).
DEFAULT_YEAR = 2026


def _basename(filename):
    return filename.replace("\\", "/").rsplit("/", 1)[-1]


def should_skip(filename):
    """중복 변형·비글 파일이면 True. canonical 글만 남긴다."""
    base = _basename(filename).lower()
    if base == "index.html":
        return True
    if base.endswith("_base64.html"):
        return True
    if ".old." in base:
        return True
    return False


def _stem(filename):
    base = _basename(filename)
    return base[:-5] if base.lower().endswith(".html") else base


def topic_of(filename):
    """파일명 → 주제 토큰. day0527_ml_intro→ml, day0511_mysql_btree→mysql, abstraction→abstraction."""
    stem = _stem(filename).lower()
    stem = re.sub(r"^day\d+_?", "", stem)   # dayMMDD_ 제거
    stem = re.sub(r"^\d+_", "", stem)        # 남은 선두 숫자_ 제거 (예: day0516_0519_…)
    token = stem.split("_")[0] if stem else ""
    return token or "misc"


def date_of(filename, year=DEFAULT_YEAR):
    """파일명 dayMMDD → datetime.date. 없거나 유효하지 않으면 None."""
    m = re.search(r"day(\d{2})(\d{2})", _basename(filename).lower())
    if not m:
        return None
    mm, dd = int(m.group(1)), int(m.group(2))
    try:
        return datetime.date(year, mm, dd)
    except ValueError:
        return None


def _clean(s):
    """HTML 엔티티 해제 + 공백 정규화 + 앵커 '#' 꼬리 제거."""
    if not s:
        return ""
    s = _html.unescape(s)
    s = re.sub(r"\s+", " ", s).strip()
    return s.rstrip("#").strip()


def _trim(s, maxlen=200):
    """정의를 1~2문장 수준으로 줄인다."""
    if len(s) <= maxlen:
        return s
    head = s[:maxlen]
    dot = head.rfind(". ")
    if dot > 40:
        return head[: dot + 1]
    return head.rstrip() + "…"


class _Collector(HTMLParser):
    """title / meta(name·property→content) / h1·h2·h3 텍스트 수집."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.metas = {}
        self.title = None
        self.headings = {"h1": [], "h2": [], "h3": []}
        self._grab = None
        self._buf = []

    def handle_starttag(self, tag, attrs):
        if tag == "meta":
            d = dict(attrs)
            key = d.get("name") or d.get("property")
            if key and d.get("content") is not None:
                self.metas.setdefault(key.lower(), d["content"])
        elif tag in ("title", "h1", "h2", "h3"):
            self._grab = tag
            self._buf = []

    def handle_data(self, data):
        if self._grab:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if self._grab == tag:
            text = "".join(self._buf).strip()
            if tag == "title":
                self.title = text
            else:
                if text:
                    self.headings[tag].append(text)
            self._grab = None
            self._buf = []


def parse_post(html, filename, year=DEFAULT_YEAR):
    """글 1개(HTML) → 필드 dict. 파일 하나에서 뽑을 수 있는 것만.

    반환: {term, definition, topic, created, origin, headings}
    term/definition 은 우선순위 폴백으로 첫 성공값을 쓴다(A-4).
    """
    c = _Collector()
    c.feed(html)
    m = c.metas

    term = _clean(
        m.get("og:title") or c.title or (c.headings["h1"][0] if c.headings["h1"] else "") or _stem(filename)
    )
    definition = _trim(_clean(
        m.get("description") or m.get("og:description")
        or (c.headings["h2"][0] if c.headings["h2"] else "")
    ))
    created = date_of(filename, year) or datetime.date.today()

    return {
        "term": term,
        "definition": definition or "(정의 없음)",
        "topic": topic_of(filename),
        "created": created.isoformat(),
        "origin": _basename(filename),
        "headings": [_clean(h) for h in c.headings["h2"]],  # 후속(링크/AI 보강)용, 앵커 '#' 정리
    }
