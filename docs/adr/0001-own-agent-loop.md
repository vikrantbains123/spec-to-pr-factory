# ADR 0001: Build our own agent loop on the Claude Messages API

- **Status:** Accepted
- **Date:** 2026-12-11

## Context

The factory needs agents that call tools (read and write files, run tests) in a loop until a task is done.
Options:

1. **Own loop on the Messages API**: we write the `tool_use` loop with the Anthropic Python SDK.
2. **Claude Managed Agents**: Anthropic hosts the loop and a sandbox container per session.
3. **Claude Agent SDK**: the Claude Code harness as a library, with built-in file and shell tools.

## Decision

Use option 1, our own loop on the Messages API.

## Consequences

- **Good:** every request, tool call and token is visible to our code, which makes per-agent cost tracking exact and the system easy to explain.
- **Good:** no beta dependency; runs on a plain GitHub Actions runner.
- **Good:** we control the sandbox, budgets and retry policy, and can unit test them with a fake client.
- **Bad:** we own more code (loop, sandbox, context management) than with options 2 or 3.
- **Revisit:** a later ADR can compare a Managed Agents version on cost and quality using the same eval specs.
