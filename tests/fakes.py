"""Test doubles. Tests never call the real API."""

from collections.abc import Iterator
from contextlib import contextmanager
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
    content: list[dict[str, Any]] | None = None,
) -> BetaMessage:
    if content is None:
        content = [{"type": "text", "text": text}] if stop_reason != "refusal" else []
    return BetaMessage.model_validate(
        {
            "id": "msg_test",
            "type": "message",
            "role": "assistant",
            "model": model,
            "content": content,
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

    @contextmanager
    def stream(self, **kwargs: Any) -> Iterator["_FakeStream"]:
        self.requests.append(kwargs)
        yield _FakeStream(self._responses.pop(0))


class _FakeStream:
    def __init__(self, message: BetaMessage) -> None:
        self._message = message

    def get_final_message(self) -> BetaMessage:
        return self._message


def tool_use(name: str, tool_input: dict[str, Any], block_id: str = "toolu_1") -> dict[str, Any]:
    return {"type": "tool_use", "id": block_id, "name": name, "input": tool_input}


def tool_turn(*blocks: dict[str, Any]) -> BetaMessage:
    """A response in which Claude asks to call one or more tools."""
    return make_message(stop_reason="tool_use", content=list(blocks))
