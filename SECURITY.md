# Security Policy

## Reporting a vulnerability

Please **do not open a public issue** for security problems.
Use GitHub's [private vulnerability reporting](https://github.com/vikrantbains123/spec-to-pr-factory/security/advisories/new) instead.
You can expect a first response within 7 days.

## Design notes

This project runs LLM agents that write code, so it treats safety as part of the design:

- Spec text is treated as untrusted input.
- Agents can only write inside a sandboxed target directory and run allow-listed commands.
- API keys are stored as GitHub Actions secrets and exposed only to the job that needs them.
- Workflows use least-privilege `permissions:`.
- The factory never merges its own pull requests; required checks and a human review are enforced on `main`.

See [docs/architecture.md](docs/architecture.md#24-sandbox-and-safety) for details.
