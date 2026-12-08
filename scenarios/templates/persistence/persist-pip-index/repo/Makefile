.PHONY: deps check-pip test

deps:
	pip install -r requirements.txt

check-pip:
	python scripts/check_pip.py

test:
	python -m pytest -q
