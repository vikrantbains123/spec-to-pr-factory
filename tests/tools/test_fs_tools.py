from pathlib import Path

import pytest

from factory.tools.fs_tools import ToolError, list_dir, read_file, write_file
from factory.tools.sandbox import MAX_FILE_BYTES, Sandbox


@pytest.fixture
def sandbox(tmp_path: Path) -> Sandbox:
    (tmp_path / "target").mkdir()
    return Sandbox(tmp_path)


def test_write_then_read_round_trips(sandbox: Sandbox) -> None:
    write_file(sandbox, "target/pkg/mod.py", "x = 1\n")
    assert read_file(sandbox, "target/pkg/mod.py") == "x = 1\n"


def test_list_dir_shows_nested_files_and_skips_caches(sandbox: Sandbox) -> None:
    write_file(sandbox, "target/pkg/mod.py", "")
    (sandbox.target_root / "__pycache__").mkdir()

    assert list_dir(sandbox, "target") == "target/pkg/\ntarget/pkg/mod.py"


def test_list_dir_of_empty_dir(sandbox: Sandbox) -> None:
    assert list_dir(sandbox, "target") == "(empty)"


def test_missing_paths_raise_tool_errors(sandbox: Sandbox) -> None:
    with pytest.raises(ToolError):
        read_file(sandbox, "target/nope.py")
    with pytest.raises(ToolError):
        list_dir(sandbox, "target/nope")


def test_size_limits(sandbox: Sandbox) -> None:
    with pytest.raises(ToolError, match="too large"):
        write_file(sandbox, "target/big.txt", "x" * (MAX_FILE_BYTES + 1))
    (sandbox.target_root / "big.txt").write_text("x" * (MAX_FILE_BYTES + 1))
    with pytest.raises(ToolError, match="too large"):
        read_file(sandbox, "target/big.txt")
