"""Read a spec from a GitHub issue exported with `gh issue view --json number,title,body`."""

import json
from pathlib import Path

from pydantic import BaseModel

from factory.spec.models import Spec
from factory.spec.parser import parse_spec


class Issue(BaseModel):
    number: int
    title: str
    body: str


def load_issue(path: Path) -> Issue:
    return Issue.model_validate(json.loads(path.read_text(encoding="utf-8")))


def spec_from_issue(issue: Issue) -> Spec:
    title = issue.title.removeprefix("[spec]").strip() or f"Issue {issue.number}"
    return parse_spec(issue.body, spec_id=f"issue-{issue.number}", title=title)
