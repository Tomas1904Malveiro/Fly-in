MAP = maps/easy/01_linear_path.txt

install:
	python3 -m venv venv
	. venv/bin/activate && pip install -r requirements.txt

run:
	. venv/bin/activate && python3 main.py $(MAP)

debug:
	. venv/bin/activate && python3 -m pdb main.py $(MAP)

clean:
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	rm -rf .mypy_cache

lint:
	. venv/bin/activate && flake8 . --exclude=venv
	. venv/bin/activate && mypy . --exclude '(^|/)venv/' --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	. venv/bin/activate && flake8 . --exclude=venv
	. venv/bin/activate && mypy . --exclude '(^|/)venv/' --strict

.PHONY: install run debug clean lint lint-strict