"""Run LLMClient through the *real* Anthropic SDK, with only the network faked.

The other tests use a hand-written fake of the SDK, which can't catch the SDK itself
rejecting a request. This test would have caught the first production failure:
"Streaming is required for operations that may take longer than 10 minutes."
"""

import json

import anthropic
import httpx2

from factory.config import FALLBACK_BETA, AgentSettings
from factory.cost.ledger import RunLedger
from factory.llm.client import LLMClient

_EVENTS = [
    (
        "message_start",
        {
            "type": "message_start",
            "message": {
                "id": "msg_1",
                "type": "message",
                "role": "assistant",
                "model": "claude-opus-5-5",
                "content": [],
                "stop_reason": None,
                "stop_sequence": None,
                "usage": {"input_tokens": 1200, "output_tokens": 1},
            },
        },
    ),
    (
        "content_block_start",
        {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
    ),
    (
        "content_block_delta",
        {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "hi"}},
    ),
    ("content_block_stop", {"type": "content_block_stop", "index": 0}),
    (
        "message_delta",
        {
            "type": "message_delta",
            "delta": {"stop_reason": "end_turn", "stop_sequence": None},
            "usage": {"output_tokens": 300},
        },
    ),
    ("message_stop", {"type": "message_stop"}),
]
_SSE = "".join(f"event: {name}\ndata: {json.dumps(data)}\n\n" for name, data in _EVENTS)


def test_large_request_goes_through_the_real_sdk() -> None:
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(
            200, headers={"content-type": "text/event-stream"}, content=_SSE.encode()
        )

    sdk = anthropic.Anthropic(
        api_key="test-key",
        max_retries=0,
        http_client=anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(handler)),
    )
    ledger = RunLedger(run_id="contract")
    client = LLMClient.from_sdk(sdk, ledger)

    response = client.complete(
        agent="coder",
        settings=AgentSettings(max_tokens=32_000, effort="high"),
        system="sys",
        messages=[{"role": "user", "content": "hello"}],
    )

    assert response.content[0].type == "text" and response.content[0].text == "hi"
    body = json.loads(seen[0].content)
    assert body["stream"] is True
    assert body["max_tokens"] == 32_000
    assert body["fallbacks"] == "default"
    assert FALLBACK_BETA in seen[0].headers["anthropic-beta"]
    [record] = ledger.records
    assert (record.input_tokens, record.output_tokens) == (1200, 300)
