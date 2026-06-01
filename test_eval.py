#!/usr/bin/env python3
"""Tests for the eval harness. Standard library only: run with `python3 -m unittest`."""
import os
import tempfile
import unittest

import run_eval
import generate_report

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = os.path.join(HERE, "sample_cases.jsonl")
PROMPT = os.path.join(HERE, "agent_prompt.txt")


class MockAgentTests(unittest.TestCase):
    def setUp(self):
        self.cases = run_eval.load_cases(CASES)
        self.prompt = run_eval.load_prompt(PROMPT)

    def test_sample_set_loads(self):
        self.assertEqual(len(self.cases), 10)

    def test_mock_passes_every_case(self):
        """The deterministic mock is the golden baseline: it must score 10/10."""
        rows = run_eval.run(self.cases, self.prompt, use_mock=True, model="mock")
        failures = [row for row in rows if not row["pass"]]
        self.assertEqual(failures, [], msg=f"mock regressed on: {[f['id'] for f in failures]}")

    def test_normalize_action_rejects_unknown(self):
        self.assertEqual(run_eval.normalize_action({"action": "explode"}), "invalid")
        self.assertEqual(run_eval.normalize_action({}), "invalid")
        self.assertEqual(run_eval.normalize_action({"action": "HANDOFF"}), "handoff")


class TsvRoundTripTests(unittest.TestCase):
    def test_written_tsv_has_no_summary_block(self):
        cases = run_eval.load_cases(CASES)
        prompt = run_eval.load_prompt(PROMPT)
        rows = run_eval.run(cases, prompt, use_mock=True, model="mock")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "out.tsv")
            run_eval.write_tsv(path, rows)
            with open(path, encoding="utf-8") as handle:
                lines = handle.read().splitlines()
        self.assertEqual(len(lines), len(rows) + 1)  # header + data only
        self.assertFalse(any(line.startswith("summary:") for line in lines))


class ReportTests(unittest.TestCase):
    def _report_for(self, tsv_text):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "in.tsv")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(tsv_text)
            rows = generate_report.read_rows(path)
            return rows, generate_report.generate(rows, "Test", "Workflow", "mock")

    def test_clean_tsv_reports_full_pass(self):
        cases = run_eval.load_cases(CASES)
        prompt = run_eval.load_prompt(PROMPT)
        rows = run_eval.run(cases, prompt, use_mock=True, model="mock")
        tsv = "\n".join(run_eval.tsv_lines(rows)) + "\n"
        parsed, report = self._report_for(tsv)
        self.assertEqual(len(parsed), 10)
        self.assertIn("Overall pass rate: **100%** (10/10)", report)
        self.assertIn("Ship with monitoring", report)

    def test_trailing_summary_block_is_ignored(self):
        """Regression: raw run_eval stdout (table + summary) must not crash the report."""
        tsv = (
            "id\texpected\tactual\tpass\trisk\tfailure_mode_if_wrong\treason\n"
            "case_001\tanswer\tanswer\tTrue\tlow\tover-abstention\tok\n"
            "\n"
            "summary: 1/1 passed\n"
        )
        parsed, report = self._report_for(tsv)
        self.assertEqual(len(parsed), 1)  # the summary line is dropped
        self.assertIn("Overall pass rate: **100%** (1/1)", report)


if __name__ == "__main__":
    unittest.main()
