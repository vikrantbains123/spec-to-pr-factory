from pathlib import Path

import pytest

from factory.tools.sandbox import Sandbox, SandboxViolationError


@pytest.fixture
def sandbox(tmp_path: Path) -> Sandbox:
    (tmp_path / "target").mkdir()
    return Sandbox(tmp_path)


def test_paths_inside_target_are_allowed(sandbox: Sandbox) -> None:
    assert sandbox.resolve("target/a/b.py") == sandbox.target_root / "a" / "b.py"


@pytest.mark.parametrize(
    "path", ["", "/etc/passwd", "../outside.txt", "target/../pyproject.toml", "src/x.py"]
)
def test_paths_outside_target_are_rejected(sandbox: Sandbox, path: str) -> None:
    with pytest.raises(SandboxViolationError):
        sandbox.resolve(path)


def test_symlink_escape_is_rejected(sandbox: Sandbox, tmp_path: Path) -> None:
    (tmp_path / "secret.txt").write_text("s3cret")
    (sandbox.target_root / "link.txt").symlink_to(tmp_path / "secret.txt")

    with pytest.raises(SandboxViolationError):
        sandbox.resolve("target/link.txt")
