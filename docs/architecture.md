# Architecture

This document has two levels:

1. **High-level design (HLD):** the system's parts and how a spec becomes a merged PR.
2. **Low-level design (LLD):** modules, data models, the agent loop, sandboxing, and cost accounting.

Diagrams are Mermaid, so GitHub renders them directly.

---

## 1. High-level design

### 1.1 Context

```mermaid
flowchart LR
    Dev([Developer]) -- "opens issue from spec form,\nadds label 'factory'" --> GH[(GitHub repo)]
    GH -- "issues.labeled event" --> FW[Factory workflow\nGitHub Actions]
    FW -- "Messages API\n(tool use)" --> Claude[(Claude API\nclaude-opus-5-5)]
    FW -- "branch + commit + PR" --> GH
    GH -- "pull_request event" --> Gates[Quality gates\nCI, CodeQL, coverage]
    Gates -- "required status checks" --> GH
    Dev -- "reviews and merges\n(only if gates are green)" --> GH
```

### 1.2 End-to-end flow

```mermaid
sequenceDiagram
    autonumber
    actor Dev as Developer
    participant GH as GitHub
    participant FW as Factory workflow
    participant P as Planner agent
    participant C as Coder agent
    participant T as Test-writer agent
    participant V as Verifier
    participant L as Cost ledger

    Dev->>GH: Create issue (spec form) + label "factory"
    GH->>FW: issues.labeled
    FW->>FW: Parse + validate spec
    FW->>P: Spec
    P-->>FW: Plan (tasks, files, acceptance criteria)
    FW->>T: Acceptance criteria
    T-->>FW: Test files
    loop up to N repair rounds
        FW->>C: Plan + failures from last round
        C-->>FW: Code changes (via tools)
        FW->>V: ruff, mypy, pytest
        V-->>FW: pass / failures
    end
    P-->>L: usage
    C-->>L: usage
    T-->>L: usage
    FW->>GH: Push branch factory/<issue>-<slug>, open PR
    FW->>GH: Comment cost report on PR
    GH->>GH: CI + CodeQL + coverage gates run on PR
    Dev->>GH: Review, merge if green
```

### 1.3 Components

| Component | Responsibility |
|---|---|
| **Spec intake** | Issue form or `specs/*.md`, parsed into a typed `Spec`. Spec text is treated as untrusted input. |
| **Orchestrator** | Code-driven pipeline: runs agents in order, owns budgets, retries and the repair loop. |
| **Planner agent** | Spec to `Plan` via structured output. No tools. |
| **Test-writer agent** | Writes tests from acceptance criteria only, independent of the coder. |
| **Coder agent** | Tool-using loop that edits files inside the sandboxed workspace. |
| **Verifier** | Runs ruff, mypy and pytest locally and returns structured failures. Not an LLM. |
| **PR publisher** | Branch, commit, push, open PR, post cost comment. |
| **Cost ledger** | Records tokens per call and turns them into dollars per agent and per run. |
| **Quality gates** | GitHub Actions workflows that are required status checks on `main`. |

### 1.4 Key design decisions (summary of ADRs)

| Decision | Chosen | Alternatives | Why |
|---|---|---|---|
| Orchestration | Code-driven pipeline with agent steps | One big autonomous agent | Predictable, testable, cheaper, easy to explain |
| Agent runtime | Own loop on the Messages API | Claude Managed Agents, Claude Agent SDK | Full visibility of every token and tool call; best for learning. Managed Agents is a good "v2" ADR. |
| Coder vs tests | Separate agents | One agent writes both | Avoids the coder writing tests that match its own bugs |
| Merge policy | Human merges after gates | Auto-merge | Agent output is never trusted blindly |
| Where agents run | GitHub Actions runner | Separate server | No infra to host; secrets stay in GitHub |

---

## 2. Low-level design

### 2.1 Repository layout

```
spec-to-pr-factory/
├── .github/
│   ├── workflows/
│   │   ├── ci.yml              # ruff, mypy, pytest + coverage gate
│   │   ├── codeql.yml          # CodeQL security scan
│   │   └── factory-run.yml     # the factory itself
│   ├── ISSUE_TEMPLATE/
│   │   └── factory-spec.yml    # spec issue form
│   ├── pull_request_template.md
│   ├── dependabot.yml
│   └── CODEOWNERS
├── src/factory/
│   ├── cli.py                  # `factory run ...`
│   ├── config.py               # models, budgets, paths
│   ├── spec/                   # models.py, parser.py
│   ├── agents/                 # base.py, planner.py, coder.py, test_writer.py
│   ├── tools/                  # sandbox.py, fs_tools.py, command_tools.py
│   ├── pipeline/               # orchestrator.py, verifier.py
│   ├── github/                 # publisher.py
│   ├── llm/                    # client.py (wraps anthropic SDK, records usage)
│   ├── cost/                   # pricing.py, ledger.py, report.py
│   └── prompts/                # planner.md, coder.md, test_writer.md
├── target/                     # the small app the factory builds features into
├── specs/                      # example specs
├── tests/                      # unit tests for the factory itself
├── docs/
│   ├── architecture.md         # this file
│   ├── adr/                    # 0001-own-agent-loop.md, ...
│   └── github-setup.md         # rulesets, secrets, permissions
├── runs/ledger.jsonl           # cost history
├── CLAUDE.md
├── CONTRIBUTING.md
├── SECURITY.md
├── LICENSE
├── pyproject.toml
└── README.md
```

### 2.2 Core data models

