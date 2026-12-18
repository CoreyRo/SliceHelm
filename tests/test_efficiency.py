import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime"))

import kit
from evidence import COMPATIBLE_VERIFIERS
from preferences import CHOICES
from storage import locked_state


class EfficiencyTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.git("init", "-q")
        self.write("input", "first")
        self.git("add", "input")
        self.git("commit", "-qm", "initial")
        with locked_state(self.root) as state:
            state["issues"].extend([{"id": "EXPORT-01"}, {"id": "UNRELATED"}])
        self.write("report.xml", '<testsuite tests="1"><testcase name="export"/></testsuite>')
        self.write("output", "artifact")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.com",
                        "-C", str(self.root), *args], check=True, capture_output=True)

    def write(self, path, data):
        (self.root / path).write_text(data, encoding="utf-8")

    def command(self, *args, error=None):
        result = io.StringIO()
        errors = io.StringIO()
        with contextlib.redirect_stdout(result), contextlib.redirect_stderr(errors):
            code = kit.main([args[0], "--root", str(self.root), *args[1:]])
        if error:
            self.assertEqual(code, 2)
            self.assertIn(error, errors.getvalue())
            return None
        self.assertEqual(code, 0, errors.getvalue())
        return json.loads(result.getvalue())

    def record(self, kind="integrated", card="EXPORT-01"):
        return self.command("evidence", "record", card, "--kind", kind, "--format", "junit",
                            "--report", "report.xml", "--artifact", "output",
                            "--input", "input", "--setting", "platform=generic")["id"]

    def handoff(self, evidence_id, *, target="local", target_id="destination", mode="completion",
                readback=False, error=None):
        args = ("--readback", "readback.json") if readback else ()
        return self.command("handoff", "reconcile" if readback else "preview", "EXPORT-01",
                            "--target", target, "--target-id", target_id, "--mode", mode,
                            "--evidence", evidence_id, *args, error=error)

    def test_preview_and_reconcile(self):
        first = self.record()
        preview = self.handoff(first)
        self.assertEqual(preview["action"], "preview")
        self.assertEqual(preview, self.handoff(first))
        self.assertNotEqual(preview["id"], self.handoff(first, target_id="other")["id"])
        self.assertNotEqual(preview["id"], self.handoff(first, mode="review")["id"])
        self.write("readback.json", "null")
        self.assertEqual(self.handoff(first, readback=True)["action"], "create")
        receipt = {"id": preview["id"], "payloadHash": preview["payloadHash"], "recordId": "existing"}
        self.write("readback.json", json.dumps(receipt))
        self.assertEqual(self.handoff(first, readback=True)["action"], "skip")
        changed = self.handoff(self.record(), readback=True)
        self.assertEqual(changed["id"], preview["id"])
        self.assertEqual(changed["action"], "update")
        self.assertEqual(changed["recordId"], "existing")
        receipt["id"] = "wrong"
        self.write("readback.json", json.dumps(receipt))
        self.handoff(first, readback=True, error="Conflicting")

    def test_blocks_stale_missing_changed_and_out_of_scope(self):
        receipt = self.record()
        self.handoff("unknown", error="Expected one evidence record")
        self.handoff(receipt, readback=True, error="readback.json")
        self.handoff(self.record(card="UNRELATED"), error="outside")
        self.handoff(self.record(kind="focused"), error="Fresh integrated")
        self.write("output", "different")
        self.handoff(receipt, error="artifacts")
        self.write("output", "artifact")
        self.write("input", "different")
        self.handoff(receipt, error="inputs")
        self.write("input", "first")
        self.git("commit", "--allow-empty", "-qm", "new head")
        self.handoff(receipt, error="--setting")
        self.handoff(receipt, mode="release", error="stale Git HEAD")
        args = ("handoff", "preview", "EXPORT-01", "--target", "local", "--target-id", "destination",
                "--mode", "completion", "--evidence", receipt, "--setting")
        self.command(*args, "platform=other", error="--setting")
        preview = self.command(*args, "platform=generic")
        self.assertNotEqual(preview["payload"]["revision"], preview["payload"]["evidence"][0]["revision"])

    def test_preferences_disable_before_reading_evidence(self):
        self.assertEqual(self.handoff("unknown", target="github")["action"], "disabled")
        preferences = {key: choices[0] for key, choices in CHOICES.items()}
        preferences.update(github="off", tracker="markdown")
        self.write(".delivery-kit/preferences.json", json.dumps(preferences))
        self.assertEqual(self.handoff("unknown", target="linear")["action"], "disabled")
        self.assertEqual(self.handoff("unknown", target="github")["action"], "disabled")
        self.assertEqual(self.handoff(self.record(), target="markdown")["action"], "preview")

    def test_handoff_rejects_changed_acceptance_for_recorded_scope(self):
        with locked_state(self.root) as state:
            state["issues"][0]["acceptance"] = "Export filtered rows"
        receipt = self.record()
        self.handoff(receipt)
        with locked_state(self.root) as state:
            state["issues"][0]["acceptance"] = "Export filtered rows and headers"
        self.handoff(receipt, error="acceptance criteria changed")

    def test_external_payload_omits_paths_and_settings_but_hash_covers_them(self):
        preferences = {key: choices[0] for key, choices in CHOICES.items()}
        self.write(".delivery-kit/preferences.json", json.dumps(preferences))
        receipt = self.record()
        for target in ("github", "linear"):
            preferences["tracker"] = "linear" if target == "linear" else "markdown"
            self.write(".delivery-kit/preferences.json", json.dumps(preferences))
            preview = self.handoff(receipt, target=target)
            record = preview["payload"]["evidence"][0]
            self.assertEqual(record["revision"], preview["payload"]["revision"])
            self.assertEqual(set(record["report"]), {"sha256"})
            self.assertEqual(set(record["inputs"][0]), {"sha256", "files"})
            self.assertEqual(set(record["artifacts"][0]), {"sha256"})
            self.assertNotIn("settings", record)
            for value in ("report.xml", "generic", "platform", '"path"'):
                self.assertNotIn(value, json.dumps(preview))
        with locked_state(self.root) as state:
            state["events"][-1]["settings"]["platform"] = "changed"
        changed = self.handoff(receipt, target="linear")
        self.assertEqual(changed["payload"], preview["payload"])
        self.assertEqual(changed["id"], preview["id"])
        self.assertNotEqual(changed["payloadHash"], preview["payloadHash"])

    def test_previous_verifier_records_are_rechecked(self):
        receipt = self.record()
        with locked_state(self.root) as state:
            state["events"][-1]["verifier"] = sorted(COMPATIBLE_VERIFIERS)[0]
        self.assertEqual(self.command("evidence", "verify", receipt)["id"], receipt)
        self.assertEqual(self.handoff(receipt)["action"], "preview")
        self.write("output", "changed")
        self.handoff(receipt, error="artifacts")

    def test_cache_receipt_is_content_keyed_and_verified(self):
        plan_args = ("--input", "input", "--setting", "tool=v1")
        key = self.command("build-cache", "plan", *plan_args)["key"]
        args = (*plan_args, "--artifact", "output")
        receipt = self.command("build-cache", "plan", *args, "--prebuild-key", key)
        self.write("receipt.json", json.dumps(receipt))
        self.assertEqual(self.command("build-cache", "verify", *args, "--receipt", "receipt.json"),
                         {"key": receipt["key"], "verified": True})
        self.write("output", "modified artifact")
        self.assertEqual(self.command("build-cache", "plan", *plan_args)["key"], receipt["key"])
        self.command("build-cache", "verify", *args, "--receipt", "receipt.json", error="differs")
        self.write("input", "modified source")
        self.assertNotEqual(self.command("build-cache", "plan", *plan_args)["key"], receipt["key"])
        self.command("build-cache", "plan", *args, "--prebuild-key", key, error="changed after")
        self.command("build-cache", "verify", *args, "--receipt", "missing.json", error="missing.json")
        self.command("build-cache", "plan", "--input", "output", *args, "--prebuild-key", key,
                     error="contains evidence output")

    @unittest.skipUnless(os.name == "nt", "case normalization is specific to Windows")
    def test_windows_rejects_case_aliases(self):
        self.command("evidence", "record", "EXPORT-01", "--kind", "focused", "--format", "junit",
                     "--report", "report.xml", "--artifact", "REPORT.XML", "--input", "input",
                     "--setting", "tool=v1", error="paths must be distinct")
        self.command("evidence", "record", "EXPORT-01", "--kind", "focused", "--format", "junit",
                     "--report", "report.xml", "--artifact", "output", "--input", "OUTPUT",
                     "--setting", "tool=v1", error="contains evidence output")
        args = ("--input", "input", "--setting", "tool=v1")
        key = self.command("build-cache", "plan", *args)["key"]
        self.command("build-cache", "plan", *args, "--input", "INPUT", error="paths must be distinct")
        self.command("build-cache", "plan", *args, "--artifact", "output", "--artifact", "OUTPUT",
                     "--prebuild-key", key, error="paths must be distinct")
