VENV ?= .venv
PYTHON := $(VENV)/bin/python
UVICORN := $(VENV)/bin/uvicorn
PYTEST := $(VENV)/bin/pytest
RUFF := $(VENV)/bin/ruff
MYPY := $(VENV)/bin/mypy

.PHONY: dev test lint format typecheck check clean

dev:
	$(UVICORN) app.main:app --reload --port 8000

test:
	$(PYTEST)

lint:
	$(RUFF) check app tests

format:
	$(RUFF) format app tests

typecheck:
	$(MYPY) app tests

check: lint typecheck test

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache
	find . -type d -name "__pycache__" -exec rm -rf {} +
