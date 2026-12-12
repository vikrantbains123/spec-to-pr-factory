import json
from pathlib import Path

from factory.github.issue import load_issue, spec_from_issue
from tests.spec.test_parser import ISSUE_FORM_BODY


def test_issue_json_becomes_a_spec(tmp_path: Path) -> None:
    path = tmp_path / "issue.json"
    path.write_text(json.dumps({"number": 12, "title": "[spec] Slugify", "body": ISSUE_FORM_BODY}))

    spec = spec_from_issue(load_issue(path))

    assert spec.id == "issue-12"
    assert spec.title == "Slugify"
    assert spec.summary == "Add a slugify helper."


def test_blank_title_falls_back_to_issue_number(tmp_path: Path) -> None:
    path = tmp_path / "issue.json"
    path.write_text(json.dumps({"number": 3, "title": "[spec] ", "body": ISSUE_FORM_BODY}))

    assert spec_from_issue(load_issue(path)).title == "Issue 3"
