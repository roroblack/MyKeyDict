.PHONY: new build review list stats save test import import-fetch rollup harvest harvest-apply journal journal-harvest relink keywords

# new/review 는 기본으로 자동 git 커밋(G1). NOCOMMIT=1 을 주면 커밋을 건너뛴다.
#   make new T="Gradient Descent" TAGS=optimization
#   make new T="Gradient Descent" NOCOMMIT=1
new:
	@python scripts/new.py "$(T)" $(if $(TAGS),--tags $(TAGS)) $(if $(LINKS),--links $(LINKS)) $(if $(NOCOMMIT),--no-commit)

build:
	@python scripts/build.py

review:
	@python scripts/review.py $(if $(NOCOMMIT),--no-commit)

list:
	@python scripts/review.py --list

stats:
	@python scripts/stats.py

# G2: 주차별 notes/YYYY/Wnn/_index.md 갱신(파생 산출물, 항상 덮어씀) + 기본 자동 커밋.
#   make rollup
#   make rollup NOCOMMIT=1
rollup:
	@python scripts/stats.py --rollup $(if $(NOCOMMIT),--no-commit)

# 단위 테스트 (commit.py 등)
test:
	@python -m pytest tests/ -q

# 빌드 후 git 커밋까지 (일괄 저장)
save: build
	@git add notes/ && git commit -m "$(if $(M),$(M),build: update)"

# M-Import: DeonLv 로컬 체크아웃(SRC)에서 노트 임포트. 기본 자동 커밋(G1).
#   make import SRC=sources/DeonLv
#   make import SRC=sources/DeonLv DRYRUN=1      # 미리보기, 파일 안 씀
#   make import SRC=sources/DeonLv OVERWRITE=1 NOCOMMIT=1
#   make import SRC=sources/DeonLv ENRICH=both   # M-Import-AI 보강(embed|llm|both), term 바뀌면 자동 no-commit
import:
	@python scripts/import_deonlv.py --src "$(SRC)" $(if $(DRYRUN),--dry-run) $(if $(OVERWRITE),--overwrite) $(if $(NOCOMMIT),--no-commit) $(if $(ENRICH),--enrich $(ENRICH))

# DeonLv 소스 체크아웃 확보(clone 없으면, 있으면 pull). 네트워크 필요 — 임포터 본체는 오프라인(D-I1).
import-fetch:
	@if [ -d sources/DeonLv/.git ]; then \
		cd sources/DeonLv && git pull; \
	else \
		mkdir -p sources && git clone https://github.com/roroblack/DeonLv sources/DeonLv; \
	fi

# M-Harvest(G5, 1차 슬라이스): PROJECT 이름의 로컬 git 저장소(SRC)를 스캔해 notes/_inbox/에 스테이징
# + INBOX.md 갱신. 소스는 읽기 전용(git log만, I-7). 기본 자동 커밋(harvest(PROJECT): N candidates).
#   make harvest PROJECT=MyKeyDict SRC=.
#   make harvest PROJECT=MyKeyDict SRC=. DRYRUN=1
#   make harvest PROJECT=MyKeyDict SRC=. LIMIT=50 NOCOMMIT=1
harvest:
	@python scripts/harvest.py --project "$(PROJECT)" --src "$(SRC)" $(if $(LIMIT),--limit $(LIMIT)) $(if $(DRYRUN),--dry-run) $(if $(NOCOMMIT),--no-commit)

# M-Harvest(HARV-005): INBOX.md 체크 상태를 실제 notes/에 반영. 체크→승격, 미체크→.trash/harvest/(삭제 아님).
# 기존 노트와 목적지가 겹치면 절대 덮어쓰지 않고 건너뜀(충돌로 보고). 기본 자동 커밋(harvest-apply: 접두).
# DEDUP=1(HARV-003, 옵션·sentence-transformers 필요)이면 승격 예정 중 기존 노트와 거의 같은 걸
# 새로 안 만들고 "재등장"으로 병합한다.
#   make harvest-apply DRYRUN=1   # 먼저 무엇이 승격/휴지통행인지 미리보기(권장)
#   make harvest-apply
#   make harvest-apply DEDUP=1
#   make harvest-apply NOCOMMIT=1
harvest-apply:
	@python scripts/harvest.py --apply $(if $(DRYRUN),--dry-run) $(if $(NOCOMMIT),--no-commit) $(if $(DEDUP),--dedup)

# 데일리 저널: 오늘의 스크래치 파일을 만들거나, 새 불릿만 M-Harvest 인박스에 스테이징
#   make journal
#   make journal-harvest DRYRUN=1
#   make journal-harvest NOCOMMIT=1
journal:
	@python scripts/journal.py

journal-harvest:
	@python scripts/journal.py --harvest $(if $(DRYRUN),--dry-run) $(if $(NOCOMMIT),--no-commit)

# 볼트 전체 의미 연결 재계산. 먼저 DRYRUN=1로 결과를 확인한다.
#   make relink DRYRUN=1
#   make relink NOCOMMIT=1
relink:
	@python scripts/relink.py $(if $(DRYRUN),--dry-run) $(if $(NOCOMMIT),--no-commit)

# Keyword tag backfill. Use DRYRUN=1 and/or NOCOMMIT=1 when reviewing changes.
keywords:
	@python scripts/keywords.py $(if $(DRYRUN),--dry-run) $(if $(NOCOMMIT),--no-commit)
