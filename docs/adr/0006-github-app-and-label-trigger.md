# ADR 0006: Trigger runs with an issue label, and publish with a GitHub App token

- **Status:** Accepted
- **Date:** 2026-12-12

## Context

The factory must run in GitHub Actions, open a PR, and have that PR checked by the same required
gates as human PRs. Two constraints shape this:

- Events created with the built-in `GITHUB_TOKEN` do not start new workflow runs, so a PR opened
  with it would never get CI, and could never be merged.
- Issue text is written by anyone who can open an issue, so it must be treated as untrusted.

## Decision

- **Trigger:** the `issues: labeled` event with the label `factory`, plus manual `workflow_dispatch`.
  Only people with triage access or more can add labels, so this doubles as authorisation.
- **Identity:** a GitHub App installed on the repository. The workflow exchanges its private key for a
  short-lived installation token, scoped to contents, issues and pull requests.
- **Separation of concerns:** Python decides what the PR says and writes it to files
  (`branch.txt`, `pr_title.txt`, `pr_body.md`, ...). The workflow's shell only runs `git` and `gh`
  with those files. Untrusted text is never placed in a shell command through `${{ }}`.
- **Outcome handling:** checks pass → normal PR; checks still failing → draft PR marked
  "Needs a human"; any other error → a comment on the issue with a link to the logs.

## Alternatives

- **`GITHUB_TOKEN`**: no setup, but CI would never run on the factory's PRs. Rejected.
- **A personal access token (PAT)**: simple, but the PRs would appear to come from you (so you
  couldn't approve them), and a long-lived token tied to your account is a bigger risk. Rejected.
- **Trigger on every new issue**: convenient, but would let anyone spend the API budget. Rejected.

## Consequences

- **Good:** factory PRs are gated exactly like human PRs, and a human can approve them.
- **Good:** tokens are short-lived and least-privilege; secrets stay in GitHub.
- **Bad:** a one-time setup step (create the App, add a key and a client ID).
- **Revisit:** when packaging as a reusable Action (M9), adopters will need the same App setup;
  document it in the install guide.
