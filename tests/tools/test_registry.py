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


def test_write_prefix_limits_where_an_agent_can_write(tmp_path: Path) -> None:
    (tmp_path / "target").mkdir()
    reg = ToolRegistry(Sandbox(tmp_path), runner=lambda *a: (0, ""), write_prefix="target/tests")

    assert not reg.dispatch(
        "write_file", {"path": "target/tests/test_a.py", "content": ""}
    ).is_error
    denied = reg.dispatch("write_file", {"path": "target/a.py", "content": ""})
    assert denied.is_error and "only write files under target/tests/" in denied.content


def test_protected_paths_cannot_be_overwritten_even_via_dotdot(tmp_path: Path) -> None:
    (tmp_path / "target" / "tests").mkdir(parents=True)
    reg = ToolRegistry(
        Sandbox(tmp_path), runner=lambda *a: (0, ""), protected_paths={"target/tests/test_a.py"}
    )

    sneaky = reg.dispatch("write_file", {"path": "target/x/../tests/test_a.py", "content": ""})

    assert sneaky.is_error and "protected" in sneaky.content
    assert not reg.dispatch("write_file", {"path": "target/a.py", "content": ""}).is_error


def test_allowed_checks_are_enforced_and_advertised(tmp_path: Path) -> None:
    (tmp_path / "target").mkdir()
    reg = ToolRegistry(Sandbox(tmp_path), runner=lambda *a: (0, ""), allowed_checks=("ruff_check",))

    run_check_def = next(d for d in reg.definitions if d["name"] == "run_check")
    assert run_check_def["input_schema"]["properties"]["name"]["enum"] == ["ruff_check"]
    assert reg.dispatch("run_check", {"name": "pytest"}).is_error
    # The shared definitions are not mutated.
    assert len(TOOL_DEFINITIONS[3]["input_schema"]["properties"]["name"]["enum"]) == 4
