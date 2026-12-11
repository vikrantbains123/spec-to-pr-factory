"""Test doubles. Tests never call the real API."""

from typing import Any

from anthropic.types.beta import BetaMessage


def make_message(
    *,
    text: str = "hello",
    model: str = "claude-opus-5-5",
    input_tokens: int = 100,
    output_tokens: int = 50,
    cache_read: int = 0,
    cache_write: int = 0,
    stop_reason: str = "end_turn",
    iterations: list[dict[str, Any]] | None = None,
) -> BetaMessage:
    return BetaMessage.model_validate(
        {
            "id": "msg_test",
            "type": "message",
            "role": "assistant",
            "model": model,
            "content": [{"type": "text", "text": text}] if stop_reason != "refusal" else [],
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "cache_read_input_tokens": cache_read,
                "cache_creation_input_tokens": cache_write,
                "iterations": iterations,
            },
        }
    )


class FakeMessages:
    """Records each request and returns queued responses in order."""

    def __init__(self, *responses: BetaMessage) -> None:
        self._responses = list(responses)
        self.requests: list[dict[str, Any]] = []

    def create(self, **kwargs: Any) -> BetaMessage:
        self.requests.append(kwargs)
        return self._responses.pop(0)
