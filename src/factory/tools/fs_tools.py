"""File tools: list, read and write, all through the sandbox."""

from factory.tools.sandbox import MAX_FILE_BYTES, Sandbox

_SKIP = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}


class ToolError(Exception):
    """A tool failed in a way the model can recover from (returned with is_error=True)."""


def list_dir(sandbox: Sandbox, path: str) -> str:
    root = sandbox.resolve(path)
    if not root.is_dir():
        raise ToolError(f"Not a directory: {path}")
    entries = sorted(
        sandbox.relative(p) + ("/" if p.is_dir() else "")
        for p in root.rglob("*")
        if not _SKIP.intersection(p.parts)
    )
    return "\n".join(entries) or "(empty)"


def read_file(sandbox: Sandbox, path: str) -> str:
    file = sandbox.resolve(path)
    if not file.is_file():
        raise ToolError(f"File not found: {path}")
    if file.stat().st_size > MAX_FILE_BYTES:
        raise ToolError(f"File too large to read: {path}")
    return file.read_text(encoding="utf-8")


def write_file(sandbox: Sandbox, path: str, content: str) -> str:
    if len(content.encode()) > MAX_FILE_BYTES:
        raise ToolError(f"Content too large ({len(content):,} chars)")
    file = sandbox.resolve(path)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(content, encoding="utf-8")
    return f"Wrote {len(content):,} characters to {path}"
