"""The agent loop shared by every tool-using agent.

Claude answers with either a final message (`end_turn`) or one or more `tool_use` blocks.
We run each requested tool, send all results back in one message, and repeat, until the
model is done or a budget runs out.
"""

from anthropic.types.beta import BetaMessageParam, BetaToolResultBlockParam
from pydantic import BaseModel

from factory.config import AgentSettings
from factory.llm.client import LLMClient
from factory.tools.registry import ToolRegistry

DEFAULT_MAX_TURNS = 40


class AgentLoopError(RuntimeError):
    """The loop stopped before the agent finished (turn limit, truncation, ...)."""


class AgentResult(BaseModel):
    final_text: str
    turns: int
    files_written: list[str]


class ToolLoopAgent:
    name = "agent"

    def __init__(
        self,
        llm: LLMClient,
        tools: ToolRegistry,
        settings: AgentSettings | None = None,
        max_turns: int = DEFAULT_MAX_TURNS,
    ) -> None:
        self._llm = llm
        self._tools = tools
        self._settings = settings or AgentSettings(effort="high", max_tokens=32_000)
        self._max_turns = max_turns

    def run(self, system: str, task: str) -> AgentResult:
        # History is append-only, which keeps prompt caching effective and replayed
        # thinking blocks valid.
        messages: list[BetaMessageParam] = [{"role": "user", "content": task}]
        for turn in range(1, self._max_turns + 1):
            response = self._llm.complete(
                agent=self.name,
                settings=self._settings,
                system=system,
                messages=messages,
                tools=self._tools.definitions,
            )
            # Send the assistant turn back exactly as received.
            messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason == "end_turn":
                text = "".join(b.text for b in response.content if b.type == "text")
                return AgentResult(
                    final_text=text,
                    turns=turn,
                    files_written=sorted(self._tools.files_written),
                )
            if response.stop_reason != "tool_use":
                raise AgentLoopError(f"{self.name}: stopped with {response.stop_reason!r}")

            results: list[BetaToolResultBlockParam] = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                outcome = self._tools.dispatch(block.name, dict(block.input))
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": outcome.content,
                        "is_error": outcome.is_error,
                    }
                )
            # All results go back in a single user message.
            messages.append({"role": "user", "content": results})

        raise AgentLoopError(f"{self.name}: no result after {self._max_turns} turns")
