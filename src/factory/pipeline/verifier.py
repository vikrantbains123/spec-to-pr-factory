"""Verifier: runs every quality check on target/ and turns failures into feedback.

Not an LLM: the verdict on the agents' work comes from the same tools CI uses.
"""

from pathlib import Path

from pydantic import BaseModel

from factory.tools.command_tools import Runner, _subprocess_runner, run_check

# Format first (it rewrites files), then the gates CI enforces.
VERIFY_ORDER = ("ruff_format", "ruff_check", "mypy", "pytest")


class CheckOutcome(BaseModel):
    name: str
    passed: bool
    output: str


class VerificationReport(BaseModel):
    checks: list[CheckOutcome]

    @property
    def passed(self) -> bool:
        return all(c.passed for c in self.checks)

    def feedback(self) -> str:
        """Failure output for the coder's next attempt."""
        return "\n\n".join(f"## {c.name} failed\n{c.output}" for c in self.checks if not c.passed)

    def summary_line(self) -> str:
        return ", ".join(f"{c.name} {'✅' if c.passed else '❌'}" for c in self.checks)


def verify(repo_root: Path, runner: Runner = _subprocess_runner) -> VerificationReport:
    outcomes = []
    for name in VERIFY_ORDER:
        result = run_check(name, repo_root, runner)
        outcomes.append(CheckOutcome(name=name, passed=result.passed, output=result.output))
    return VerificationReport(checks=outcomes)
