# Spec: slugify helper

## Summary
Add a `slugify` function that turns any title into a URL-safe slug.

## Requirements
- Add `slugify(text: str) -> str` to `target/textutils.py`.
- Lowercase the text and replace each run of non-alphanumeric characters with a single hyphen.

## Acceptance criteria
- `slugify("Hello, World!")` returns `"hello-world"`.
- Leading and trailing hyphens are removed.
- `slugify("")` returns `""`.

## Out of scope
- Unicode transliteration (for example "é" to "e").
