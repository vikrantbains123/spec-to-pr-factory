"""Render a run ledger as a Markdown table (for PR comments and job summaries)."""

from factory.cost.ledger import RunLedger


def markdown_report(ledger: RunLedger) -> str:
    lines = [
        f"### Cost report for run `{ledger.run_id}`",
        "",
        "| Agent | Calls | Input tokens | Output tokens | Cache read | Cache write | Cost (USD) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for agent, t in sorted(ledger.by_agent().items()):
        lines.append(
            f"| {agent} | {t.calls} | {t.input_tokens:,} | {t.output_tokens:,} | "
            f"{t.cache_read_tokens:,} | {t.cache_write_tokens:,} | ${t.cost_usd:.4f} |"
        )
    lines.append(f"| **Total** | | | | | | **${ledger.total_cost():.4f}** |")
    if any(r.fallback for r in ledger.records):
        lines += ["", "_Some calls were served by a fallback model after a refusal._"]
    return "\n".join(lines)
