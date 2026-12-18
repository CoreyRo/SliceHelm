import unittest
from unittest.mock import patch

from scripts import benchmark_login as login


class LoginBenchmarkTests(unittest.TestCase):
    def test_role_obligations_and_context_size(self):
        compile_context = login.context_compiler.compile_context
        packets = {}

        def capture(*args, **kwargs):
            result = compile_context(*args, **kwargs)
            packets[kwargs["operation"]] = "\n".join(
                p["text"] for p in result["passages"] if p["mandatory"])
            return result

        with patch.object(login.context_compiler, "compile_context", capture):
            rows = login.benchmark(str.encode)
        self.assertEqual(len(rows), 6)
        for row in rows:
            self.assertLessEqual(row["slicehelm"], row["manual"], row["stage"])
        for stage in ("task_completed", "ready_for_review"):
            for rule in ("PM never tests", "Pass|Fail <evidence link>", "Never repeat verified smoke",
                         "After slice completion", "Verify builds at milestone completion"):
                self.assertIn(rule, packets[stage])
        for gate in ("qa_merge=on", "github=on", "expected-head guard"):
            self.assertIn(gate, packets["closure"])

    def test_document_ids_alone_cannot_prove_coverage(self):
        compile_context = login.context_compiler.compile_context

        def truncate(*args, **kwargs):
            result = compile_context(*args, **kwargs)
            result["passages"].remove(next(p for p in result["passages"] if p["mandatory"]))
            return result

        with patch.object(login.context_compiler, "compile_context", truncate):
            with self.assertRaisesRegex(ValueError, "Missing mandatory passage"):
                login.benchmark(str.encode)
