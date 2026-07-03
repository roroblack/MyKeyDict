.PHONY: new build review list stats save

new:
	@python scripts/new.py "$(T)" $(if $(TAGS),--tags $(TAGS)) $(if $(LINKS),--links $(LINKS))

build:
	@python scripts/build.py

review:
	@python scripts/review.py

list:
	@python scripts/review.py --list

stats:
	@python scripts/stats.py

# 빌드 후 git 커밋까지
save: build
	@git add notes/ && git commit -m "$(if $(M),$(M),build: update)"
