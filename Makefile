.PHONY: build render validate test check

build:
	python scripts/build.py

render:
	python scripts/render_local.py --client $(or $(CLIENT),all)

validate:
	python scripts/validate.py

test:
	python -m unittest discover -s tests -p 'test_*.py'

check: validate build test
	git diff --check
