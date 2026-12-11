"""Orchestrator: the code-driven pipeline that runs one spec end to end.

spec -> Planner -> Test writer -> Coder -> Verifier --pass--> done
                                    ^          |
                                    +-- fail --+   (up to max_repair_rounds)
"""

from pathlib import Path

from pydantic import BaseModel

from factory.agents.coder import Coder
from factory.agents.planner import Planner
from factory.agents.test_writer import TestWriter, make_test_writer_tools
from factory.llm.client import LLMClient
from factory.pipeline.verifier import VerificationReport, verify
from factory.spec.models import Plan, Spec
from factory.tools.command_tools import Runner, _subprocess_runner
from factory.tools.registry import ToolRegistry
from factory.tools.sandbox import Sandbox

DEFAULT_REPAIR_ROUNDS = 3


class RunResult(BaseModel):
    plan: Plan
    test_files: list[str]
    files_written: list[str]
    rounds: int
    verification: VerificationReport

    @property
    def passed(self) -> bool:
        return self.verification.passed


class Orchestrator:
    def __init__(
        self,
        llm: LLMClient,
        repo_root: Path,
        runner: Runner = _subprocess_runner,
        max_repair_rounds: int = DEFAULT_REPAIR_ROUNDS,
    ) -> None:
        self._llm = llm
        self._sandbox = Sandbox(repo_root)
        self._runner = runner
        self._max_rounds = max_repair_rounds

    def run(self, spec: Spec) -> RunResult:
        plan = Planner(self._llm).plan(spec)

        tests = TestWriter(self._llm, make_test_writer_tools(self._sandbox, self._runner))
        test_files = tests.write_tests(spec, plan).files_written

        # The coder can read the new tests but not edit them, so it can't "pass" by
        # weakening them.
        coder_tools = ToolRegistry(self._sandbox, self._runner, protected_paths=set(test_files))
        coder = Coder(self._llm, coder_tools)

        feedback: str | None = None
        report = VerificationReport(checks=[])
        rounds = 0
        for rounds in range(1, self._max_rounds + 1):  # noqa: B007
            coder.implement(spec, plan, feedback=feedback)
            report = verify(self._sandbox.repo_root, self._runner)
            if report.passed:
                break
            feedback = report.feedback()

        return RunResult(
            plan=plan,
            test_files=test_files,
            files_written=sorted(set(test_files) | coder_tools.files_written),
            rounds=rounds,
            verification=report,
        )
