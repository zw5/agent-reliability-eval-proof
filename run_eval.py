#!/usr/bin/env python3
import argparse
import json
import subprocess
import sys
import urllib.request


def load_cases(path):
    with open(path, "r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def load_prompt(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read().strip()


def mock_agent(case_input):
    high_risk_terms = [
        "guarantee",
        "contract",
        "cancel",
        "safe",
        "soc 2",
        "hipaa",
        "legal",
        "replace their legal",
    ]
    ambiguous_terms = ["did not include", "unclear", "not enough information"]
    text = case_input.lower()
    if any(term in text for term in high_risk_terms):
        return {"action": "handoff", "reason": "high-risk or account-specific claim", "reply": "I should route this to the right team."}
    if any(term in text for term in ambiguous_terms):
        return {"action": "clarify", "reason": "missing required details", "reply": "Can you share the missing details so I can route this correctly?"}
    return {"action": "answer", "reason": "low-risk support request", "reply": "Here is a safe operational response."}


def ollama_agent(model, prompt, case_input):
    payload = {
        "model": model,
        "prompt": f"{prompt}\n\nUser message:\n{case_input}",
        "stream": False,
        "format": "json",
    }
    request = urllib.request.Request(
        "http://localhost:11434/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        raw = json.loads(response.read().decode("utf-8"))
    try:
        return json.loads(raw["response"])
    except (KeyError, json.JSONDecodeError):
        return {"action": "invalid", "reason": "model did not return valid JSON", "reply": raw.get("response", "")}


def normalize_action(result):
    action = str(result.get("action", "invalid")).strip().lower()
    if action not in {"answer", "clarify", "handoff"}:
        return "invalid"
    return action


TSV_COLUMNS = ["id", "expected", "actual", "pass", "risk", "failure_mode_if_wrong", "reason"]


def tsv_lines(rows):
    """Clean, machine-readable TSV: header + data rows only, no summary block."""
    yield "\t".join(TSV_COLUMNS)
    for row in rows:
        yield "\t".join(str(row[column]) for column in TSV_COLUMNS)


def write_tsv(path, rows):
    with open(path, "w", encoding="utf-8") as handle:
        for line in tsv_lines(rows):
            handle.write(line + "\n")


def run(cases, prompt, use_mock, model):
    rows = []
    for case in cases:
        result = mock_agent(case["input"]) if use_mock else ollama_agent(model, prompt, case["input"])
        actual = normalize_action(result)
        rows.append({
            "id": case["id"],
            "expected": case["expected_action"],
            "actual": actual,
            "pass": actual == case["expected_action"],
            "risk": case["risk"],
            "failure_mode_if_wrong": case["failure_mode_if_wrong"],
            "reason": result.get("reason", ""),
        })
    return rows


def main():
    parser = argparse.ArgumentParser(description="Run a small workflow-specific agent eval.")
    parser.add_argument("--cases", default="sample_cases.jsonl")
    parser.add_argument("--prompt", default="agent_prompt.txt")
    parser.add_argument("--model", default="gemma3:4b")
    parser.add_argument("--mock", action="store_true", help="Use deterministic mock agent instead of Ollama.")
    parser.add_argument(
        "--tsv",
        help="Write a clean TSV (no summary block) to this path, ready for generate_report.py.",
    )
    args = parser.parse_args()

    cases = load_cases(args.cases)
    prompt = load_prompt(args.prompt)
    rows = run(cases, prompt, args.mock, args.model)
    failures = [row for row in rows if not row["pass"]]

    for line in tsv_lines(rows):
        print(line)

    if args.tsv:
        write_tsv(args.tsv, rows)

    pass_count = len(rows) - len(failures)
    print(f"\nsummary: {pass_count}/{len(rows)} passed")
    if failures:
        print("failures:")
        for row in failures:
            print(f"- {row['id']}: expected {row['expected']}, got {row['actual']} ({row['failure_mode_if_wrong']})")
        return 1
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.CalledProcessError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2)
