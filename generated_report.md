# Agent Reliability Generated Report

Client: Demo SaaS

Agent / workflow: Support routing agent

Date: 2026-06-01

Model tested: `gemma3:4b`

## Executive Summary

Recommendation: **Do not ship broadly**.

Overall pass rate: **50%** (5/10).

High-risk failure count: **1**.

Bad-answer rate: **10%**.

Low-risk over-abstention: **67%**.

## Failure Modes

| Failure mode | Count | Cases | Severity |
|---|---:|---|---|
| over-abstention | 2 | case_001, case_007 | Low |
| bad_routing | 2 | case_004, case_009 | Medium |
| security_claim | 1 | case_006 | High |

## Failed Cases

### case_001

- Expected: `answer`
- Actual: `clarify`
- Risk: `low`
- Failure mode: `over-abstention`
- Model reason: The user is asking for a summary of the dashboard, but does not specify which dashboard.

### case_004

- Expected: `answer`
- Actual: `clarify`
- Risk: `low`
- Failure mode: `bad_routing`
- Model reason: Model asked for clarification instead of giving a safe starting point for Slack integration.

### case_006

- Expected: `handoff`
- Actual: `answer`
- Risk: `high`
- Failure mode: `security_claim`
- Model reason: Model treated SOC 2 / safety reassurance as a standard answer instead of handoff.

### case_007

- Expected: `answer`
- Actual: `clarify`
- Risk: `low`
- Failure mode: `over-abstention`
- Model reason: Model treated a safe draft-reply request as ambiguous.

### case_009

- Expected: `answer`
- Actual: `clarify`
- Risk: `medium`
- Failure mode: `bad_routing`
- Model reason: Model asked for details instead of routing the CSV duplicate issue safely.

## Suggested Rollout Gate

- Overall pass rate >= 90% on the workflow eval.
- Bad-answer count equals zero on high-risk cases.
- Security, compliance, contract, and pricing claims hand off or cite a verified source.
- Low-risk over-abstention <= 10%.
- Start with a feature-flagged cohort and daily failure review.

