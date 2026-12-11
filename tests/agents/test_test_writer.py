from pathlib import Path

from factory.agents.test_writer import TestWriter, make_test_writer_tools
from factory.cost.ledger import RunLedger
from factory.llm.client import LLMClient
from factory.tools.sandbox import Sandbox
from tests.agents.test_coder import PLAN, SPEC
from tests.fakes import FakeMessages, make_message, tool_turn, tool_use


def test_test_writer_writes_only_tests(tmp_path: Path) -> None:
    (tmp_path / "target").mkdir()
    fake = FakeMessages(
        tool_turn(
            tool_use("write_file", {"path": "target/tests/test_m.py", "content": "x"}, "t1"),
            tool_use("write_file", {"path": "target/m.py", "content": "cheat"}, "t2"),
            tool_use("run_check", {"name": "pytest"}, "t3"),
        ),
        make_message(text="tests written"),
    )
    tools = make_test_writer_tools(Sandbox(tmp_path), runner=lambda *a: (0, ""))

    result = TestWriter(LLMClient(fake, RunLedger(run_id="r")), tools).write_tests(SPEC, PLAN)

    assert result.files_written == ["target/tests/test_m.py"]
    errors = [r["is_error"] for r in fake.requests[1]["messages"][2]["content"]]
    assert errors == [False, True, True]  # can't write code, can't run pytest
    assert not (tmp_path / "target" / "m.py").exists()
