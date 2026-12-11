"""Coder agent: implements a Plan in target/ using the sandboxed tools."""

from factory.agents.base import AgentResult, ToolLoopAgent
from factory.agents.planner import render_spec
from factory.prompts import load_prompt
from factory.spec.models import Plan, Spec


class Coder(ToolLoopAgent):
    name = "coder"

    def implement(self, spec: Spec, plan: Plan, feedback: str | None = None) -> AgentResult:
        task = f"{render_spec(spec)}\n\n<plan>\n{plan.model_dump_json(indent=2)}\n</plan>"
        if feedback:
            task += f"\n\nThe previous attempt failed these checks; fix them:\n{feedback}"
        return self.run(load_prompt("coder"), task)
