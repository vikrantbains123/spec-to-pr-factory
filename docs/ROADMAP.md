# Spec-to-PR Software Factory: Build Plan

> A spec goes in. Claude agents plan, write code and tests, and open a pull request.
> GitHub Actions gates (tests, lint, type check, CodeQL, coverage) block the merge if anything fails.
> Every run reports what it cost in tokens and dollars.

This plan is written for building the project **by hand, one small milestone at a time**.
Each milestone ends with a merged pull request, so the repo's own history tells the story
in an interview ("here is the PR where I added the coverage gate").

---

## Tech choices (and why)

| Area | Choice | Why |
|---|---|---|
| Language | Python 3.12 | Best Anthropic SDK coverage, fast to read in an interview |
| Packaging | `uv` + `pyproject.toml` | Modern, fast, one lockfile |
| LLM | Anthropic Python SDK, `claude-opus-5-5` by default, model configurable per agent | Latest Claude model; per-agent config lets you compare cost vs quality later |
| Agent loop | Our own loop on the Messages API with tool use | You learn how agents really work, and you see every token for cost tracking |
| Data models | Pydantic v2 | Typed spec, plan and ledger objects; doubles as JSON schema for structured outputs |
| CLI | Typer | `factory run --spec specs/slugify.md` locally and in Actions |
| Quality | pytest, pytest-cov, ruff (lint + format), mypy | Industry-standard gates |
| Security | CodeQL, Dependabot, secret scanning, least-privilege `GITHUB_TOKEN` | Shows you think about supply chain and agent safety |
| CI/CD | GitHub Actions + repository rulesets | The "gates" that block merge |

---

## Milestones

Each milestone is one branch and one PR. Roughly 1 to 3 hours each.

### M0. Repo and GitHub foundations ✅
**You learn:** repos, branches, commits, PRs, `main` protection.
- Create the repo `spec-to-pr-factory` (public) with README, MIT license, Python `.gitignore`.
- Clone it, create branch `chore/project-skeleton`, add the folder structure, open your first PR, merge it.
- Add `CONTRIBUTING.md`, PR template, issue templates, `CODEOWNERS`.
- Turn on a **ruleset** for `main`: require PRs, block force pushes.

### M1. CI gates on hand-written code (no AI yet) ✅
**You learn:** GitHub Actions, required status checks, why gates matter.
- `ci.yml`: ruff, mypy, pytest with `--cov-fail-under=80`.
- `codeql.yml`: CodeQL for Python.
- Dependabot config for pip and Actions.
- Make the checks **required** in the ruleset.
- Exercise: open a PR with a failing test on purpose and watch the merge get blocked. Screenshot it for the README.

### M2. First Claude call + cost tracker ✅
**You learn:** the Messages API, tokens, pricing, prompt caching.
- `llm/client.py`: thin wrapper around `anthropic.Anthropic()` that records `usage` on every call.
- `cost/pricing.py` + `cost/ledger.py`: price table, per-call records, per-run totals.
- Unit tests with a fake client (no API spend in CI).
- Add `ANTHROPIC_API_KEY` as a repo **secret**.

### M3. Spec format + Planner agent ✅
**You learn:** structured outputs, prompt design, treating input as untrusted.
- Spec format: a GitHub **issue form** plus an equivalent Markdown file in `specs/`.
- `Spec` and `Plan` Pydantic models.
- Planner agent turns a spec into a plan (files to touch, tasks, acceptance criteria) using structured output.

### M4. Coder agent with a sandboxed tool loop ✅
**You learn:** tool use, the agent loop, sandboxing.
- Tools: `list_dir`, `read_file`, `write_file`, `run_command` (allow-listed: pytest, ruff).
- Workspace sandbox: every path is resolved and must stay inside the target directory.
- Iteration and token budgets so a run can't loop forever.

### M5. Test-writer agent + verify-and-repair loop ✅
**You learn:** multi-agent design, separation of duties.
- A separate Test-writer agent writes tests from the acceptance criteria (the coder does not grade its own homework).
- Verifier runs ruff, mypy and pytest locally; failures go back to the coder, up to N rounds.

### M6. PR publisher + the factory workflow (end to end)
**You learn:** GitHub API, workflow triggers, permissions.
- `factory-run.yml`: triggered when an issue gets the `factory` label (and by `workflow_dispatch`).
- Publisher creates branch `factory/<issue>-<slug>`, commits, opens a PR that links the issue.
- The PR then has to pass the **same gates** as human PRs. No auto-merge.

### M7. Cost reporting
**You learn:** observability, job summaries, artifacts.
- Cost table posted as a PR comment and in the Actions job summary.
- Run ledger uploaded as an artifact and appended to `runs/ledger.jsonl`.
- Optional: a small GitHub Pages dashboard of cost per run over time.

### M8. Polish for the showcase
- Architecture Decision Records (ADRs), demo GIF, badges, "how it works" walkthrough.
- An eval set of 5 to 10 specs with pass rate and cost per spec.
- Claude Code skills / plugin (see below).

### M9. Ship it for other developers: reusable GitHub Action + pip CLI
**You learn:** action metadata (`action.yml`), semantic versioning and release tags, PyPI publishing, writing docs for adopters.
- **Composite action** in `action.yml` at the repo root. It sets up Python and uv, installs the factory, and runs `factory run --issue <n>`. We pick composite over Docker or JavaScript because the factory is already Python, and composite actions start fastest.
- **Inputs:** `anthropic-api-key` (required), `model`, `max-cost-usd`, `target-dir`, `coverage-threshold`. **Outputs:** `pr-url`, `total-cost-usd`.
- **Adopter workflow:** an adopter adds one workflow file, stores their own `ANTHROPIC_API_KEY` secret, and labels an issue `factory` to get a gated PR (see [docs/install.md](install.md)).
- **Gate templates:** the action ships starter `ci.yml` and `codeql.yml` that adopters can copy, so their factory PRs are gated just like ours.
- **Releases:** tag `v1.0.0` and keep a moving `v1` tag, with release notes. Publishing to the GitHub Marketplace is optional.
- **pip CLI:** publish `spec-to-pr-factory` to PyPI with **trusted publishing** (an OIDC token, so no API token is stored), so people can run `pipx run spec-to-pr-factory run --spec my-spec.md` locally.
- **Dogfooding:** a test repo, `factory-demo`, uses the published action the same way an adopter would.

**How this compares with existing tools.** The Claude Code GitHub Action and the Copilot coding agent already turn issues into PRs. This project does not try to replace them. What it adds is a transparent, hand-built pipeline with **gates as a first-class part of the design** and **cost reporting for every run**, which is exactly what you talk through in an interview.

---

## Where Claude Code skills and plugins fit

These are good "I also built tooling for the AI workflow" talking points.

| Idea | Type | What it does | Milestone |
|---|---|---|---|
| `CLAUDE.md` | Project memory | Tells Claude Code your conventions (uv, ruff, test layout) | M0 |
| `write-factory-spec` | Skill | Interviews you and writes a spec in the factory's exact format | M3 |
| `factory-run` | Skill / slash command | Runs the factory locally on a spec and summarises the cost ledger | M6 |
| Python conventions | Agent Skill for the coder agent | A reusable instructions bundle the coder loads at runtime | M4 |
| `spec-to-pr` plugin | Plugin | Bundles the two skills above plus a hook that blocks edits outside the sandbox | M8 |

---

## Definition of done for the showcase

- A reviewer can open the README, understand the system in 2 minutes, and see a real factory-made PR.
- `main` is protected; every change came through a PR with green checks.
- At least one PR shows the gates **blocking** a bad change.
- Each factory PR shows its token cost.
