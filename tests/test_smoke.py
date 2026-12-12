from pathlib import Path

import pytest
from typer.testing import CliRunner

from factory import __version__
from factory.cli import app


def test_version_command_prints_package_version() -> None:
    result = CliRunner().invoke(app, ["version"])
    assert result.exit_code == 0
    assert result.stdout.strip() == __version__


def test_ping_prints_reply_and_cost_report(monkeypatch: "pytest.MonkeyPatch") -> None:
    from factory.cost.ledger import RunLedger
    from factory.llm.client import LLMClient
    from tests.fakes import FakeMessages, make_message

    def fake_from_env(ledger: RunLedger) -> LLMClient:
        return LLMClient(FakeMessages(make_message(text="Hi factory!")), ledger)

    monkeypatch.setattr(LLMClient, "from_env", staticmethod(fake_from_env))

    result = CliRunner().invoke(app, ["ping"])

    assert result.exit_code == 0, result.output
    assert "Hi factory!" in result.stdout
    assert "| ping | 1 |" in result.stdout


def _fake_llm(monkeypatch: pytest.MonkeyPatch, text: str) -> None:
    from factory.cost.ledger import RunLedger
    from factory.llm.client import LLMClient
    from tests.fakes import FakeMessages, make_message

    def fake_from_env(ledger: RunLedger) -> LLMClient:
        return LLMClient(FakeMessages(make_message(text=text)), ledger)

    monkeypatch.setattr(LLMClient, "from_env", staticmethod(fake_from_env))


def test_plan_command_prints_plan_and_cost(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from tests.agents.test_planner import PLAN_JSON

    _fake_llm(monkeypatch, PLAN_JSON)
    spec = tmp_path / "s.md"
    spec.write_text("## Summary\nS\n## Requirements\n- R\n## Acceptance criteria\n- A\n")

    result = CliRunner().invoke(app, ["plan", "--spec", str(spec)])

    assert result.exit_code == 0, result.output
    assert "**T1** Implement slugify." in result.stdout
    assert "| planner | 1 |" in result.stdout
    assert "not covered by any task" in result.output  # "A" isn't in the fake plan


def test_plan_command_rejects_invalid_spec(tmp_path: Path) -> None:
    spec = tmp_path / "bad.md"
    spec.write_text("no sections here")

    result = CliRunner().invoke(app, ["plan", "--spec", str(spec)])

    assert result.exit_code == 2
    assert "Invalid spec" in result.output


def test_code_command_plans_then_codes(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from factory.llm.client import LLMClient
    from tests.agents.test_planner import PLAN_JSON
    from tests.fakes import FakeMessages, make_message, tool_turn, tool_use

    responses = FakeMessages(
        make_message(text=PLAN_JSON),
        tool_turn(tool_use("write_file", {"path": "target/textutils.py", "content": "x = 1\n"})),
        make_message(text="Done: added textutils."),
    )
    monkeypatch.setattr(
        LLMClient, "from_env", staticmethod(lambda ledger: LLMClient(responses, ledger))
    )
    (tmp_path / "target").mkdir()
    spec = tmp_path / "s.md"
    spec.write_text("## Summary\nS\n## Requirements\n- R\n## Acceptance criteria\n- A\n")

    result = CliRunner().invoke(app, ["code", "--spec", str(spec), "--repo-root", str(tmp_path)])

    assert result.exit_code == 0, result.output
    assert "Coder finished in 2 turns" in result.stdout
    assert "- target/textutils.py" in result.stdout
    assert "| coder | 2 |" in result.stdout and "| planner | 1 |" in result.stdout


def test_run_command_reports_verification(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from factory.llm.client import LLMClient
    from factory.pipeline import orchestrator
    from factory.pipeline.verifier import CheckOutcome, VerificationReport
    from tests.agents.test_planner import PLAN_JSON
    from tests.fakes import FakeMessages, make_message

    responses = FakeMessages(
        make_message(text=PLAN_JSON), make_message(text="tests"), make_message(text="code")
    )
    monkeypatch.setattr(
        LLMClient, "from_env", staticmethod(lambda ledger: LLMClient(responses, ledger))
    )
    red = VerificationReport(checks=[CheckOutcome(name="pytest", passed=False, output="x")])
    monkeypatch.setattr(orchestrator, "verify", lambda root, runner: red)
    (tmp_path / "target").mkdir()
    spec = tmp_path / "s.md"
    spec.write_text("## Summary\nS\n## Requirements\n- R\n## Acceptance criteria\n- A\n")

    result = CliRunner().invoke(
        app,
        ["run", "--spec", str(spec), "--repo-root", str(tmp_path), "--max-repair-rounds", "1"],
    )

    assert result.exit_code == 3
    assert "Verification after 1 round(s)" in result.stdout
    assert "pytest ❌" in result.stdout
    assert "still failing" in result.output


def test_run_from_issue_json_writes_pr_files(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import json

    from factory.llm.client import LLMClient
    from factory.pipeline import orchestrator
    from factory.pipeline.verifier import CheckOutcome, VerificationReport
    from tests.agents.test_planner import PLAN_JSON
    from tests.fakes import FakeMessages, make_message
    from tests.spec.test_parser import ISSUE_FORM_BODY

    responses = FakeMessages(
        make_message(text=PLAN_JSON), make_message(text="tests"), make_message(text="code")
    )
    monkeypatch.setattr(
        LLMClient, "from_env", staticmethod(lambda ledger: LLMClient(responses, ledger))
    )
    green = VerificationReport(checks=[CheckOutcome(name="pytest", passed=True, output="ok")])
    monkeypatch.setattr(orchestrator, "verify", lambda root, runner: green)
    (tmp_path / "target").mkdir()
    issue = tmp_path / "issue.json"
    issue.write_text(json.dumps({"number": 5, "title": "[spec] Slugify", "body": ISSUE_FORM_BODY}))
    out = tmp_path / "out"

    result = CliRunner().invoke(
        app,
        ["run", "--issue-json", str(issue), "--repo-root", str(tmp_path), "--out-dir", str(out)],
    )

    assert result.exit_code == 0, result.output
    assert (out / "branch.txt").read_text().strip() == "factory/5-slugify"
    assert (out / "pr_body.md").read_text().startswith("Closes #5")


def test_run_needs_a_spec_or_an_issue() -> None:
    result = CliRunner().invoke(app, ["run"])
    assert result.exit_code == 2
    assert "--spec or --issue-json" in result.output


def test_run_rejects_an_issue_without_a_valid_spec(tmp_path: Path) -> None:
    import json

    issue = tmp_path / "issue.json"
    issue.write_text(json.dumps({"number": 1, "title": "t", "body": "no sections"}))

    result = CliRunner().invoke(app, ["run", "--issue-json", str(issue)])

    assert result.exit_code == 2
    assert "Invalid spec" in result.output
