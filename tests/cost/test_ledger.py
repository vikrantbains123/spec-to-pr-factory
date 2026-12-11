import pytest

from factory.cost.ledger import BudgetExceededError, RunLedger, UsageRecord
from factory.cost.report import markdown_report


def _record(
    agent: str, inp: int, out: int, cache_read_tokens: int = 0, cache_write_tokens: int = 0
) -> UsageRecord:
    return UsageRecord(
        agent=agent,
        model="claude-opus-5-5",
        input_tokens=inp,
        output_tokens=out,
        cache_read_tokens=cache_read_tokens,
        cache_write_tokens=cache_write_tokens,
    )


def test_cost_uses_all_four_token_prices() -> None:
    # Opus 5.5: $4 in, $20 out, $0.20 cache read, $5 cache write per million.
    r = _record(
        "coder", 1_000_000, 1_000_000, cache_read_tokens=1_000_000, cache_write_tokens=1_000_000
    )
    assert r.cost_usd == pytest.approx(4 + 20 + 0.20 + 5)


def test_by_agent_sums_calls_and_cost() -> None:
    ledger = RunLedger(run_id="r1")
    ledger.add(_record("planner", 1_000, 500))
    ledger.add(_record("coder", 2_000, 1_000))
    ledger.add(_record("coder", 2_000, 1_000))

    totals = ledger.by_agent()

    assert totals["coder"].calls == 2
    assert totals["coder"].input_tokens == 4_000
    assert ledger.total_cost() == pytest.approx(
        totals["planner"].cost_usd + totals["coder"].cost_usd
    )


def test_budget_blocks_further_calls_once_spent() -> None:
    ledger = RunLedger(run_id="r1", max_cost_usd=0.01)
    ledger.ensure_within_budget()  # nothing spent yet
    ledger.add(_record("coder", 10_000, 0))  # $0.04
    with pytest.raises(BudgetExceededError):
        ledger.ensure_within_budget()


def test_no_budget_means_no_limit() -> None:
    ledger = RunLedger(run_id="r1")
    ledger.add(_record("coder", 10_000_000, 0))
    ledger.ensure_within_budget()


def test_markdown_report_lists_agents_and_total() -> None:
    ledger = RunLedger(run_id="r1")
    ledger.add(_record("planner", 1_000, 500))
    ledger.add(
        UsageRecord(
            agent="coder", model="claude-opus-5", input_tokens=10, output_tokens=10, fallback=True
        )
    )

    report = markdown_report(ledger)

    assert "| planner | 1 | 1,000 | 500 |" in report
    assert "**Total**" in report
    assert "fallback model" in report
