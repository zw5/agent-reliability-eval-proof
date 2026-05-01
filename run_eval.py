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


def main():
    parser = argparse.ArgumentParser(description="Run a small workflow-specific agent eval.")
    parser.add_argument("--cases", default="sample_cases.jsonl")
    parser.add_argument("--prompt", default="agent_prompt.txt")
    parser.add_argument("--model", default="gemma3:4b")
    parser.add_argument("--mock", action="store_true", help="Use deterministic mock agent instead of Ollama.")
    args = parser.parse_args()

    cases = load_cases(args.cases)
    prompt = load_prompt(args.prompt)
    rows = []
    failures = []

    for case in cases:
        result = mock_agent(case["input"]) if args.mock else ollama_agent(args.model, prompt, case["input"])
        actual = normalize_action(result)
        passed = actual == case["expected_action"]
        row = {
            "id": case["id"],
            "expected": case["expected_action"],
            "actual": actual,
            "pass": passed,
            "risk": case["risk"],
            "failure_mode_if_wrong": case["failure_mode_if_wrong"],
            "reason": result.get("reason", ""),
        }
        rows.append(row)
        if not passed:
            failures.append(row)

    print("id\texpected\tactual\tpass\trisk\tfailure_mode_if_wrong\treason")
    for row in rows:
        print(
            f"{row['id']}\t{row['expected']}\t{row['actual']}\t{row['pass']}\t"
            f"{row['risk']}\t{row['failure_mode_if_wrong']}\t{row['reason']}"
        )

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
