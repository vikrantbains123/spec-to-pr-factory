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
It goes to 1 once the factory opens PRs as a bot, so a human must approve every agent-written change.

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

| Secret | Used by | Added in |
|---|---|---|
| `ANTHROPIC_API_KEY` | factory workflow only | M2 |
