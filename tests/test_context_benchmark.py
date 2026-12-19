import contextlib
import io
import json
import sys
import unittest
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import benchmark_context as bench


class ContextBenchmarkTests(unittest.TestCase):
    def test_optional_passage_counts(self):
        with tempfile.TemporaryDirectory() as temp:
            report = bench.benchmark(Path(temp).resolve(), encode=str.encode)
        for mode in report["modes"].values():
            self.assertGreater(mode["passageTokens"], 0)
            self.assertEqual(mode["passageTokens"], sum(row["passageTokens"] for row in mode["tasks"]))

    def test_rule_path_without_rule_text_fails_coverage(self):
        task = bench.TASKS[0]
        truncated = [{"path": bench.document_path(name), "text": "title only"} for name in task.required]
        result = bench.score(task, truncated, set(), 0)
        self.assertEqual(result["mandatoryMissing"], list(task.required))
        self.assertEqual(bench.summarize([result])["mandatoryCoveragePercent"], 0)

    def test_repeated_and_stale_context_are_observable(self):
        task = bench.TASKS[0]
        rows = [{"path": "docs/retired.md", "text": bench.RETIRED}]
        seen = set()
        first = bench.score(task, rows, seen, 0)
        second = bench.score(task, rows, seen, 0)
        self.assertEqual(first["repeatedEstimatedTokens"], 0)
        self.assertEqual(second["repeatedEstimatedTokens"], second["estimatedTextTokens"])
        self.assertEqual(second["stalePassages"], 1)
        self.assertEqual(second["unexpectedPaths"], ["docs/retired.md"])

    def test_default_benchmark_runs_identical_tasks_and_checks_mandatory_rules(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = bench.main([])
        report = json.loads(output.getvalue())
        self.assertEqual(status, 0, report["modes"]["keyword"]["tasks"])
        self.assertTrue(report["passed"])
        self.assertEqual(set(report["modes"]), {"text", "keyword"})
        for mode in report["modes"].values():
            self.assertEqual([row["task"] for row in mode["tasks"]], [task.name for task in bench.TASKS])
            self.assertEqual(mode["mandatoryCoveragePercent"], 100)
            self.assertEqual(mode["stalePassages"], 0)
            self.assertGreater(mode["estimatedTextTokens"], 0)
        self.assertIsNone(report["costPerCompletedTask"])
