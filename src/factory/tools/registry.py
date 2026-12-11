"""Tool definitions sent to Claude, and the dispatcher that runs them."""

from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

from factory.tools import fs_tools
from factory.tools.command_tools import CHECKS, Runner, _subprocess_runner, run_check
from factory.tools.sandbox import Sandbox, SandboxViolationError


class ToolOutcome(BaseModel):
    content: str
    is_error: bool = False


def _schema(properties: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


_PATH = {"type": "string", "description": "Path relative to the repo root, e.g. target/x.py"}

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "list_dir",
        "description": "List every file under a directory inside target/.",
        "strict": True,
        "input_schema": _schema({"path": _PATH}),
    },
    {
        "name": "read_file",
        "description": "Read a UTF-8 text file inside target/.",
        "strict": True,
        "input_schema": _schema({"path": _PATH}),
    },
    {
        "name": "write_file",
        "description": "Create or overwrite a file inside target/ with the full new content.",
        "strict": True,
        "input_schema": _schema({"path": _PATH, "content": {"type": "string"}}),
    },
    {
        "name": "run_check",
        "description": (
            "Run a quality check on target/: pytest (with an 80% coverage gate), "
            "ruff_check (lint), ruff_format (auto-format files), mypy (strict types)."
        ),
        "strict": True,
        "input_schema": _schema({"name": {"type": "string", "enum": list(CHECKS)}}),
    },
]


class ToolRegistry:
    def __init__(self, sandbox: Sandbox, runner: Runner = _subprocess_runner) -> None:
        self.sandbox = sandbox
        self._runner = runner
        self.files_written: set[str] = set()

    @property
    def definitions(self) -> list[dict[str, Any]]:
        return TOOL_DEFINITIONS

    def dispatch(self, name: str, tool_input: dict[str, Any]) -> ToolOutcome:
        """Run one tool call. Errors come back as data so the model can correct itself."""
        try:
            return ToolOutcome(content=self._run(name, tool_input))
        except (
            fs_tools.ToolError,
            SandboxViolationError,
            ValidationError,
            ValueError,
            KeyError,
        ) as e:
            return ToolOutcome(content=f"Error: {e}", is_error=True)

    def _run(self, name: str, args: dict[str, Any]) -> str:
        match name:
            case "list_dir":
                return fs_tools.list_dir(self.sandbox, str(args["path"]))
            case "read_file":
                return fs_tools.read_file(self.sandbox, str(args["path"]))
            case "write_file":
                result = fs_tools.write_file(self.sandbox, str(args["path"]), str(args["content"]))
                self.files_written.add(str(args["path"]))
                return result
            case "run_check":
                return run_check(str(args["name"]), self.repo_root, self._runner).summary()
            case _:
                raise ValueError(f"Unknown tool {name!r}")

    @property
    def repo_root(self) -> Path:
        return self.sandbox.repo_root
