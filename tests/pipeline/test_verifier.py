from pathlib import Path

from factory.pipeline.verifier import VERIFY_ORDER, verify


def test_all_checks_pass(tmp_path: Path) -> None:
    report = verify(tmp_path, runner=lambda argv, cwd, env: (0, "ok"))

    assert report.passed
    assert [c.name for c in report.checks] == list(VERIFY_ORDER)
    assert report.feedback() == ""


def test_failures_become_feedback(tmp_path: Path) -> None:
    def runner(argv: list[str], cwd: Path, env: dict[str, str]) -> tuple[int, str]:
        return (1, "E   assert 1 == 2") if "pytest" in argv else (0, "ok")

    report = verify(tmp_path, runner=runner)

    assert not report.passed
    assert report.feedback() == "## pytest failed\nE   assert 1 == 2"
    assert report.summary_line().endswith("pytest ❌")