```mermaid
classDiagram
    class Spec {
        +str id
        +str title
        +str summary
        +list~str~ requirements
        +list~str~ acceptance_criteria
        +list~str~ out_of_scope
    }
    class Plan {
        +str spec_id
        +list~Task~ tasks
        +list~str~ files_to_create
        +list~str~ files_to_modify
    }
    class Task {
        +str id
        +str description
        +list~str~ acceptance_criteria
    }
    class UsageRecord {
        +str run_id
        +str agent
        +str model
        +int input_tokens
        +int output_tokens
        +int cache_read_tokens
        +int cache_write_tokens
        +float cost_usd
    }
    class RunLedger {
        +str run_id
        +list~UsageRecord~ records
        +total_cost() float
        +by_agent() dict
    }
    Spec --> Plan : planner
    Plan "1" *-- "many" Task
    RunLedger "1" *-- "many" UsageRecord
```

### 2.3 The agent loop

Each tool-using agent runs the same loop (in `agents/base.py`):

```mermaid
flowchart TD
    A[Build request:\nsystem prompt + tools + messages] --> B[Call Claude]
    B --> C[Record usage in ledger]
    C --> D{stop_reason}
    D -- tool_use --> E[Validate tool input\nrun tool in sandbox]
    E --> F[Append tool_result\nto messages]
    F --> G{Budget left?\nturns, tokens, dollars}
    G -- yes --> B
    G -- no --> H[Stop: budget exceeded]
    D -- end_turn --> I[Return result]
    D -- refusal / max_tokens --> J[Stop with error]
```

Rules the loop enforces:
- **Budgets:** max turns, max tokens and max dollars per agent and per run.
- **Append-only history:** messages are only appended, which keeps prompt caching effective.
- **Prompt caching:** system prompt and tool definitions are stable and cached.
- **Errors as data:** a failed tool returns `is_error: true` so the model can recover.

### 2.4 Sandbox and safety

| Threat | Mitigation |
|---|---|
| Coder weakens the tests it is judged by | Test-writer output is a protected path for the coder; the test writer may only write `target/tests/` |
| Agent writes outside the project | `Sandbox.resolve()` rejects any path that is not inside `target/` after resolving symlinks and `..` |
| Agent runs arbitrary commands | `run_check` only accepts a check name (`pytest`, `ruff_check`, `ruff_format`, `mypy`); each maps to a fixed argument list, run without a shell and with credential-like environment variables removed |
| Prompt injection in the spec | Spec is wrapped as untrusted data; agents cannot reach secrets or the network; output still has to pass gates and human review |
| Secrets leaking | `ANTHROPIC_API_KEY` is a repo secret, only exposed to the factory job; workflow uses least-privilege `permissions:` |
| Runaway cost | Per-run dollar budget enforced by the ledger before each call |
| Bad code merged | Required checks + required human review on `main`; no auto-merge |

### 2.5 Cost accounting

For each API response the client reads `response.usage` and computes:

```
cost = input_tokens       * price_in
     + output_tokens      * price_out
     + cache_read_tokens  * price_cache_read
     + cache_write_tokens * price_cache_write
```

Prices live in `cost/pricing.py` (one row per model, dated, with a link to the pricing page).
Outputs:
- PR comment and Actions job summary: a table of tokens and dollars per agent, plus total.
- `runs/ledger.jsonl`: one line per run for trend charts.

### 2.6 GitHub configuration

| Setting | Value |
|---|---|
| Ruleset on `main` | Require PR, 1 approval, required checks: `lint`, `typecheck`, `test`, `CodeQL`; block force push and deletion |
| Secrets | `ANTHROPIC_API_KEY`, `FACTORY_APP_PRIVATE_KEY` (plus variable `FACTORY_APP_CLIENT_ID`) |
| Factory workflow permissions | `GITHUB_TOKEN`: `contents: read` only. Writes use a GitHub App token scoped to contents, issues and pull requests (see ADR 0006) |
| CI workflow permissions | `contents: read` |
| Dependabot | Weekly, pip and github-actions |

### 2.7 Distribution: reusable Action and pip CLI

The same core package is reached through three entry points:

```mermaid
flowchart LR
    subgraph Core["factory core package (src/factory)"]
        O[Orchestrator + agents + ledger]
    end
    CLI["pip / pipx CLI\nfactory run --spec file.md"] --> O
    OWN["This repo's\nfactory-run.yml"] --> O
    ACT["Composite action\nvikrantbains123/spec-to-pr-factory@v1"] --> O
    ADOPT["Adopter repo workflow\n+ their ANTHROPIC_API_KEY secret"] --> ACT
```

| Piece | Detail |
|---|---|
| `action.yml` | `runs.using: composite`: setup-python, install uv, `uv tool install spec-to-pr-factory==<pinned>`, `factory run --issue ${{ github.event.issue.number }}` |
| Inputs | `anthropic-api-key` (required), `model` (default `claude-opus-5-5`), `max-cost-usd`, `target-dir`, `coverage-threshold` |
| Outputs | `pr-url`, `total-cost-usd` |
| Versioning | Semver tags (`v1.2.0`) plus a moving major tag (`v1`); adopters pin `@v1` or a commit SHA |
| PyPI | Released from a tag by `release.yml` with trusted publishing (OIDC), so no stored token |
| Adopter security | The key is the adopter's own secret; the action asks only for the permissions it needs; it never auto-merges |

Why a composite action and not Docker or JavaScript: the factory is Python, a composite action reuses the PyPI package with no image to build or host, and it starts faster than a Docker action.
