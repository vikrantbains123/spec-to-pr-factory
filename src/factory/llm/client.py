"""LLM client: the single place the factory talks to the Claude API.

Every response's token usage is written to the run ledger, so cost tracking
can't be forgotten by an individual agent.
"""

from contextlib import AbstractContextManager
from typing import Any, Protocol

import anthropic
from anthropic import transform_schema
from anthropic.types.beta import BetaMessage, BetaMessageParam
from pydantic import BaseModel, ValidationError

from factory.config import FALLBACK_BETA, AgentSettings
from factory.cost.ledger import RunLedger, UsageRecord


class MessageStream(Protocol):
    def get_final_message(self) -> BetaMessage: ...


class MessagesAPI(Protocol):
    """The slice of `anthropic.Anthropic().beta.messages` we use. Fakes implement this in tests."""

    def stream(self, **kwargs: Any) -> AbstractContextManager[MessageStream]: ...


class RefusalError(RuntimeError):
    """Claude (and any fallback model) declined the request."""


class StructuredOutputError(RuntimeError):
    """The response could not be parsed into the requested Pydantic model."""


class LLMClient:
    def __init__(self, messages_api: MessagesAPI, ledger: RunLedger) -> None:
        self._messages = messages_api
        self.ledger = ledger

    @classmethod
    def from_env(cls, ledger: RunLedger) -> "LLMClient":
        """Build a real client. Credentials come from ANTHROPIC_API_KEY or `ant auth login`."""
        return cls.from_sdk(anthropic.Anthropic(), ledger)

    @classmethod
    def from_sdk(cls, sdk: anthropic.Anthropic, ledger: RunLedger) -> "LLMClient":
        # The SDK's typed `stream()` signature is far richer than our Protocol; the
        # contract test in tests/llm/test_real_sdk_contract.py checks they really fit.
        messages: Any = sdk.beta.messages
        return cls(messages, ledger)

    def complete(
        self,
        *,
        agent: str,
        settings: AgentSettings,
        system: str,
        messages: list[BetaMessageParam],
        tools: list[dict[str, Any]] | None = None,
        output_schema: dict[str, Any] | None = None,
    ) -> BetaMessage:
        """Send one request, record its usage, and return the response."""
        self.ledger.ensure_within_budget()
        kwargs: dict[str, Any] = {
            "model": settings.model,
            "max_tokens": settings.max_tokens,
            "system": system,
            "messages": messages,
            "output_config": {"effort": settings.effort},
            "betas": [FALLBACK_BETA],
            "fallbacks": "default",
        }
        if tools:
            kwargs["tools"] = tools
        if output_schema is not None:
            kwargs["output_config"]["format"] = {"type": "json_schema", "schema": output_schema}
        # Always stream: agents use large max_tokens, and the SDK refuses non-streaming
        # requests that could run longer than its 10-minute HTTP timeout.
        with self._messages.stream(**kwargs) as stream:
            response = stream.get_final_message()
        self._record_usage(agent, response)
        if response.stop_reason == "refusal":
            raise RefusalError(f"{agent}: request declined ({response.stop_details})")
        return response

    def complete_structured[T: BaseModel](
        self,
        *,
        agent: str,
        settings: AgentSettings,
        system: str,
        messages: list[BetaMessageParam],
        output_model: type[T],
    ) -> T:
        """Ask for JSON matching `output_model` (structured outputs) and return it validated."""
        response = self.complete(
            agent=agent,
            settings=settings,
            system=system,
            messages=messages,
            output_schema=transform_schema(output_model),
        )
        if response.stop_reason == "max_tokens":
            raise StructuredOutputError(f"{agent}: output was cut off at max_tokens")
        text = "".join(b.text for b in response.content if b.type == "text")
        try:
            return output_model.model_validate_json(text)
        except ValidationError as e:
            raise StructuredOutputError(f"{agent}: invalid {output_model.__name__}: {e}") from e

    def _record_usage(self, agent: str, response: BetaMessage) -> None:
        usage = response.usage
        # With fallbacks, `usage.iterations` lists every attempt and the model that ran it;
        # top-level usage only covers the final attempt.
        if usage.iterations:
            for it in usage.iterations:
                if it.type not in ("message", "fallback_message"):
                    continue
                self.ledger.add(
                    UsageRecord(
                        agent=agent,
                        model=it.model or response.model,
                        input_tokens=it.input_tokens or 0,
                        output_tokens=it.output_tokens or 0,
                        cache_read_tokens=it.cache_read_input_tokens or 0,
                        cache_write_tokens=it.cache_creation_input_tokens or 0,
                        fallback=it.type == "fallback_message",
                    )
                )
            return
        self.ledger.add(
            UsageRecord(
                agent=agent,
                model=response.model,
                input_tokens=usage.input_tokens,
                output_tokens=usage.output_tokens,
                cache_read_tokens=usage.cache_read_input_tokens or 0,
                cache_write_tokens=usage.cache_creation_input_tokens or 0,
            )
        )
