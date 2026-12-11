import pytest

from factory.config import DEFAULT_MODEL, FALLBACK_BETA, AgentSettings
from factory.cost.ledger import BudgetExceededError, RunLedger
from factory.llm.client import LLMClient, RefusalError
from tests.fakes import FakeMessages, make_message

_NO_CACHE = {"cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}


def _client(fake: FakeMessages, max_cost_usd: float | None = None) -> LLMClient:
    return LLMClient(fake, RunLedger(run_id="t", max_cost_usd=max_cost_usd))


def test_complete_sends_model_effort_and_fallback_settings() -> None:
    fake = FakeMessages(make_message())
    client = _client(fake)

    client.complete(
        agent="planner",
        settings=AgentSettings(effort="high"),
        system="sys",
        messages=[{"role": "user", "content": "hi"}],
    )

    req = fake.requests[0]
    assert req["model"] == DEFAULT_MODEL
    assert req["output_config"] == {"effort": "high"}
    assert req["betas"] == [FALLBACK_BETA]
    assert req["fallbacks"] == "default"
    assert "tools" not in req


def test_complete_passes_tools_when_given() -> None:
    fake = FakeMessages(make_message())
    tool = {"name": "read_file", "description": "d", "input_schema": {"type": "object"}}

    _client(fake).complete(
        agent="coder", settings=AgentSettings(), system="s", messages=[], tools=[tool]
    )

    assert fake.requests[0]["tools"] == [tool]


def test_usage_is_recorded_in_ledger() -> None:
    fake = FakeMessages(make_message(input_tokens=1_000, output_tokens=200, cache_read=300))
    client = _client(fake)

    client.complete(agent="planner", settings=AgentSettings(), system="s", messages=[])

    [rec] = client.ledger.records
    assert (rec.agent, rec.input_tokens, rec.output_tokens, rec.cache_read_tokens) == (
        "planner",
        1_000,
        200,
        300,
    )
    assert not rec.fallback


def test_fallback_iterations_are_recorded_per_model() -> None:
    iterations = [
        {
            "type": "message",
            "model": "claude-opus-5-5",
            "input_tokens": 100,
            "output_tokens": 0,
            **_NO_CACHE,
        },
        {
            "type": "fallback_message",
            "model": "claude-opus-5",
            "input_tokens": 100,
            "output_tokens": 40,
            **_NO_CACHE,
        },
    ]
    fake = FakeMessages(make_message(model="claude-opus-5", iterations=iterations))
    client = _client(fake)

    client.complete(agent="coder", settings=AgentSettings(), system="s", messages=[])

    models = [(r.model, r.fallback) for r in client.ledger.records]
    assert models == [("claude-opus-5-5", False), ("claude-opus-5", True)]


def test_refusal_raises_after_recording_usage() -> None:
    fake = FakeMessages(make_message(stop_reason="refusal"))
    client = _client(fake)

    with pytest.raises(RefusalError):
        client.complete(agent="coder", settings=AgentSettings(), system="s", messages=[])
    assert len(client.ledger.records) == 1


def test_budget_is_checked_before_calling_the_api() -> None:
    fake = FakeMessages(make_message(input_tokens=100_000), make_message())
    client = _client(fake, max_cost_usd=0.10)

    client.complete(agent="coder", settings=AgentSettings(), system="s", messages=[])  # $0.40
    with pytest.raises(BudgetExceededError):
        client.complete(agent="coder", settings=AgentSettings(), system="s", messages=[])
    assert len(fake.requests) == 1
