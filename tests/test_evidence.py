import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime"))

import evidence
from storage import locked_state, read_state


TAP = """TAP version 13
# Subtest: group
    # Subtest: nested
    ok 1 - nested
      ---
      duration_ms: 0.1
      ...
    1..1
ok 1 - group
  ---
  duration_ms: 0.2
  type: 'suite'
  ...
ok 2 - skipped test # SKIP unavailable
1..2
# tests 2
# suites 1
# pass 1
# fail 0
# cancelled 0
# skipped 1
# todo 0
# duration_ms 1.01
"""

JUNIT = """<testsuites tests="2" failures="0">
<testsuite name="group" tests="2" errors="0" skipped="1">
<testcase name="nested"/><testcase name="skip"><skipped/></testcase>
</testsuite>
</testsuites>"""


class ReportTests(unittest.TestCase):
    def test_valid(self):
        expected = {"tests": 2, "passed": 1, "skipped": 1, "todo": 0}
        self.assertEqual(evidence.parse_tap(TAP), expected)
        self.assertEqual(evidence.parse_junit(JUNIT), expected)

    def test_tap_rejects_bad_reports(self):
        for report in (
            TAP.replace("# skipped 1\n", ""),
            TAP.replace("ok 1 - nested", "not ok 1 - nested # TODO"),
            TAP.replace("1..2", "1..3"),
            TAP.replace("    1..1\n", ""),
            TAP.replace("ok 1 - group", "# missing group"),
            TAP.replace("    ok 1", "    ok 2"),
            TAP.replace("      ...\n", ""),
            TAP.replace("ok 1 - nested", "ok 1 - nested # SKIP"),
            TAP.rstrip(),
        ):
            with self.subTest(report=report), self.assertRaises(ValueError):
                evidence.parse_tap(report)

    def test_junit_rejects_bad_reports(self):
        for report in (
            JUNIT[:-5],
            JUNIT.replace('failures="0"', 'failures="1"'),
            JUNIT.replace('<testcase name="nested"/>', '<testcase name="nested"><failure/></testcase>'),
            JUNIT.replace('<testcase name="nested"/>', '<testcase name="nested"><error/></testcase>'),
            JUNIT.replace('<testcase name="nested"/>', '<testcase name="nested"><skipped/></testcase>'),
            "<!DOCTYPE testsuite>" + JUNIT,
            "<testsuite/>",
        ):
            with self.subTest(report=report), self.assertRaises(ValueError):
                evidence.parse_junit(report)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.git("init", "-q")
        (self.root / "src").mkdir()
        self.source = self.root / "src" / "example.txt"
        self.source.write_text("first", encoding="utf-8")
        self.report = self.root / "report.xml"
        self.report.write_text(JUNIT, encoding="utf-8")
        self.artifact = self.root / "app.bin"
        self.artifact.write_bytes(b"binary")
        self.git("add", "src")
        self.commit("initial")
        with locked_state(self.root) as state:
            state["issues"].append({"id": "EXAMPLE-01", "parentId": "SLICE"})

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, check=True)

    def commit(self, message):
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-qm", message)

    def invoke(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(evidence.run(self.root, list(args)), 0)
        return json.loads(output.getvalue())

    def record(self, kind="focused"):
        return self.invoke("record", "EXAMPLE-01", "--kind", kind, "--format", "junit", "--report",
                           "report.xml", "--artifact", "app.bin", "--input", "src", "--setting", "runner=v1")

    def reuse(self, event, version="v1"):
        return self.invoke("reuse", event["id"], "--input", "src", "--setting", f"runner={version}")

    def test_unrelated_commit_reuses_focused_result_but_input_changes_invalidate(self):
        event = self.record()
        self.assertTrue(self.invoke("verify", event["id"])["headMatches"])
        (self.root / "unrelated.txt").write_text("outside selection", encoding="utf-8")
        self.git("add", "unrelated.txt")
        self.commit("unrelated")
        self.assertFalse(self.reuse(event)["headMatches"])
        self.source.write_text("changed after test", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "inputs"):
            self.reuse(event)

    def test_new_input_file_and_changed_setting_invalidate(self):
        event = self.record()
        with self.assertRaisesRegex(ValueError, "settings"):
            self.reuse(event, "v2")
        (self.source.parent / "new.txt").write_text("added", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "inputs"):
            self.reuse(event)

    def test_artifact_and_report_changes_invalidate(self):
        event = self.record()
        self.artifact.write_bytes(b"new artifact")
        with self.assertRaisesRegex(ValueError, "artifacts"):
            self.reuse(event)
        self.artifact.write_bytes(b"binary")
        self.report.write_text(JUNIT + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "report"):
            self.reuse(event)

    def test_all_kinds_reuse_matching_fingerprints_across_commits(self):
        events = [self.record(kind) for kind in ("integrated", "final", "uat", "playtest")]
        before = read_state(self.root)
        for event in events:
            with self.subTest(kind=event["kind"]):
                self.assertEqual(self.reuse(event), event)
                with self.assertRaisesRegex(ValueError, "settings"):
                    self.reuse(event, "v2")
        self.assertEqual(read_state(self.root), before)
        self.source.write_text("changed", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "inputs"):
            self.reuse(events[0])
        self.source.write_text("first", encoding="utf-8")
        (self.root / "unrelated.txt").write_text("outside selection", encoding="utf-8")
        self.git("add", "unrelated.txt")
        self.commit("unrelated")
        for event in events:
            with self.subTest(kind=event["kind"]):
                self.assertFalse(self.invoke("verify", event["id"])["headMatches"])
                self.assertFalse(self.reuse(event)["headMatches"])
                with patch.object(evidence, "environment_digest", return_value="other"):
                    with self.assertRaisesRegex(ValueError, "environment"):
                        self.reuse(event)

    def test_paths_cannot_escape_root_or_read_state(self):
        for path in ("../other", ".delivery-kit/state.json", ".git/config"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                evidence.project_path(self.root, path)

    def test_acceptance_change_invalidates_only_affected_card(self):
        with locked_state(self.root) as state:
            state["issues"][0]["acceptance"] = "Render dashboard"
            state["issues"].append({"id": "OTHER", "acceptance": "Export data"})
        first = self.record()
        other = self.invoke("record", "OTHER", "--kind", "focused", "--format", "junit",
                            "--report", "report.xml", "--input", "src", "--setting", "runner=v1",
                            "--criterion", "export-headers")
        with locked_state(self.root) as state:
            self.assertEqual(state["events"][-1]["criteria"], ["export-headers"])
            state["issues"][0]["acceptance"] = "Render dashboard without error"
        with self.assertRaisesRegex(ValueError, "acceptance criteria changed"):
            self.reuse(first)
        self.reuse(other)

    def test_dependency_and_toolchain_changes_identify_affected_selection(self):
        dependency = self.root / "lockfile"
        dependency.write_text("dependency 1", encoding="utf-8")
        event = self.invoke("record", "EXAMPLE-01", "--kind", "focused", "--format", "junit",
                            "--report", "report.xml", "--input", "src", "--input", "lockfile",
                            "--setting", "toolchain=v1")
        args = ("reuse", event["id"], "--input", "src", "--input", "lockfile", "--setting")
        with self.assertRaisesRegex(ValueError, "settings changed: toolchain"):
            self.invoke(*args, "toolchain=v2")
        dependency.write_text("dependency 2", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, r"inputs \(lockfile\)"):
            self.invoke(*args, "toolchain=v1")
