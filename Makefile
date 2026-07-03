.PHONY: new build review list stats save test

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

# 단위 테스트 (commit.py 등)
test:
	@python -m pytest tests/ -q

# 빌드 후 git 커밋까지 (일괄 저장)
save: build
	@git add notes/ && git commit -m "$(if $(M),$(M),build: update)"
