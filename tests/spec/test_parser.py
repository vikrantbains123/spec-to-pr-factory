from pathlib import Path

import pytest

from factory.spec.parser import MAX_SPEC_CHARS, SpecParseError, parse_spec

EXAMPLE = Path(__file__).parents[2] / "specs" / "examples" / "slugify.md"

ISSUE_FORM_BODY = """\
### Summary

Add a slugify helper.

### Requirements

- Add `slugify` to `target/textutils.py`

### Acceptance criteria

1. `slugify("A B")` returns `"a-b"`
2. Empty string stays empty

### Out of scope

_No response_
"""


def test_parses_example_spec_file() -> None:
    spec = parse_spec(EXAMPLE.read_text(), spec_id="slugify")

    assert spec.title == "slugify helper"
    assert len(spec.requirements) == 2
    assert spec.acceptance_criteria[1] == "Leading and trailing hyphens are removed."
    assert spec.out_of_scope == ['Unicode transliteration (for example "é" to "e").']


def test_parses_github_issue_form_body() -> None:
    spec = parse_spec(ISSUE_FORM_BODY, spec_id="issue-7", title="[spec] slugify")

    assert spec.title == "[spec] slugify"
    assert spec.summary == "Add a slugify helper."
    assert spec.acceptance_criteria == [
        '`slugify("A B")` returns `"a-b"`',
        "Empty string stays empty",
    ]
    assert spec.out_of_scope == []


def test_missing_sections_are_reported_by_name() -> None:
    with pytest.raises(SpecParseError, match="Requirements, Acceptance criteria"):
        parse_spec("## Summary\nDo a thing.\n", spec_id="x")


def test_oversized_spec_is_rejected() -> None:
    with pytest.raises(SpecParseError, match="limit"):
        parse_spec("x" * (MAX_SPEC_CHARS + 1), spec_id="x")
