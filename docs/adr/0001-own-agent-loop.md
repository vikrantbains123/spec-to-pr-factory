# ADR 0001: Build our own agent loop on the Claude Messages API

- **Status:** Accepted
- **Date:** 2026-12-11

## Context

The factory needs agents that call tools (read and write files, run tests) in a loop until a task is done.

## Decision

Write our own agent loop on the Messages API: our code runs the `tool_use` loop with the Anthropic Python SDK.

## Alternatives

- **Claude Managed Agents**: Anthropic hosts the loop and a sandbox container per session.
  Rejected for now: less visibility into each step and token, and it is a beta service.
- **Claude Agent SDK**: the Claude Code harness as a library, with built-in file and shell tools.
  Rejected for now: it hides the loop we want to learn from and explain.

## Consequences

- **Good:** every request, tool call and token is visible to our code, which makes per-agent cost tracking exact and the system easy to explain.
- **Good:** no beta dependency; runs on a plain GitHub Actions runner.
- **Good:** we control the sandbox, budgets and retry policy, and can unit test them with a fake client.
- **Bad:** we own more code (loop, sandbox, context management) than with options 2 or 3.
- **Revisit:** a later ADR can compare a Managed Agents version on cost and quality using the same eval specs.
