MAP = maps/easy/01_linear_path.txt
PYTHON = venv/bin/python

install:
	python3 -m venv venv
	$(PYTHON) -m pip install -r requirements.txt

run:
	$(PYTHON) main.py $(MAP)

debug:
	$(PYTHON) -m pdb main.py $(MAP)

clean:
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	rm -rf .mypy_cache

lint:
	$(PYTHON) -m flake8 . --exclude=venv
	$(PYTHON) -m mypy . --exclude '(^|/)venv/' --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	$(PYTHON) -m flake8 . --exclude=venv
	$(PYTHON) -m mypy . --exclude '(^|/)venv/' --strict

.PHONY: install run debug clean lint lint-strict