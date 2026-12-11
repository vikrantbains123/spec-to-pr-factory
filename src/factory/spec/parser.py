"""Parse a spec written in Markdown, either a `specs/*.md` file or a GitHub issue-form body.

Both use headings for sections. Issue forms render as `### Heading` and write
`_No response_` for empty optional fields; spec files use `##`.
"""

import re

from factory.spec.models import Spec

MAX_SPEC_CHARS = 20_000  # specs are untrusted input; keep them a sane size

_SECTION_KEYS = {
    "summary": "summary",
    "requirements": "requirements",
    "acceptance criteria": "acceptance_criteria",
    "out of scope": "out_of_scope",
}
_HEADING = re.compile(r"^(#{1,3})\s+(.+?)\s*$")
_BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")


class SpecParseError(ValueError):
    """The spec is missing a required section or is malformed."""


def parse_spec(text: str, spec_id: str, title: str | None = None) -> Spec:
    if len(text) > MAX_SPEC_CHARS:
        raise SpecParseError(f"Spec is {len(text):,} characters; the limit is {MAX_SPEC_CHARS:,}.")

    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in text.splitlines():
        m = _HEADING.match(line)
        if m:
            heading = m.group(2)
            if m.group(1) == "#" and title is None:
                title = re.sub(r"^spec:\s*", "", heading, flags=re.IGNORECASE)
            current = _SECTION_KEYS.get(heading.lower())
            continue
        if current is not None:
            sections.setdefault(current, []).append(line)

    summary = _paragraph(sections.get("summary", []))
    requirements = _items(sections.get("requirements", []))
    criteria = _items(sections.get("acceptance_criteria", []))
    missing = [
        name
        for name, value in [
            ("Summary", summary),
            ("Requirements", requirements),
            ("Acceptance criteria", criteria),
        ]
        if not value
    ]
    if missing:
        raise SpecParseError(f"Spec is missing required section(s): {', '.join(missing)}")

    return Spec(
        id=spec_id,
        title=title or summary[:60],
        summary=summary,
        requirements=requirements,
        acceptance_criteria=criteria,
        out_of_scope=_items(sections.get("out_of_scope", [])),
    )


def _clean(lines: list[str]) -> list[str]:
    return [ln.strip() for ln in lines if ln.strip() and ln.strip() != "_No response_"]


def _paragraph(lines: list[str]) -> str:
    return " ".join(_clean(lines))


def _items(lines: list[str]) -> list[str]:
    return [_BULLET.sub("", ln).strip() for ln in _clean(lines)]
