# Agent Reliability Eval Proof

[![eval](https://github.com/zw5/agent-reliability-eval-proof/actions/workflows/ci.yml/badge.svg)](https://github.com/zw5/agent-reliability-eval-proof/actions/workflows/ci.yml)
[![python](https://img.shields.io/badge/python-3.9%2B-blue)](https://www.python.org/)
[![license: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

A small, workflow-specific eval harness for AI agents — with **zero dependencies**
(pure Python standard library).

This is a public proof artifact for evaluating agent behavior on a bounded
support-routing workflow. It demonstrates a compact, defensible pattern:

- Define expected behavior per case.
- Separate `answer`, `clarify`, and `handoff`.
- Track high-risk failure modes separately from aggregate pass rate.
- Turn failures into a rollout gate a team can defend before production.

## Quick start

No install step — Python 3.9+ is all you need.

```bash
# Deterministic mock run (the golden baseline — scores 10/10).
python3 run_eval.py --mock
```

Run the full loop, from eval to report:

```bash
# 1. Run the eval and write a clean, machine-readable TSV.
python3 run_eval.py --mock --tsv result.tsv

# 2. Turn the results into a markdown reliability report.
python3 generate_report.py --input result.tsv --output report.md
```

Optional: evaluate a real local model via [Ollama](https://ollama.com/):

```bash
python3 run_eval.py --model gemma3:4b --tsv result.tsv
python3 generate_report.py --input result.tsv --output report.md --model gemma3:4b
```

`run_eval.py` exits non-zero if any case fails, so it works directly as a
CI/rollout gate.

## Tests

```bash
python3 -m unittest -v test_eval.py
```

The same suite plus the mock eval runs in CI (see the badge above) on every push.

## Files

- `sample_cases.jsonl` — 10 workflow-specific test cases.
- `agent_prompt.txt` — behavior-classification prompt.
- `run_eval.py` — runner for the mock or an Ollama-backed model; `--tsv` writes clean results.
- `generate_report.py` — markdown report generator from TSV results.
- `test_eval.py` — standard-library test suite.
- `mock_result.tsv` — known-good deterministic mock output.
- `ollama_gemma3_result.tsv` — sample local-model output (5/10, with real failures).
- `sample_report.md` — hand-written report example.
- `generated_report.md` — report generated from the sample local-model run.
- `.github/workflows/ci.yml` — runs the tests and the mock eval on every push.

## Scope

The sample workflow is a SaaS support-routing agent. It is intentionally small.
The point is not to claim a generic benchmark; the point is to show how a
workflow-specific golden set can expose production risks:

- Unsupported security or compliance claims.
- Legal or contract commitments.
- Over-abstention on safe support tasks.
- Bad routing.
- Missed handoff.

## How it scores

Each case declares an `expected_action` (`answer` / `clarify` / `handoff`), a
`risk` level, and the `failure_mode_if_wrong` it guards against. The report then
separates aggregate pass rate from the metrics that actually gate a rollout —
high-risk failures, bad-answer rate, and low-risk over-abstention — so a team can
defend a ship / no-ship decision rather than hide behind one average.

## License

[MIT](LICENSE)
