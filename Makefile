# make test   guard battery + every script compiles (Python 3.9+, stdlib only)
# make dist   release zip from the committed tree, plus its SHA-256 (needs a clean tree)
# make -n dist   shows what dist would do without doing it
NAME := my-year-with-claude
PY   ?= python3

.PHONY: test dist clean

test:
	$(PY) tests/test_guard.py
	$(PY) -m py_compile .claude/hooks/guard.py .claude/skills/$(NAME)/scripts/*.py
	@find . -name __pycache__ -type d -prune -exec rm -r {} +
	@echo "all tests pass"

dist: test
	@git diff --quiet HEAD -- || { echo "commit your changes first: the zip is built from HEAD"; exit 1; }
	mkdir -p dist
	git archive --format=zip --prefix=$(NAME)/ -o dist/$(NAME).zip HEAD
	@cd dist && sha256sum $(NAME).zip | tee $(NAME).zip.sha256
	@echo "commit: $$(git rev-parse HEAD)"

clean:
	rm -rf dist
