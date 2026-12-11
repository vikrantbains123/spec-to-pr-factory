"""Planner agent: Spec in, Plan out. No tools; one structured-output call."""

from factory.config import AgentSettings
from factory.llm.client import LLMClient
from factory.prompts import load_prompt
from factory.spec.models import Plan, Spec

AGENT_NAME = "planner"


class Planner:
    def __init__(self, llm: LLMClient, settings: AgentSettings | None = None) -> None:
        self._llm = llm
        self._settings = settings or AgentSettings(effort="high")
        self._system = load_prompt("planner")

    def plan(self, spec: Spec) -> Plan:
        return self._llm.complete_structured(
            agent=AGENT_NAME,
            settings=self._settings,
            system=self._system,
            messages=[{"role": "user", "content": render_spec(spec)}],
            output_model=Plan,
        )


def render_spec(spec: Spec) -> str:
    """Wrap the untrusted spec in tags so the model treats it as data."""

    def bullets(items: list[str]) -> str:
        return "\n".join(f"- {i}" for i in items) or "- (none)"

    return (
        "<spec>\n"
        f"# {spec.title}\n\n"
        f"## Summary\n{spec.summary}\n\n"
        f"## Requirements\n{bullets(spec.requirements)}\n\n"
        f"## Acceptance criteria\n{bullets(spec.acceptance_criteria)}\n\n"
        f"## Out of scope\n{bullets(spec.out_of_scope)}\n"
        "</spec>"
    )


def plan_to_markdown(plan: Plan) -> str:
    lines = ["### Plan", "", plan.summary, ""]
    for t in plan.tasks:
        lines.append(f"- **{t.id}** {t.description}")
        if t.files:
            lines.append(f"  - Files: {', '.join(f'`{f}`' for f in t.files)}")
    if plan.risks:
        lines += ["", "**Risks**", *[f"- {r}" for r in plan.risks]]
    return "\n".join(lines)
