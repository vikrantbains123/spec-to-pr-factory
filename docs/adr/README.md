# Architecture Decision Records

An ADR records one significant design decision. Every ADR here has the same four sections:

1. **Context**: the problem and the forces at play.
2. **Decision**: what we chose.
3. **Alternatives**: other options and why they were not chosen (`N/A` if none were considered).
4. **Consequences**: what gets better, what gets worse, and what to revisit.

ADRs are numbered and never deleted; a later ADR can supersede an earlier one.
To write a new one, copy [0000-template.md](0000-template.md).

| ADR | Title | Status |
|---|---|---|
| [0001](0001-own-agent-loop.md) | Build our own agent loop on the Claude Messages API | Accepted |
| [0002](0002-cost-ledger-and-fallbacks.md) | Record cost in one client wrapper, and opt into refusal fallbacks | Accepted |
| [0003](0003-structured-planner-output.md) | The planner returns a typed Plan via structured outputs | Accepted |
| [0004](0004-sandboxed-tool-loop.md) | The coder works through four sandboxed tools in a bounded loop | Accepted |
| [0005](0005-test-writer-and-repair-loop.md) | A separate test writer, and a verify-and-repair loop judged by real checks | Accepted |
| [0006](0006-github-app-and-label-trigger.md) | Trigger runs with an issue label, and publish with a GitHub App token | Accepted |
