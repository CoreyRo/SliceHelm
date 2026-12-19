from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime"))

from context_delta import deliver, restore


class DeltaTests(unittest.TestCase):
    def setUp(self):
        self.identity = ["/project", "P", "qa", ["qa"], "worker-A"]
        self.before = {
            "scope": "P",
            "register": [{"card": f"P-{i}", "state": "ready"} for i in range(40)],
            "evidence": {"qa": {"P-1": {"result": "pass"}}, "records": [{"id": "proof"}]},
            "checkpoint": {"next": "Old private note"},
        }
        full, self.ack = deliver(self.before, None, self.identity)
        self.assertEqual(restore(None, full, self.identity, None, self.ack), self.before)
        self.after = deepcopy(self.before)
        self.after["register"][1]["state"] = "blocked"
        self.after["evidence"]["qa"]["P-1"]["result"] = "fail"
        self.after["checkpoint"] = {"holds": ["Owner paused"]}

    def test_round_trip_and_unchanged_holds(self):
        patch, target = deliver(self.after, self.before, self.identity, self.ack)
        self.assertEqual(patch["base"], self.ack)
        self.assertEqual(patch["checkpoint"], self.after["checkpoint"])
        self.assertNotIn("Old private note", json.dumps(patch))
        self.assertEqual(restore(self.before, json.loads(json.dumps(patch)), self.identity, self.ack, target),
                         self.after)
        self.assertEqual(self.before["register"][1]["state"], "ready")
        same, receipt = deliver(self.after, self.after, self.identity, target)
        self.assertEqual(receipt, target)
        self.assertEqual(same["checkpoint"], self.after["checkpoint"])
        self.assertEqual(same["register"], {})

    def test_missing_stale_or_foreign_receipt(self):
        for index, value in enumerate(["/other", "Q", "pm", [], "worker-B"]):
            identity = self.identity.copy()
            identity[index] = value
            payload, target = deliver(self.after, self.before, identity, self.ack)
            self.assertEqual(payload, self.after)
            self.assertNotEqual(target, deliver(self.after, None, self.identity)[1])
        for previous, ack in ((None, self.ack), (self.before, None), (self.before, "wrong"),
                              (self.after, self.ack)):
            self.assertEqual(deliver(self.after, previous, self.identity, ack)[0], self.after)

    def test_full_fallback_for_structural_or_unknown_changes(self):
        for change in (
            lambda live: live["register"].reverse(),
            lambda live: live["register"].pop(),
            lambda live: live["register"][0].pop("state"),
            lambda live: live["evidence"]["records"].clear(),
            lambda live: live["evidence"]["qa"].clear(),
            lambda live: live.update(unknown=True),
            lambda live: live.update(register=None),
            lambda live: live.update(scope="Q"),
        ):
            live = deepcopy(self.after)
            change(live)
            self.assertEqual(deliver(live, self.before, self.identity, self.ack)[0], live)

    def test_tiny_board_and_unscoped_state(self):
        for live in ({**self.after, "register": self.after["register"][:1]}, {"heldScopes": ["P"]}):
            _, ack = deliver(live, None, self.identity)
            self.assertEqual(deliver(live, live, self.identity, ack)[0], live)

    def test_tampering_fails_closed(self):
        patch, target = deliver(self.after, self.before, self.identity, self.ack)
        for changed in ({"checkpoint": {}}, {"base": "wrong"}, {"qa": {}}, {"extra": True},
                        {"register": {"-1": {}}}, {"register": {"999": {}}},
                        {"register": {"01": self.after["register"][1]}}):
            with self.assertRaises(ValueError):
                restore(self.before, {**patch, **changed}, self.identity, self.ack, target)
        for payload in (patch, self.after):
            with self.assertRaises(ValueError):
                restore(self.before, payload, self.identity, self.ack, "wrong")
        with self.assertRaises(ValueError):
            restore(self.after, patch, self.identity, self.ack, target)
