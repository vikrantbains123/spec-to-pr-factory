from pathlib import Path

import pytest

from factory.agents.base import AgentLoopError, ToolLoopAgent
from factory.agents.coder import Coder
from factory.cost.ledger import RunLedger
from factory.llm.client import LLMClient
from factory.spec.models import Plan, Spec, Task
from factory.tools.registry import ToolRegistry
from factory.tools.sandbox import Sandbox
from tests.fakes import FakeMessages, make_message, tool_turn, tool_use

SPEC = Spec(id="s", title="t", summary="s", requirements=["r"], acceptance_criteria=["a"])
PLAN = Plan(
    summary="s",
    tasks=[Task(id="T1", description="d", files=["target/m.py"], acceptance_criteria=["a"])],
    files_to_create=["target/m.py"],
    files_to_modify=[],
    risks=[],
)


@pytest.fixture
def tools(tmp_path: Path) -> ToolRegistry:
    (tmp_path / "target").mkdir()
    return ToolRegistry(Sandbox(tmp_path), runner=lambda argv, cwd, env: (0, "all good"))


def test_coder_runs_tools_until_end_turn(tools: ToolRegistry) -> None:
    fake = FakeMessages(
        tool_turn(
            tool_use("write_file", {"path": "target/m.py", "content": "x = 1\n"}, "t1"),
            tool_use("write_file", {"path": "/etc/passwd", "content": "x"}, "t2"),
        ),
        tool_turn(tool_use("run_check", {"name": "pytest"}, "t3")),
        make_message(text="Implemented m.py"),
    )
    coder = Coder(LLMClient(fake, RunLedger(run_id="r")), tools)

    result = coder.implement(SPEC, PLAN)

    assert result.final_text == "Implemented m.py"
    assert result.turns == 3
    assert result.files_written == ["target/m.py"]
    assert (tools.sandbox.target_root / "m.py").read_text() == "x = 1\n"

    # Both tool results went back together in one user message; the bad path is an error.
    results = fake.requests[1]["messages"][2]["content"]
    assert [r["tool_use_id"] for r in results] == ["t1", "t2"]
    assert [r["is_error"] for r in results] == [False, True]
    # The spec and plan are wrapped as data; tools are offered on every call.
    first_prompt = fake.requests[0]["messages"][0]["content"]
    assert "<spec>" in first_prompt and "<plan>" in first_prompt
    assert all("tools" in r for r in fake.requests)


def test_feedback_from_a_failed_attempt_is_included(tools: ToolRegistry) -> None:
    fake = FakeMessages(make_message(text="fixed"))
    Coder(LLMClient(fake, RunLedger(run_id="r")), tools).implement(SPEC, PLAN, feedback="mypy: X")

    assert "mypy: X" in fake.requests[0]["messages"][0]["content"]


def test_loop_stops_at_max_turns(tools: ToolRegistry) -> None:
    fake = FakeMessages(*[tool_turn(tool_use("list_dir", {"path": "target"})) for _ in range(3)])
    agent = ToolLoopAgent(LLMClient(fake, RunLedger(run_id="r")), tools, max_turns=3)

    with pytest.raises(AgentLoopError, match="3 turns"):
        agent.run("sys", "task")


def test_loop_stops_on_truncated_output(tools: ToolRegistry) -> None:
    fake = FakeMessages(make_message(stop_reason="max_tokens"))
    agent = ToolLoopAgent(LLMClient(fake, RunLedger(run_id="r")), tools)

    with pytest.raises(AgentLoopError, match="max_tokens"):
        agent.run("sys", "task")
