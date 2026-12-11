import subprocess
import sys
from pathlib import Path

import pytest

from factory.tools import command_tools
from factory.tools.command_tools import MAX_OUTPUT_CHARS, run_check, scrubbed_env


def test_run_check_uses_fixed_argv_and_reports_failure(tmp_path: Path) -> None:
    calls: list[list[str]] = []

    def runner(argv: list[str], cwd: Path, env: dict[str, str]) -> tuple[int, str]:
        calls.append(argv)
        return 1, "1 failed"

    result = run_check("pytest", tmp_path, runner)

    assert calls[0][:3] == [sys.executable, "-m", "pytest"]
    assert not result.passed
    assert result.summary().startswith("pytest: FAILED (exit 1)")


def test_unknown_check_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="allowed"):
        run_check("rm -rf /", tmp_path, lambda *a: (0, ""))


def test_long_output_is_truncated(tmp_path: Path) -> None:
    result = run_check("mypy", tmp_path, lambda *a: (0, "x" * (MAX_OUTPUT_CHARS * 2)))
    assert result.passed
    assert result.output.startswith("...(truncated)...")


def test_secrets_are_removed_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setenv("GITHUB_TOKEN", "ghp")
    monkeypatch.setenv("HARMLESS", "ok")

    env = scrubbed_env()

    assert "ANTHROPIC_API_KEY" not in env and "GITHUB_TOKEN" not in env
    assert env["HARMLESS"] == "ok"


def test_subprocess_runner_runs_and_times_out(monkeypatch: pytest.MonkeyPatch) -> None:
    code, out = command_tools._subprocess_runner(
        [sys.executable, "-c", "print('hi')"], Path("."), scrubbed_env()
    )
    assert (code, out.strip()) == (0, "hi")

    def boom(*args: object, **kwargs: object) -> None:
        raise subprocess.TimeoutExpired(cmd="x", timeout=1)

    monkeypatch.setattr(subprocess, "run", boom)
    code, out = command_tools._subprocess_runner(["x"], Path("."), {})
    assert code == 124 and "Timed out" in out
