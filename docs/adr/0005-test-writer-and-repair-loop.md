# ADR 0005: A separate test writer, and a verify-and-repair loop judged by real checks

- **Status:** Accepted
- **Date:** 2026-12-11

## Context

If the same agent writes both the code and its tests, it can write tests that match its own
mistakes, or quietly weaken a test until it passes. We also need a reliable "done" signal:
an agent saying "it works" is not evidence.

## Decision

- A **Test-writer agent** writes tests from the acceptance criteria *before* any code exists.
  It may only write under `target/tests/` and may only run the formatter and linter.
- The **Coder** may read those tests but cannot overwrite them (they are protected paths,
  checked after resolving `..` and symlinks).
- A **Verifier** (plain code, not an LLM) runs ruff format, ruff check, mypy and pytest with the
  80% coverage gate, the same checks CI runs.
- If verification fails, the failure output goes back to the Coder as feedback, for up to
  3 rounds (configurable). If it still fails, the run exits non-zero.

## Alternatives

- **One agent writes code and tests**: fewer calls and cheaper, but it can grade its own homework.
  Rejected.
- **An LLM reviewer decides when the work is done**: flexible, but non-deterministic and costs
  tokens. Rejected; deterministic checks decide.
- **Unlimited repair rounds**: might eventually pass, but cost is unbounded. Rejected; the round
  limit plus the dollar budget bound every run.

## Consequences

- **Good:** the tests encode the spec, and the code is judged against them by the same tools CI uses.
- **Good:** an agent can't make a run pass by editing the tests it was given.
- **Bad:** more API calls per run (one extra agent, plus repair rounds).
- **Revisit:** if the test writer misreads a criterion, the coder can't fix the test. A later
  change could let the coder flag a suspected bad test for human review.
