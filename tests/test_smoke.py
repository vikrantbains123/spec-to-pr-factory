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
