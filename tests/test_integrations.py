import contextlib
from datetime import datetime, timedelta, timezone
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime"))
import integrations
from storage import locked_state, read_state


PROJECT = "00000000-0000-4000-8000-000000000001"
PARENT = "00000000-0000-4000-8000-000000000002"
CHILD = "00000000-0000-4000-8000-000000000003"
GITHUB_TOKEN = "fixture-github-secret"
LINEAR_TOKEN = "fixture-linear-secret"
LOCAL_CARD = {
    "id": "EXAMPLE-1", "title": "Local task", "status": "ready", "parentId": None,
    "blockedBy": [], "acceptance": "Confirm the result.", "source": "local", "url": None,
}


def github_issue(number, scope="team/project", title="Issue", **details):
    return {
        "repository_url": f"https://api.github.com/repos/{scope}",
        "html_url": f"https://github.com/{scope}/issues/{number}",
        "number": number, "title": title, "state": "open", "body": None, **details,
    }


def linear_issue(uuid, number, parent=None, scope=PROJECT):
    return {
        "id": uuid, "identifier": f"EX-{number}", "title": f"Roadmap issue {number}",
        "description": "Expected behavior.", "state": {"type": "started"}, "parent": parent,
        "project": {"id": scope}, "url": f"https://linear.app/example/issue/EX-{number}",
    }


