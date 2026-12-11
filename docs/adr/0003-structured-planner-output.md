# ADR 0003: The planner returns a typed Plan via structured outputs

- **Status:** Accepted
- **Date:** 2026-12-11

## Context

Later stages (test writer, coder, PR publisher) need the plan as data: task list, file paths,
which acceptance criteria each task covers. Parsing free-form Markdown from a model is fragile.
The spec itself is written by a user and may contain prompt-injection attempts.

## Decision

- `Plan` is a Pydantic model. Its JSON schema is sent as `output_config.format` (structured outputs),
  so the API constrains the response to that schema; we still validate it with Pydantic.
- File paths in the plan are validated to stay inside `target/`: an invalid path fails the run
  before any code is written.
- The spec is wrapped in `<spec>` tags and the system prompt says to treat it as data.
- The CLI warns when an acceptance criterion isn't claimed by any task.

## Alternatives

N/A. No alternatives were formally considered for this decision.

## Consequences

- The plan is machine-checkable: path safety and criteria coverage are tested in code, not by eye.
- Changing the plan's shape is a code change with tests, reviewed in a PR.
- Prompt injection is reduced, not eliminated; the sandbox (M4), CI gates and human review are the real defences.
