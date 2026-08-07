#!/usr/bin/env python3
"""
DeonLv 글(HTML) → 필드 추출 코어 (M-Import Layer 0, 규칙 기반).

표준 라이브러리(`html.parser`)만 사용한다 — 의존성 0 (RULE I-4, R0-5).
이 모듈은 M-Harvest(G5)도 재사용하는 **추출 코어**다.

핵심 함수:
- should_skip(filename): 중복/비글 파일(_base64, .old, .backup_<timestamp>, index.html) 여부.
- topic_of(filename):    파일명에서 주제 토큰(ml, mysql, dl…) 추출.
- date_of(filename, year): 파일명 dayMMDD → 날짜.
- parse_post(html, filename, year): 글 1개 → {term, definition, topic, created, origin, headings}.
- parse_index(html):     index.html → {파일명: 범주 라벨}(IMP-002). 마크업 근거는 `_CATEGORY_CLASS` 주석 참조.
- category_of(filename, index_map) / tags_for(filename, index_map): 범주+주제 태그 조립(IMP-002).

글 간 링크는 노트 생성기(IMP-003)에서 같은 topic 끼리 잇는다. 이 모듈은 **파일 하나·index.html
하나에서 뽑을 수 있는 것**만 책임진다 — 여러 파일을 합쳐 노트를 만드는 오케스트레이션은 IMP-004.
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
    """중복 변형·비글 파일이면 True. canonical 글만 남긴다.

    `.backup_<timestamp>.html`(예: `retrospective_w4.backup_20260525_163146.html`)은
    실제 DeonLv 저장소에서 발견된 에디터 자동 백업 파일 — IMP-005 실데이터 검증(67글) 중
    발견(A-5). 필터하지 않으면 원본과 term이 동일해 노트 생성기의 slug dedupe(첫 글 유지)가
    걸러주긴 하지만, 파일명 알파벳 정렬상 "backup" < "html"이라 **백업이 원본보다 먼저 와서
    원본 대신 백업이 채택되는** 역효과가 있었다 — 여기서 원천 차단한다.
    """
    base = _basename(filename).lower()
    if base == "index.html":
        return True
    if base.endswith("_base64.html"):
        return True
    if ".old." in base:
        return True
    if ".backup" in base:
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


# index.html 의 <li class="..."> 값 → 범주 라벨. 2026-07 GitHub raw index.html 실물로 확인한
# 마크업(roroblack/DeonLv): <li class="retro|day|prac|misc"><span class="tag">라벨</span>
# <a href="파일명.html">...</a></li>, <h2 class="grp">그룹명<span class="cnt">N편</span></h2> 로 그룹핑.
_CATEGORY_CLASS = {
    "retro": "회고",
    "day": "일자",
    "prac": "실습",
    "misc": "기타",
}


class _IndexCollector(HTMLParser):
    """index.html 의 <li class="retro|day|prac|misc"> 블록에서 <a href> → 범주 라벨을 수집."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.categories = {}  # 파일명(basename) -> 범주 라벨
        self._li_category = None

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "li":
            self._li_category = _CATEGORY_CLASS.get(d.get("class"))
        elif tag == "a" and self._li_category:
            href = d.get("href")
            if href:
                self.categories[_basename(href)] = self._li_category

    def handle_endtag(self, tag):
        if tag == "li":
            self._li_category = None


def parse_index(html):
    """DeonLv index.html → {글 파일명: 범주 라벨("회고"/"일자"/"실습"/"기타")}.

    범주칩이 없는(=index.html에 안 실린) 파일은 이 dict에 없다 — 호출부(category_of)가
    None 으로 취급한다. `_base64` 변형·`.old` 파일은 index.html이 원래 링크하지 않는다.
    """
    c = _IndexCollector()
    c.feed(html)
    return c.categories


def category_of(filename, index_map):
    """index_map(parse_index 결과)에서 filename 의 범주 라벨을 찾는다. 없으면 None."""
    return index_map.get(_basename(filename))


def tags_for(filename, index_map):
    """범주(있으면 첫 태그 — 기존 규약상 첫 태그가 그래프 노드 색) + 주제 토큰 순으로 tags 리스트.

    index.html에 없는 파일은 범주 없이 주제 토큰만 반환한다(빈 문자열 태그를 넣지 않음).
    """
    cat = category_of(filename, index_map)
    topic = topic_of(filename)
    return [cat, topic] if cat else [topic]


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