def linear_page(*rows, cursor=None):
    return {"data": {"approved": {"id": PROJECT}, "issues": {"nodes": list(rows), "pageInfo": {
        "hasNextPage": cursor is not None, "endCursor": cursor,
    }}}}, {}


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        secrets = patch.dict(os.environ, {
            "GITHUB_TOKEN": GITHUB_TOKEN, "LINEAR_API_KEY": LINEAR_TOKEN,
        }, clear=True)
        secrets.start()
        self.addCleanup(secrets.stop)
        transport = patch.object(integrations, "_request", side_effect=AssertionError("Fixture required"))
        self.request = transport.start()
        self.addCleanup(transport.stop)
        with locked_state(self.root) as state:
            state["issues"].append(LOCAL_CARD)

    def sync(self, provider="github", scope="team/project", **kwargs):
        return integrations.sync(self.root, provider, scope, allow_network=True, **kwargs)

    def test_opt_in_explicit_scope_and_credential(self):
        with self.assertRaisesRegex(integrations.SyncError, "--allow-network"):
            integrations.sync(self.root, "github", "team/project")
        for scope in ("team", "team/..", "https://github.com/team/project", "team/project/other"):
            with self.assertRaisesRegex(integrations.SyncError, "explicit"):
                self.sync(scope=scope)
        with self.assertRaisesRegex(integrations.SyncError, "UUID"):
            self.sync("linear", "P-EX-1")
        del os.environ["GITHUB_TOKEN"]
        with self.assertRaisesRegex(integrations.SyncError, "GITHUB_TOKEN"):
            self.sync()
        self.request.assert_not_called()

    def test_offline_status_and_local_state(self):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            self.assertEqual(integrations.run(self.root, ["status"]), 0)
        output = stream.getvalue()
        self.assertEqual(json.loads(output)["scopes"], [])
        self.assertIn("offline", output)
        self.assertNotIn(GITHUB_TOKEN, output)
        self.assertNotIn(LINEAR_TOKEN, output)
        self.assertEqual(read_state(self.root)["issues"], [LOCAL_CARD])
        self.request.assert_not_called()

    def test_github_pages_are_built_at_the_fixed_host_and_prs_excluded(self):
        self.request.side_effect = [
            ([github_issue(1), github_issue(2, pull_request={})], {
                "Link": '<https://unapproved.invalid/other>; rel="next"',
            }),
            ([github_issue(3)], {}),
        ]
        result = self.sync(scope="TEAM/PROJECT")
        self.assertEqual(result["fetched"], 2)
        for index, call in enumerate(self.request.call_args_list, start=1):
            url, headers = call.args
            parsed = urlsplit(url)
            self.assertEqual((parsed.netloc, parsed.path), ("api.github.com", "/repos/team/project/issues"))
            self.assertEqual(parse_qs(parsed.query)["page"], [str(index)])
            self.assertEqual(headers["Authorization"], f"Bearer {GITHUB_TOKEN}")
        self.assertEqual(read_state(self.root)["issues"][0], LOCAL_CARD)

    def test_delta_uses_previous_success_and_full_reconciles_only_its_scope(self):
        self.request.side_effect = [
            ([github_issue(1), github_issue(2)], {}),
            ([github_issue(1, scope="team/other")], {}),
            ([github_issue(2, title="Revised")], {}),
            ([github_issue(2, title="Completed", state_reason="not_planned")], {}),
        ]
        first = self.sync()
        self.sync(scope="team/other")
        delta = self.sync()
        self.assertEqual(delta["mode"], "incremental")
        self.assertEqual(delta["fullAt"], first["fullAt"])
        delta_url = self.request.call_args.args[0]
        self.assertIn("since", parse_qs(urlsplit(delta_url).query))
        self.assertEqual(len(read_state(self.root)["issues"]), 4)
        self.assertEqual(self.sync(full=True)["mode"], "full")
        self.assertNotIn("since", parse_qs(urlsplit(self.request.call_args.args[0]).query))
        self.assertEqual(read_state(self.root)["issues"][0], LOCAL_CARD)
        remaining = read_state(self.root)["issues"][1:]
        self.assertEqual([row["source"] for row in remaining], ["github/team/other", "github/team/project"])
        self.assertEqual(remaining[1]["status"], "blocked")
        self.assertNotEqual(remaining[0]["id"], remaining[1]["id"])

    def test_wrong_scope_and_midstream_error_preserve_last_good_snapshot(self):
        self.request.side_effect = [
            ([github_issue(1)], {}),
            ([github_issue(1, scope="team/other")], {}),
            ([github_issue(2)], {"Link": '<next>; rel="next"'}),
            integrations.SyncError("Tracker request failed (HTTP 429)."),
        ]
        self.sync()
        snapshot = read_state(self.root)
        with self.assertRaisesRegex(integrations.SyncError, "outside"):
            self.sync()
        self.assertEqual(read_state(self.root), snapshot)
        with self.assertRaisesRegex(integrations.SyncError, "429"):
            self.sync()
        self.assertEqual(read_state(self.root), snapshot)

    def test_linear_cursor_parent_scope_and_delta_query(self):
        parent = {"id": PARENT, "project": {"id": PROJECT}}
        self.request.side_effect = [
            linear_page(linear_issue(PARENT, 1), cursor="next"),
            linear_page(linear_issue(CHILD, 2, parent)),
            linear_page(),
        ]
        self.assertEqual(self.sync("linear", PROJECT)["fetched"], 2)
        rows = read_state(self.root)["issues"][1:]
        self.assertEqual(rows[1]["parentId"], rows[0]["id"])
        self.assertEqual(rows[1]["status"], "in_progress")
        first, second = (call.args for call in self.request.call_args_list)
        self.assertEqual(first[0], integrations.LINEAR_URL)
        self.assertEqual(first[1]["Authorization"], LINEAR_TOKEN)
        self.assertEqual(first[2]["variables"], {"project": PROJECT, "scope": PROJECT, "after": None})
        self.assertEqual(second[2]["variables"]["after"], "next")
        self.sync("linear", PROJECT)
        delta = self.request.call_args.args[2]
        self.assertIn("updatedAt: {gte: $since}", delta["query"])
        self.assertIn("DateTimeOrDuration", delta["query"])
        self.assertIn("since", delta["variables"])
        self.assertEqual(read_state(self.root)["issues"][1:], rows)

    def test_linear_error_outside_scope_and_repeated_cursor(self):
        self.request.side_effect = [
            linear_page(linear_issue(PARENT, 1, scope=CHILD)),
            ({"errors": [{"message": LINEAR_TOKEN}]}, {}),
            linear_page(cursor="repeated"),
            linear_page(cursor="repeated"),
        ]
        with self.assertRaisesRegex(integrations.SyncError, "outside"):
            self.sync("linear", PROJECT)
        with self.assertRaisesRegex(integrations.SyncError, "rejected") as failure:
            self.sync("linear", PROJECT)
        self.assertNotIn(LINEAR_TOKEN, str(failure.exception))
        with self.assertRaisesRegex(integrations.SyncError, "cursor"):
            self.sync("linear", PROJECT)
        self.assertEqual(read_state(self.root)["issues"], [LOCAL_CARD])

    def test_credential_echo_is_rejected(self):
        self.request.side_effect = [([github_issue(1, title=GITHUB_TOKEN)], {})]
        with self.assertRaisesRegex(integrations.SyncError, "active credential") as failure:
            self.sync()
        self.assertNotIn(GITHUB_TOKEN, str(failure.exception))
        self.assertEqual(read_state(self.root)["issues"], [LOCAL_CARD])

    def test_cache_age_does_not_trigger_a_full_scan(self):
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.request.side_effect = [([], {}), ([], {})]
        with patch.object(integrations, "_now", return_value=now):
            self.sync()
            self.assertFalse(integrations.status(self.root)["scopes"][0]["stale"])
        with patch.object(integrations, "_now", return_value=now + timedelta(hours=25)):
            self.assertTrue(integrations.status(self.root)["scopes"][0]["stale"])
            self.assertEqual(self.sync()["mode"], "incremental")
            self.assertFalse(integrations.status(self.root)["scopes"][0]["stale"])


class TransportTests(unittest.TestCase):
    @patch.object(integrations, "build_opener")
    def test_http_error_excludes_response_body_and_uses_no_redirect_opener(self, opener):
        opener.return_value.open.side_effect = HTTPError(
            integrations.LINEAR_URL, 403, LINEAR_TOKEN, {}, io.BytesIO(LINEAR_TOKEN.encode()),
        )
        with self.assertRaisesRegex(integrations.SyncError, "HTTP 403") as failure:
            integrations._request(integrations.LINEAR_URL, {"Authorization": LINEAR_TOKEN})
        self.assertNotIn(LINEAR_TOKEN, str(failure.exception))
        self.assertIsInstance(opener.call_args.args[0], integrations.NoRedirect)
        self.assertIsNone(opener.call_args.args[0].redirect_request())


if __name__ == "__main__":
    unittest.main()

