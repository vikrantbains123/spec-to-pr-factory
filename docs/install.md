# Installing the factory in your repository

> **Status:** planned for milestone M9 (see the [roadmap](ROADMAP.md)). This guide describes the target experience.

Use the Spec-to-PR Factory in your own GitHub repo: label an issue, get a pull request that has to pass your quality gates.

## Requirements

- A GitHub repository with Actions enabled
- An Anthropic API key from the Claude Console
- A Python project for the factory to build into (in v1 the factory targets Python)

## 1. Add your API key as a secret

Go to **Settings → Secrets and variables → Actions → New repository secret**.
Name it `ANTHROPIC_API_KEY` and paste your key. The key stays in your repo: the action passes it only to the Claude API.

## 2. Allow Actions to open pull requests

Go to **Settings → Actions → General → Workflow permissions** and tick
**Allow GitHub Actions to create and approve pull requests**.

## 3. Add the workflow

Create `.github/workflows/factory.yml`:

```yaml
name: Spec-to-PR Factory
on:
  issues:
    types: [labeled]

jobs:
  factory:
    if: github.event.label.name == 'factory'
    runs-on: ubuntu-latest
    permissions:
      contents: write
      pull-requests: write
      issues: write
    steps:
      - uses: actions/checkout@v4
      - id: factory
        uses: vikrantbains123/spec-to-pr-factory@v1   # or pin a commit SHA
        with:
          anthropic-api-key: ${{ secrets.ANTHROPIC_API_KEY }}
          model: claude-opus-5-5        # optional
          max-cost-usd: "2.00"          # optional, the run stops if it would go over
          target-dir: "."               # optional
      - run: echo "Opened ${{ steps.factory.outputs.pr-url }} for \$${{ steps.factory.outputs.total-cost-usd }}"
```

## 4. Add the spec issue form (recommended)

Copy `templates/ISSUE_TEMPLATE/factory-spec.yml` from this repo into your `.github/ISSUE_TEMPLATE/`.
You also need to create a label named `factory`.

## 5. Turn on the gates

Factory PRs are only as safe as your checks. Copy `templates/workflows/ci.yml` and `codeql.yml`,
then add a ruleset on `main` that requires those checks and at least one approving review.

## Inputs

| Input | Required | Default | Description |
|---|---|---|---|
| `anthropic-api-key` | yes | | Your Anthropic API key |
| `model` | no | `claude-opus-5-5` | Claude model for all agents |
| `max-cost-usd` | no | `2.00` | Hard dollar budget per run |
| `target-dir` | no | `.` | Directory the agents may edit |
| `coverage-threshold` | no | `80` | Coverage the verifier aims for before opening the PR |

## Outputs

| Output | Description |
|---|---|
| `pr-url` | URL of the pull request that was opened |
| `total-cost-usd` | Total API cost of the run |

## Using the CLI instead

```bash
pipx install spec-to-pr-factory
ant auth login                  # or: export ANTHROPIC_API_KEY=...
factory run --spec specs/my-feature.md --dry-run   # writes changes locally, no PR
```

## Costs and safety

- You pay for API usage on your own key. Each PR shows the cost of its run.
- Agents can only edit files inside `target-dir` and can only run allow-listed commands.
- The factory never merges. A person reviews and merges.
