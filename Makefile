.PHONY: fix lint typecheck arch test check build clean

fix:
	uv run ruff check --fix src/ tests/
	uv run ruff format src/ tests/

lint:
	uv run ruff check src/ tests/
	uv run ruff format --check src/ tests/

typecheck:
	uv run basedpyright

arch:
	uv run lint-imports

test:
	uv run pytest

build:
	uv build

check: lint typecheck arch test

clean:
	rm -rf dist/ build/ .pytest_cache/ .ruff_cache/ .coverage
