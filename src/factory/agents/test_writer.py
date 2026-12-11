"""Test-writer agent: turns acceptance criteria into tests, before any code exists."""

from factory.agents.base import AgentResult, ToolLoopAgent
from factory.agents.planner import render_spec
from factory.config import TARGET_DIR
from factory.prompts import load_prompt
from factory.spec.models import Plan, Spec
from factory.tools.command_tools import Runner, _subprocess_runner
from factory.tools.registry import ToolRegistry
from factory.tools.sandbox import Sandbox

TESTS_DIR = f"{TARGET_DIR}/tests"


def make_test_writer_tools(sandbox: Sandbox, runner: Runner = _subprocess_runner) -> ToolRegistry:
    """Writes only under target/tests/, and may only lint/format (the code doesn't exist yet)."""
    return ToolRegistry(
        sandbox, runner, write_prefix=TESTS_DIR, allowed_checks=("ruff_format", "ruff_check")
    )


class TestWriter(ToolLoopAgent):
    name = "test_writer"
    __test__ = False  # stop pytest from collecting this class because its name starts with Test

    def write_tests(self, spec: Spec, plan: Plan) -> AgentResult:
        task = f"{render_spec(spec)}\n\n<plan>\n{plan.model_dump_json(indent=2)}\n</plan>"
        return self.run(load_prompt("test_writer"), task)
