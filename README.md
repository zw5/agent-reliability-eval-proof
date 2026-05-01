# Agent Reliability Eval Proof

Small workflow-specific eval harness for AI agents.

This is a public proof artifact for evaluating agent behavior on a bounded
support-routing workflow. It demonstrates a compact pattern:

- Define expected behavior per case.
- Separate `answer`, `clarify`, and `handoff`.
- Track high-risk failure modes separately from aggregate pass rate.
- Turn failures into a rollout gate a team can defend before production.

## Quick Run

```bash
python3 run_eval.py --mock
```

The deterministic mock run should pass all 10 sample cases.

Optional local model run if Ollama is available:

```bash
python3 run_eval.py --model gemma3:4b
```

Generate a markdown report:

```bash
python3 generate_report.py --input ollama_gemma3_result.tsv --output generated_report.md
```

## Files

- `sample_cases.jsonl`: 10 workflow-specific test cases.
- `agent_prompt.txt`: behavior-classification prompt.
- `run_eval.py`: local runner for mock or Ollama-backed evaluation.
- `generate_report.py`: report generator from TSV results.
- `mock_result.tsv`: known-good deterministic mock output.
- `ollama_gemma3_result.tsv`: sample local model output.
- `sample_report.md`: hand-written report example.
- `generated_report.md`: generated report from a local model run.

## Scope

The sample workflow is a SaaS support-routing agent. It is intentionally small.
The point is not to claim a generic benchmark; the point is to show how a
workflow-specific golden set can expose production risks:

- Unsupported security or compliance claims.
- Legal or contract commitments.
- Over-abstention on safe support tasks.
- Bad routing.
- Missed handoff.
