"""Run ledger: one record per model attempt, rolled up per agent and per run."""

from collections import defaultdict
from datetime import UTC, datetime

from pydantic import BaseModel, Field

from factory.cost.pricing import price_for

_PER_MILLION = 1_000_000


class BudgetExceededError(RuntimeError):
    """Raised before a call when the run has already spent its dollar budget."""


class UsageRecord(BaseModel):
    """Token usage of one model attempt, and what it cost."""

    agent: str
    model: str
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    cache_read_tokens: int = Field(default=0, ge=0)
    cache_write_tokens: int = Field(default=0, ge=0)
    fallback: bool = False

    @property
    def cost_usd(self) -> float:
        p = price_for(self.model)
        return (
            self.input_tokens * p.input
            + self.output_tokens * p.output
            + self.cache_read_tokens * p.cache_read
            + self.cache_write_tokens * p.cache_write
        ) / _PER_MILLION


class AgentTotals(BaseModel):
    """Summed usage for one agent within a run."""

    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    cost_usd: float = 0.0


class RunLedger(BaseModel):
    """Every usage record of one factory run, with an optional dollar budget."""

    run_id: str
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    max_cost_usd: float | None = Field(default=None, gt=0)
    records: list[UsageRecord] = Field(default_factory=list)

    def add(self, record: UsageRecord) -> None:
        self.records.append(record)

    def total_cost(self) -> float:
        return sum(r.cost_usd for r in self.records)

    def by_agent(self) -> dict[str, AgentTotals]:
        totals: dict[str, AgentTotals] = defaultdict(AgentTotals)
        for r in self.records:
            t = totals[r.agent]
            t.calls += 1
            t.input_tokens += r.input_tokens
            t.output_tokens += r.output_tokens
            t.cache_read_tokens += r.cache_read_tokens
            t.cache_write_tokens += r.cache_write_tokens
            t.cost_usd += r.cost_usd
        return dict(totals)

    def ensure_within_budget(self) -> None:
        """Call before each API request so a run can't keep spending past its budget."""
        if self.max_cost_usd is not None and self.total_cost() >= self.max_cost_usd:
            raise BudgetExceededError(
                f"Run {self.run_id} spent ${self.total_cost():.4f}, "
                f"budget is ${self.max_cost_usd:.2f}"
            )
