# ADR 0002: Record cost in one client wrapper, and opt into refusal fallbacks

- **Status:** Accepted
- **Date:** 2026-12-11

## Context

Cost per run is a headline feature, so no API call may skip cost accounting. Separately, Claude's
safety classifiers can decline a request (`stop_reason: "refusal"`), even for benign coding work,
which would stall a factory run.

## Decision

1. **All model calls go through `factory.llm.client.LLMClient`.** It checks the run's dollar budget
   *before* each request and writes a `UsageRecord` *after* it. Agents never touch the SDK directly.
2. **Prices live in one dated table** (`factory.cost.pricing`). An unknown model raises an error
   instead of silently costing $0.
3. **Server-side fallbacks are on** (`fallbacks: "default"`, beta `server-side-fallback-2026-07-01`):
   a declined request is re-run on the model Anthropic recommends for that refusal category.
   Because each attempt is billed at its own model's price, the client records every entry in
   `usage.iterations` separately, flagged `fallback=True` where relevant.

## Alternatives

N/A. No alternatives were formally considered for this decision.

## Consequences

- Cost tracking is impossible to forget, and easy to unit test with a fake client.
- A run can't overspend: the budget check happens before the money is spent.
- Fallback attempts show up in the cost report, so a reviewer can see when a different model wrote code.
- Prices must be updated by hand when they change; the `PRICES_AS_OF` date makes staleness visible.
