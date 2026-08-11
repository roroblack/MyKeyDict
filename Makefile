.PHONY: new build review list stats save test import import-fetch rollup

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
