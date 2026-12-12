# Spec-to-PR Software Factory

[![CI](https://github.com/vikrantbains123/spec-to-pr-factory/actions/workflows/ci.yml/badge.svg)](https://github.com/vikrantbains123/spec-to-pr-factory/actions/workflows/ci.yml)
[![CodeQL](https://github.com/vikrantbains123/spec-to-pr-factory/actions/workflows/codeql.yml/badge.svg)](https://github.com/vikrantbains123/spec-to-pr-factory/actions/workflows/codeql.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Status: building in public](https://img.shields.io/badge/status-building%20in%20public-orange)

**Write a spec. Get a pull request.** Claude agents plan the change, write the code and the tests,
and open a PR. GitHub Actions gates block the merge unless tests, lint, type checks, CodeQL and
coverage all pass. Every run reports its token cost.

> 🚧 This project is being built in public, one milestone and one pull request at a time.
> See the [roadmap](docs/ROADMAP.md) for what exists today and what's next.

## How it works

```mermaid
flowchart LR
    S[Spec issue] --> P[Planner] --> T[Test writer] --> C[Coder]
    C --> V{Verify}
    V -- fail --> C
    V -- pass --> PR[Pull request]
    PR --> G[CI gates] --> H[Human review + merge]
```

1. Open an issue with the **Factory spec** form and add the `factory` label.
2. The factory workflow plans the work, writes tests from your acceptance criteria, and writes code until the tests pass.
3. It opens a PR with the plan, the changes and a cost report.
4. The PR must pass the same required checks as any human PR. A person always does the merge.

### The gate in action

A pull request with a failing test: five checks pass, `test` fails, and GitHub blocks the merge.

![Checks on a PR: five pass, test fails](docs/images/gate-blocked.png)

![The PR page: required checks failing, merge button disabled](docs/images/merge-blocked.png)

## Features (target)

- Multi-agent pipeline on Claude (`claude-opus-5-5` by default, configurable per agent)
- Sandboxed tool use: agents can only touch the target project and run allow-listed commands
- Quality gates: pytest, coverage >= 80%, ruff, mypy, CodeQL, all required on `main`
- Token and dollar cost per agent and per run, posted to every PR
- Reusable GitHub Action and pip CLI so other repos can adopt it

## Why build this?

Tools like the Claude Code GitHub Action and the Copilot coding agent already turn issues into PRs.
This project is a transparent, hand-built version of that idea, designed around two things
those tools leave to you: **quality gates as part of the architecture** and **cost visibility on every run**.

## Development

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/vikrantbains123/spec-to-pr-factory
cd spec-to-pr-factory
uv sync            # create .venv and install dependencies
uv run pytest      # run the tests (fails under 80% coverage)
uv run ruff check . && uv run ruff format --check .   # lint + format
uv run mypy        # strict type check
uv run factory --help
```

### Your first Claude call

```bash
ant auth login                 # or: export ANTHROPIC_API_KEY=...
uv run factory ping            # one call to claude-opus-5-5, prints the reply and its cost
uv run factory plan --spec specs/examples/slugify.md   # spec -> plan, with its cost
uv run factory code --spec specs/examples/slugify.md   # spec -> plan -> code in target/
uv run factory run --spec specs/examples/slugify.md    # full pipeline: plan, tests, code, verify, repair
```

## Documentation

- [Roadmap and milestones](docs/ROADMAP.md)
- [Architecture: high-level and low-level design](docs/architecture.md)
- [Architecture Decision Records](docs/adr/)
- [GitHub setup: rulesets, CI gates, permissions](docs/github-setup.md)
- [Setting up the factory workflow (GitHub App, secrets, label)](docs/factory-setup.md)
- [Installing the factory in your repo](docs/install.md) (planned)
- [Contributing](CONTRIBUTING.md) · [Security policy](SECURITY.md)

## License

[MIT](LICENSE)
