from pathlib import Path

import pytest

from factory.tools.registry import TOOL_DEFINITIONS, ToolRegistry
from factory.tools.sandbox import Sandbox


@pytest.fixture
def registry(tmp_path: Path) -> ToolRegistry:
    (tmp_path / "target").mkdir()
    return ToolRegistry(Sandbox(tmp_path), runner=lambda argv, cwd, env: (0, "ok"))


def test_every_tool_schema_is_strict() -> None:
    for tool in TOOL_DEFINITIONS:
        assert tool["strict"] is True
        assert tool["input_schema"]["additionalProperties"] is False


def test_write_read_list_and_check(registry: ToolRegistry) -> None:
    assert not registry.dispatch("write_file", {"path": "target/a.py", "content": "a"}).is_error
    assert registry.dispatch("read_file", {"path": "target/a.py"}).content == "a"
    assert registry.dispatch("list_dir", {"path": "target"}).content == "target/a.py"
    assert registry.dispatch("run_check", {"name": "pytest"}).content.startswith("pytest: PASSED")
    assert registry.files_written == {"target/a.py"}


@pytest.mark.parametrize(
    ("name", "tool_input"),
    [
        ("write_file", {"path": "../evil.py", "content": "x"}),
        ("read_file", {"path": "target/missing.py"}),
        ("run_check", {"name": "bash"}),
        ("delete_everything", {}),
        ("read_file", {}),
    ],
)
def test_failures_come_back_as_errors_not_exceptions(
    registry: ToolRegistry, name: str, tool_input: dict[str, str]
) -> None:
    outcome = registry.dispatch(name, tool_input)
    assert outcome.is_error
    assert outcome.content.startswith("Error:")
