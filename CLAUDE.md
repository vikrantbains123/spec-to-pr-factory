# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Project

Spec-to-PR Software Factory: Claude agents turn a spec into a pull request that must pass CI gates.
Read `docs/architecture.md` for the design and `docs/ROADMAP.md` for the current milestone.

## Commands

- Install: `uv sync`
- Test: `uv run pytest` (coverage gate 80%)
- Lint: `uv run ruff check . && uv run ruff format --check .`
- Types: `uv run mypy` (strict)
- Target project tests: `uv run pytest target -o addopts= --cov=target --cov-fail-under=80`
- CLI: `uv run factory --help`

## Conventions

- Python 3.12+, `src/` layout, package `factory`.
- Type hints on every function. Pydantic models for data passed between agents.
- Tests in `tests/`, no real API calls in tests: use a fake LLM client.
- Default model is `claude-opus-5-5`; never hard-code a model outside `config.py`.
- One milestone per branch and PR. Branch prefixes: feat/, fix/, docs/, chore/.
- Conventional Commit messages.
