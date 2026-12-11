from pathlib import Path

from factory.cost.ledger import RunLedger
from factory.llm.client import LLMClient
from factory.pipeline.orchestrator import Orchestrator
from tests.agents.test_planner import PLAN_JSON, SPEC
from tests.fakes import FakeMessages, make_message, tool_turn, tool_use


class FlakyThenGreen:
    """pytest fails on the first verification round, then everything passes."""

    def __init__(self) -> None:
        self.pytest_runs = 0

    def __call__(self, argv: list[str], cwd: Path, env: dict[str, str]) -> tuple[int, str]:
        if "pytest" in argv:
            self.pytest_runs += 1
            return (1, "E   AssertionError: slug") if self.pytest_runs == 1 else (0, "1 passed")
        return 0, "ok"


def test_pipeline_plans_tests_codes_and_repairs(tmp_path: Path) -> None:
    (tmp_path / "target").mkdir()
    fake = FakeMessages(
        make_message(text=PLAN_JSON),  # planner
        tool_turn(tool_use("write_file", {"path": "target/tests/test_t.py", "content": "t"})),
        make_message(text="tests done"),  # test writer
        tool_turn(tool_use("write_file", {"path": "target/tests/test_t.py", "content": "weak"})),
        tool_turn(tool_use("write_file", {"path": "target/textutils.py", "content": "v1"})),
        make_message(text="coded"),  # coder, round 1
        tool_turn(tool_use("write_file", {"path": "target/textutils.py", "content": "v2"})),
        make_message(text="fixed"),  # coder, round 2
    )
    ledger = RunLedger(run_id="r")
    runner = FlakyThenGreen()

    result = Orchestrator(LLMClient(fake, ledger), tmp_path, runner=runner).run(SPEC)

    assert result.passed and result.rounds == 2
    assert result.test_files == ["target/tests/test_t.py"]
    assert result.files_written == ["target/tests/test_t.py", "target/textutils.py"]
    # The coder could not weaken the tests the test writer wrote.
    assert (tmp_path / "target/tests/test_t.py").read_text() == "t"
    assert (tmp_path / "target/textutils.py").read_text() == "v2"
    # Round 2 got the failure output as feedback.
    round_two_task = fake.requests[6]["messages"][0]["content"]
    assert "E   AssertionError: slug" in round_two_task
    assert set(ledger.by_agent()) == {"planner", "test_writer", "coder"}


def test_pipeline_gives_up_after_max_rounds(tmp_path: Path) -> None:
    (tmp_path / "target").mkdir()
    fake = FakeMessages(
        make_message(text=PLAN_JSON),
        make_message(text="no tests"),
        make_message(text="try 1"),
        make_message(text="try 2"),
    )

    def always_red(argv: list[str], cwd: Path, env: dict[str, str]) -> tuple[int, str]:
        return 1, "boom"

    result = Orchestrator(
        LLMClient(fake, RunLedger(run_id="r")), tmp_path, runner=always_red, max_repair_rounds=2
    ).run(SPEC)

    assert not result.passed and result.rounds == 2
