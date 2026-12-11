"""Typed data passed between the factory's stages: Spec in, Plan out of the planner."""

from pathlib import PurePosixPath

from pydantic import BaseModel, Field, field_validator

from factory.config import TARGET_DIR


class Spec(BaseModel):
    """What the user asked for. Built from an issue form or a Markdown file."""

    id: str
    title: str
    summary: str
    requirements: list[str] = Field(min_length=1)
    acceptance_criteria: list[str] = Field(min_length=1)
    out_of_scope: list[str] = Field(default_factory=list)


class Task(BaseModel):
    """One step of the plan, small enough for the coder to do in one go."""

    id: str = Field(description="Short id such as T1, T2.")
    description: str = Field(description="What to do, in one or two sentences.")
    files: list[str] = Field(
        description=f"Files this task touches, relative paths under {TARGET_DIR}/."
    )
    acceptance_criteria: list[str] = Field(
        description="The spec's acceptance criteria this task satisfies, copied word for word."
    )

    @field_validator("files")
    @classmethod
    def _paths_stay_in_target(cls, paths: list[str]) -> list[str]:
        for p in paths:
            check_target_path(p)
        return paths


class Plan(BaseModel):
    """The planner's output: an ordered list of tasks and every file that will change."""

    summary: str = Field(description="One paragraph: the approach, in plain English.")
    tasks: list[Task] = Field(description="Ordered tasks. Usually 1 to 5.")
    files_to_create: list[str] = Field(
        description=f"New files, relative paths under {TARGET_DIR}/."
    )
    files_to_modify: list[str] = Field(
        description=f"Existing files, relative paths under {TARGET_DIR}/."
    )
    risks: list[str] = Field(description="Ambiguities or risks a reviewer should know about.")

    @field_validator("files_to_create", "files_to_modify")
    @classmethod
    def _paths_stay_in_target(cls, paths: list[str]) -> list[str]:
        for p in paths:
            check_target_path(p)
        return paths

    def unplanned_criteria(self, spec: Spec) -> list[str]:
        """Acceptance criteria from the spec that no task claims to cover."""
        covered = {c.strip() for t in self.tasks for c in t.acceptance_criteria}
        return [c for c in spec.acceptance_criteria if c.strip() not in covered]


def check_target_path(path: str) -> None:
    """Reject absolute paths, `..` and anything outside the target directory."""
    p = PurePosixPath(path)
    if p.is_absolute() or ".." in p.parts or not p.parts or p.parts[0] != TARGET_DIR:
        raise ValueError(f"Path {path!r} must be a relative path inside {TARGET_DIR}/")
