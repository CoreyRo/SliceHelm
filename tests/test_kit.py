import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime/kit.py"


class KitTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def invoke(self, *args, input_text=None, cwd=None, bound_root=None):
        env = dict(os.environ)
        env.pop("DELIVERY_KIT_ROOT", None)
        if bound_root:
            env["DELIVERY_KIT_ROOT"] = str(bound_root)
        return subprocess.run(
            [sys.executable, "-B", str(KIT), *args], text=True, input=input_text,
            capture_output=True, cwd=cwd or self.root, timeout=15, env=env, check=True,
        )

    def test_init_example_once_and_empty(self):
        args = ("init", "--demo", "--root", str(self.root))
        self.assertTrue(json.loads(self.invoke(*args).stdout)["exampleAdded"])
        self.assertFalse(json.loads(self.invoke(*args).stdout)["exampleAdded"])
        result = json.loads(self.invoke("status").stdout)
        self.assertEqual(result["counts"]["backlog"], 2)
        other = self.root / "empty"
        other.mkdir()
        self.invoke("init", "--root", str(other), "--empty")
        self.assertFalse(json.loads(self.invoke("status", "--root", str(other)).stdout)["issues"])

    def test_real_stdio_mcp_and_no_ambient_root(self):
        self.invoke("init", "--demo")
        (self.root / "README.md").write_text("Filtered orders should be explicit.\n", encoding="utf-8")
        self.invoke("knowledge", "index", "README.md")
        messages = [
            {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
            {"method": "notifications/initialized"},
            {"id": 2, "method": "tools/list"},
            {"id": 3, "method": "tools/call", "params": {"name": "packet", "arguments": {"id": "EXPORT-01"}}},
            {"id": 4, "method": "tools/call", "params": {"name": "search", "arguments": {"query": "Filtered orders"}}},
            {"id": 5, "method": "tools/call", "params": {"name": "status", "arguments": {"root": "."}}},
            {"id": 6, "method": "tools/call", "params": {"name": "status"}},
        ]
        frames = "".join(json.dumps({"jsonrpc": "2.0", **message}) + "\n" for message in messages)
        plugin = KIT.parents[1]
        bound = self.invoke("mcp", "--root", str(self.root), input_text=frames, cwd=plugin)
        self.assertEqual(bound.stderr, "")
        results = {row["id"]: row["result"] for row in map(json.loads, bound.stdout.splitlines())}
        self.assertEqual(results[1]["protocolVersion"], "2025-06-18")
        self.assertEqual(results[1]["serverInfo"]["name"], "teamstaq")
        self.assertEqual({tool["name"] for tool in results[2]["tools"]}, {
            "search", "packet", "status", "get_context", "get_rules", "get_skill", "search_knowledge",
            "get_dependencies", "get_changes_since", "get_evidence", "get_index_health",
        })
        self.assertEqual(json.loads(results[3]["content"][0]["text"])["slice"]["id"], "EXPORT-01")
        self.assertEqual(json.loads(results[4]["content"][0]["text"])[0]["path"], "README.md")
        self.assertTrue(results[5]["isError"])
        self.assertEqual(json.loads(results[6]["content"][0]["text"])["counts"]["backlog"], 2)
        bound_by_env = self.invoke("mcp", input_text=frames, cwd=plugin, bound_root=self.root)
        self.assertEqual(bound_by_env.stdout, bound.stdout)
        unbound = self.invoke("mcp", input_text=frames, cwd=plugin)
        results = {row["id"]: row["result"] for row in map(json.loads, unbound.stdout.splitlines())}
        self.assertEqual(len(results[2]["tools"]), 11)
        self.assertTrue(all(results[request]["isError"] for request in (3, 4, 6)))
