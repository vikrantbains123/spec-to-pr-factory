import json

import pytest

from factory.agents.planner import Planner, plan_to_markdown, render_spec
from factory.cost.ledger import RunLedger
from factory.llm.client import LLMClient, StructuredOutputError
from factory.spec.models import Spec
from tests.fakes import FakeMessages, make_message

SPEC = Spec(
    id="slugify",
    title="slugify helper",
    summary="Add slugify.",
    requirements=["Add slugify to target/textutils.py"],
    acceptance_criteria=['slugify("A B") returns "a-b"'],
)

PLAN_JSON = json.dumps(
    {
        "summary": "Add one function and its tests.",
        "tasks": [
            {
                "id": "T1",
                "description": "Implement slugify.",
                "files": ["target/textutils.py"],
                "acceptance_criteria": ['slugify("A B") returns "a-b"'],
            }
        ],
        "files_to_create": ["target/textutils.py", "target/tests/test_textutils.py"],
        "files_to_modify": [],
        "risks": ["Unicode handling unspecified."],
    }
)


def _planner(*responses: object) -> tuple[Planner, FakeMessages]:
    fake = FakeMessages(*responses)  # type: ignore[arg-type]
    return Planner(LLMClient(fake, RunLedger(run_id="t"))), fake


def test_planner_returns_validated_plan_and_records_cost() -> None:
    planner, fake = _planner(make_message(text=PLAN_JSON))

    plan = planner.plan(SPEC)

    assert plan.tasks[0].files == ["target/textutils.py"]
    assert plan.unplanned_criteria(SPEC) == []
    req = fake.requests[0]
    assert req["output_config"]["format"]["type"] == "json_schema"
    assert req["output_config"]["effort"] == "high"
    assert "<spec>" in req["messages"][0]["content"]


def test_planner_rejects_output_that_is_not_a_plan() -> None:
    planner, _ = _planner(make_message(text='{"summary": "missing everything"}'))

    with pytest.raises(StructuredOutputError, match="invalid Plan"):
        planner.plan(SPEC)


def test_planner_reports_truncated_output() -> None:
    planner, _ = _planner(make_message(text="{", stop_reason="max_tokens"))

    with pytest.raises(StructuredOutputError, match="max_tokens"):
        planner.plan(SPEC)


def test_render_spec_wraps_untrusted_text_in_tags() -> None:
    rendered = render_spec(SPEC)

    assert rendered.startswith("<spec>") and rendered.endswith("</spec>")
    assert "- (none)" in rendered  # empty out-of-scope list


def test_plan_to_markdown_shows_tasks_files_and_risks() -> None:
    planner, _ = _planner(make_message(text=PLAN_JSON))
    md = plan_to_markdown(planner.plan(SPEC))

    assert "**T1** Implement slugify." in md
    assert "`target/textutils.py`" in md
    assert "Unicode handling unspecified." in md
