"""Run allow-listed quality checks on target/. No shell, fixed arguments, no secrets."""

import os
import subprocess  # nosec B404: only fixed, allow-listed argument lists are executed
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Literal

from factory.config import TARGET_DIR

CheckName = Literal["pytest", "ruff_check", "ruff_format", "mypy"]

# Each check is a fixed argv. The model picks a name; it can never supply arguments.
CHECKS: dict[str, list[str]] = {
    "pytest": [
        sys.executable, "-m", "pytest", TARGET_DIR, "-q", "-o", "addopts=",
        f"--cov={TARGET_DIR}", "--cov-report=term-missing", "--cov-fail-under=80",
        "-p", "no:cacheprovider",
    ],
    "ruff_check": [sys.executable, "-m", "ruff", "check", TARGET_DIR],
    "ruff_format": [sys.executable, "-m", "ruff", "format", TARGET_DIR],
    "mypy": [sys.executable, "-m", "mypy", TARGET_DIR],
}  # fmt: skip

TIMEOUT_SECONDS = 180
MAX_OUTPUT_CHARS = 8_000
_SECRET_MARKERS = ("KEY", "TOKEN", "SECRET", "PASSWORD")


class CheckResult:
    def __init__(self, name: str, returncode: int, output: str) -> None:
        self.name = name
        self.returncode = returncode
        self.output = output

    @property
    def passed(self) -> bool:
        return self.returncode == 0

    def summary(self) -> str:
        status = "PASSED" if self.passed else f"FAILED (exit {self.returncode})"
        return f"{self.name}: {status}\n{self.output}"


Runner = Callable[[list[str], Path, dict[str, str]], tuple[int, str]]


def _subprocess_runner(argv: list[str], cwd: Path, env: dict[str, str]) -> tuple[int, str]:
    try:
        proc = subprocess.run(  # noqa: S603  # nosec B603: argv comes from CHECKS only
            argv, cwd=cwd, env=env, capture_output=True, text=True, timeout=TIMEOUT_SECONDS
        )
    except subprocess.TimeoutExpired:
        return 124, f"Timed out after {TIMEOUT_SECONDS}s"
    return proc.returncode, proc.stdout + proc.stderr


def scrubbed_env() -> dict[str, str]:
    """The environment for checks, minus anything that looks like a credential."""
    return {k: v for k, v in os.environ.items() if not any(m in k.upper() for m in _SECRET_MARKERS)}


def run_check(name: str, repo_root: Path, runner: Runner = _subprocess_runner) -> CheckResult:
    if name not in CHECKS:
        raise ValueError(f"Unknown check {name!r}; allowed: {', '.join(CHECKS)}")
    code, output = runner(CHECKS[name], repo_root, scrubbed_env())
    if len(output) > MAX_OUTPUT_CHARS:
        output = "...(truncated)...\n" + output[-MAX_OUTPUT_CHARS:]
    return CheckResult(name, code, output.strip())
