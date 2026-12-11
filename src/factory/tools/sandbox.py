"""The sandbox: the only gate between an agent's file paths and the real filesystem."""

from pathlib import Path

from factory.config import TARGET_DIR

MAX_FILE_BYTES = 200_000


class SandboxViolationError(PermissionError):
    """An agent tried to reach outside the target directory."""


class Sandbox:
    """Resolves agent-supplied paths and refuses anything outside `<repo_root>/target/`."""

    def __init__(self, repo_root: Path, target_dir: str = TARGET_DIR) -> None:
        self.repo_root = repo_root.resolve()
        self.target_root = (self.repo_root / target_dir).resolve()

    def resolve(self, path: str) -> Path:
        """Turn a repo-relative path such as `target/x.py` into a safe absolute path.

        Resolving first means `..` segments and symlinks are followed *before* the check,
        so neither can be used to escape.
        """
        if not path or Path(path).is_absolute():
            raise SandboxViolationError(f"Path must be relative to the repo root: {path!r}")
        resolved = (self.repo_root / path).resolve()
        if not resolved.is_relative_to(self.target_root):
            raise SandboxViolationError(
                f"Path {path!r} is outside {self.target_root.relative_to(self.repo_root)}/"
            )
        return resolved

    def relative(self, path: Path) -> str:
        return path.relative_to(self.repo_root).as_posix()
