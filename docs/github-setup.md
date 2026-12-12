# GitHub setup

How this repository is configured, and why. Useful if you fork it or adopt the same setup.

## Merge settings

Settings → General → Pull Requests

| Setting | Value | Why |
|---|---|---|
| Allow squash merging | On, default message "Pull request title and description" | One PR = one commit on `main`, readable history |
| Allow merge commits / rebase merging | Off | Keeps history linear and consistent |
| Automatically delete head branches | On | No stale branches |

## Ruleset `protect-main`

Settings → Rules → Rulesets. Target: the default branch. Enforcement: Active.

| Rule | Why |
|---|---|
| Restrict deletions | `main` can't be deleted |
| Block force pushes | History on `main` can't be rewritten |
| Require a pull request before merging | Every change is reviewed and gated |
| Require status checks: `lint`, `typecheck`, `test`, `CodeQL (python)`, `CodeQL (actions)` | **The merge gate**: a red check blocks the merge button |
| Require branches to be up to date | Checks run against the latest `main`, not a stale base |

Required approvals is 0 while the project has a single maintainer (GitHub doesn't allow approving your own PR).
Factory PRs are authored by the factory's GitHub App bot, so the maintainer can approve them; raising
required approvals to 1 would force a human approval on every agent-written change, but would also block
the maintainer's own PRs. That trade-off is a choice for each repository.

## CI gates

| Check | Workflow | Fails when |
|---|---|---|
| `lint` | `ci.yml` | ruff finds a lint error or unformatted file |
| `typecheck` | `ci.yml` | mypy (strict) finds a type error |
| `test` | `ci.yml` | a test fails or coverage drops below 80% |
| `CodeQL (python)` / `CodeQL (actions)` | `codeql.yml` | CodeQL finds a security issue in the code or the workflows |

All workflows use least-privilege `permissions:` (`contents: read` by default).

## Supply chain

- **Dependabot** opens grouped weekly PRs for Python dependencies (`uv.lock`) and GitHub Actions.
- **Secret scanning and push protection**: Settings → Code security, turned on.
- **Private vulnerability reporting**: Settings → Code security, turned on (see `SECURITY.md`).

## Secrets

| Name | Kind | Used by | Added in |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | Secret | factory workflow only | M2 |
| `FACTORY_APP_PRIVATE_KEY` | Secret | factory workflow (GitHub App token) | M6 |
| `FACTORY_APP_CLIENT_ID` | Variable | factory workflow (GitHub App token) | M6 |
| `FACTORY_MAX_COST_USD` | Variable, optional | factory workflow | M6 |

See [factory-setup.md](factory-setup.md) for creating the GitHub App.
