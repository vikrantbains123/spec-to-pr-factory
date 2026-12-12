from pathlib import Path

from factory.cost.ledger import RunLedger, UsageRecord
from factory.github.publisher import branch_name, pr_body, pr_title, slugify, write_outputs
from factory.pipeline.orchestrator import RunResult
from factory.pipeline.verifier import CheckOutcome, VerificationReport
from factory.spec.models import Spec
from tests.agents.test_coder import PLAN

SPEC = Spec(
    id="issue-7",
    title='Add `slugify` helper; rm -rf / && echo "pwned"',
    summary="s",
    requirements=["r"],
    acceptance_criteria=["a"],
)


def _result(passed: bool) -> RunResult:
    return RunResult(
        plan=PLAN,
        test_files=["target/tests/test_m.py"],
        files_written=["target/m.py", "target/tests/test_m.py"],
        rounds=2,
        verification=VerificationReport(
            checks=[CheckOutcome(name="pytest", passed=passed, output="E  boom")]
        ),
    )


def _ledger() -> RunLedger:
    ledger = RunLedger(run_id="run-abc")
    ledger.add(UsageRecord(agent="coder", model="claude-opus-5-5", input_tokens=1, output_tokens=1))
    return ledger


def test_branch_names_are_safe_even_for_hostile_titles() -> None:
    assert branch_name(SPEC, 7) == "factory/7-add-slugify-helper-rm-rf-echo-pwned"
    assert branch_name(SPEC, None).startswith("factory/add-slugify")
    assert slugify("!!!") == "change"
    assert len(slugify("x" * 200)) == 40


def test_pr_title_is_a_conventional_commit() -> None:
    assert pr_title(SPEC).startswith("feat: Add `slugify` helper")
    assert len(pr_title(SPEC)) <= 78


def test_passing_pr_body_links_issue_and_shows_plan_files_and_cost() -> None:
    body = pr_body(SPEC, _result(True), _ledger(), 7, "https://run")

    assert body.startswith("Closes #7")
    assert "✅ All checks passed locally." in body
    assert "**Workflow run:** https://run" in body
    assert "`target/tests/test_m.py` (test, written by the test writer)" in body
    assert "Cost report for run `run-abc`" in body
    assert "Failing checks" not in body


def test_failing_pr_body_asks_for_a_human_and_shows_the_failure() -> None:
    body = pr_body(SPEC, _result(False), _ledger(), None, None)

    assert body.startswith("Spec: `issue-7`")
    assert "Needs a human" in body and "E  boom" in body
    assert "Workflow run" not in body


def test_write_outputs_creates_every_file_the_workflow_reads(tmp_path: Path) -> None:
    write_outputs(tmp_path / "out", SPEC, _result(False), _ledger(), 7, None)

    out = tmp_path / "out"
    names = {"branch.txt", "pr_title.txt", "pr_body.md", "commit_message.txt", "cost.md"}
    assert names | {"passed.txt", "ledger.json"} == {p.name for p in out.iterdir()}
    assert (out / "passed.txt").read_text().strip() == "false"
    assert (
        out / "branch.txt"
    ).read_text().strip() == "factory/7-add-slugify-helper-rm-rf-echo-pwned"
