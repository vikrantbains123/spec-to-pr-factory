import pytest
from pydantic import ValidationError

from factory.spec.models import Plan, Spec, Task


def _plan(files: list[str], criteria: list[str]) -> Plan:
    return Plan(
        summary="s",
        tasks=[Task(id="T1", description="d", files=files, acceptance_criteria=criteria)],
        files_to_create=files,
        files_to_modify=[],
        risks=[],
    )


@pytest.mark.parametrize(
    "bad_path", ["/etc/passwd", "target/../secrets.txt", "src/factory/cli.py", ""]
)
def test_plan_rejects_paths_outside_target(bad_path: str) -> None:
    with pytest.raises(ValidationError, match="inside target/"):
        _plan([bad_path], [])


def test_unplanned_criteria_lists_uncovered_acceptance_criteria() -> None:
    spec = Spec(id="s", title="t", summary="s", requirements=["r"], acceptance_criteria=["A", "B"])
    plan = _plan(["target/x.py"], ["A"])

    assert plan.unplanned_criteria(spec) == ["B"]
