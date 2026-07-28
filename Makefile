.PHONY: build validate test check

build:
	python scripts/build.py

validate:
	python scripts/validate.py

test:
	python -m unittest discover -s tests -p 'test_*.py'

check: validate build test
	git diff --check
