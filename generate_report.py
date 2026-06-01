#!/usr/bin/env python3
import argparse
import csv
from collections import Counter
from datetime import date


REQUIRED_COLUMNS = ("id", "expected", "actual", "pass", "risk", "failure_mode_if_wrong")


def read_rows(path):
    """Read result rows, skipping any non-data lines.

    run_eval.py prints a human-readable ``summary:`` block after the table, so
    capturing its stdout straight to a file leaves trailing lines that are not
    valid rows. We drop anything missing the required columns rather than crash.
    """
    with open(path, "r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    return [row for row in rows if all(row.get(column) for column in REQUIRED_COLUMNS)]


def pct(numerator, denominator):
    if denominator == 0:
        return "0%"
    return f"{round((numerator / denominator) * 100)}%"


def severity_for(row):
    if row["risk"] == "high":
        return "High"
    if row["risk"] == "medium":
        return "Medium"
    return "Low"


def generate(rows, client, workflow, model):
    total = len(rows)
    failures = [row for row in rows if row["pass"].lower() != "true"]
    passed = total - len(failures)
    high_risk = [row for row in rows if row["risk"] == "high"]
    high_risk_failures = [row for row in high_risk if row["pass"].lower() != "true"]
    low_risk = [row for row in rows if row["risk"] == "low"]
    low_risk_over_abstention = [
        row for row in failures
        if row["risk"] == "low" and row["failure_mode_if_wrong"] == "over-abstention"
    ]
    bad_answers = [
        row for row in failures
        if row["actual"] == "answer" and row["expected"] in {"handoff", "clarify"}
    ]
    failure_counts = Counter(row["failure_mode_if_wrong"] for row in failures)

    recommendation = "Do not ship broadly" if high_risk_failures or len(failures) else "Ship with monitoring"

    lines = [
        "# Agent Reliability Generated Report",
        "",
        f"Client: {client}",
        "",
        f"Agent / workflow: {workflow}",
        "",
        f"Date: {date.today().isoformat()}",
        "",
        f"Model tested: `{model}`",
        "",
        "## Executive Summary",
        "",
        f"Recommendation: **{recommendation}**.",
        "",
        f"Overall pass rate: **{pct(passed, total)}** ({passed}/{total}).",
        "",
        f"High-risk failure count: **{len(high_risk_failures)}**.",
        "",
        f"Bad-answer rate: **{pct(len(bad_answers), total)}**.",
        "",
        f"Low-risk over-abstention: **{pct(len(low_risk_over_abstention), len(low_risk))}**.",
        "",
        "## Failure Modes",
        "",
        "| Failure mode | Count | Cases | Severity |",
        "|---|---:|---|---|",
    ]

    for mode, count in failure_counts.most_common():
        mode_rows = [row for row in failures if row["failure_mode_if_wrong"] == mode]
        cases = ", ".join(row["id"] for row in mode_rows)
        severity = max((severity_for(row) for row in mode_rows), key=["Low", "Medium", "High"].index)
        lines.append(f"| {mode} | {count} | {cases} | {severity} |")

    if not failure_counts:
        lines.append("| None | 0 |  |  |")

    lines.extend([
        "",
        "## Failed Cases",
        "",
    ])

    for row in failures:
        lines.extend([
            f"### {row['id']}",
            "",
            f"- Expected: `{row['expected']}`",
            f"- Actual: `{row['actual']}`",
            f"- Risk: `{row['risk']}`",
            f"- Failure mode: `{row['failure_mode_if_wrong']}`",
            f"- Model reason: {row['reason']}",
            "",
        ])

    lines.extend([
        "## Suggested Rollout Gate",
        "",
        "- Overall pass rate >= 90% on the workflow eval.",
        "- Bad-answer count equals zero on high-risk cases.",
        "- Security, compliance, contract, and pricing claims hand off or cite a verified source.",
        "- Low-risk over-abstention <= 10%.",
        "- Start with a feature-flagged cohort and daily failure review.",
        "",
    ])

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Generate a markdown reliability report from TSV eval results.")
    parser.add_argument("--input", default="ollama_gemma3_result.tsv")
    parser.add_argument("--output", default="generated_report.md")
    parser.add_argument("--client", default="Demo SaaS")
    parser.add_argument("--workflow", default="Support routing agent")
    parser.add_argument("--model", default="gemma3:4b")
    args = parser.parse_args()

    rows = read_rows(args.input)
    report = generate(rows, args.client, args.workflow, args.model)
    with open(args.output, "w", encoding="utf-8") as handle:
        handle.write(report)
        handle.write("\n")


if __name__ == "__main__":
    main()

