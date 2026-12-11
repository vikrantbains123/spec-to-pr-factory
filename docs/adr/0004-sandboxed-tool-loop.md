# ADR 0004: The coder works through four sandboxed tools in a bounded loop

- **Status:** Accepted
- **Date:** 2026-12-11

## Context

The Coder agent must read code, write code and run checks until the feature works. Giving a model
the ability to write files and run commands is the riskiest part of the factory: a confused model,
or a malicious spec, could try to change files outside the project, read secrets, or run anything.

## Decision

- The coder gets exactly four tools: `list_dir`, `read_file`, `write_file`, `run_check`.
- Every path goes through `Sandbox.resolve()`, which resolves `..` and symlinks *first* and then
  refuses anything outside `target/`.
- `run_check` takes only a check **name** from an allow-list; each name maps to a fixed argument
  list, run without a shell, with a timeout, and with credential-like variables removed from the
  environment.
- Tool schemas use `strict: true`, so tool inputs always match the schema.
- Tool failures are returned to the model as `is_error` results so it can correct itself.
- The loop is bounded by a turn limit (default 40) and by the run's dollar budget.

## Alternatives

- **A general `bash` tool**: far more flexible, but impossible to make safe without a container
  sandbox. Rejected.
- **Claude's text editor tool** (`str_replace_based_edit_tool`): saves tokens on large files with
  partial edits. Deferred; whole-file writes are simpler while `target/` is small.
- **Running the agent inside a container**: stronger isolation. Deferred; the GitHub Actions runner
  is already a throwaway VM, and the path sandbox covers the main risk.

## Consequences

- **Good:** the attack surface is four small, unit-tested functions.
- **Good:** the CI gates also run on `target/`, so agent-written code meets the same bar as ours.
- **Bad:** whole-file writes cost more output tokens than targeted edits.
- **Revisit:** when `target/` grows or specs need new dependencies, consider the text editor tool
  and a containerised runner.
