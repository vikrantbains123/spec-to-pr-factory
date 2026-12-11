# Contributing

Thanks for your interest! This project is built in public, one milestone at a time.

## Workflow

1. **Open or pick an issue** so the change has context.
2. **Create a branch** from `main` using a prefix that says what kind of change it is:
   - `feat/<short-name>` for new features
   - `fix/<short-name>` for bug fixes
   - `docs/<short-name>` for documentation
   - `chore/<short-name>` for tooling and housekeeping
   - `factory/<issue>-<slug>` is reserved for PRs opened by the factory itself
3. **Commit** using [Conventional Commits](https://www.conventionalcommits.org/), for example
   `feat(cost): add per-agent cost table`.
4. **Open a pull request** and fill in the template. Keep PRs small and focused.
5. **Wait for green checks and a review.** `main` is protected: nothing merges without both.
6. **Squash and merge**, then delete the branch.

## Local setup

```bash
uv sync
uv run pytest
```

## Code style

- Python 3.12+, type hints everywhere.
- Lint and format with ruff, type check with mypy (enforced in CI from milestone M1).
- Tests live in `tests/` and mirror the `src/factory/` layout.
