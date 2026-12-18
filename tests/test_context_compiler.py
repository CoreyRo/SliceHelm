import hashlib
import json
import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime"))

import context_compiler as compiler
import context_store


class CompilerTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(context_store.SCHEMA)
        self.document("root", "Always consult authorization.", authority=100, path="AGENTS.md")
        self.document("kit", "Team responsibilities.", authority=90, path="AGENTS.software-delivery-kit.md")

    def document(self, key, text, authority=50, path=None, kind=None, roles=(), triggers=(), mandatory=True):
        digest = hashlib.sha256(text.encode()).hexdigest()
        document = self.db.execute(
            "INSERT INTO documents (path,key,hash,version,authority) VALUES (?,?,?,?,?)",
            (path or f"{key}.md", key, digest, "v1", authority),
        ).lastrowid
        chunk = self.db.execute(
            "INSERT INTO chunks (document_id,text,start_line,end_line,hash) VALUES (?,?,?,?,?)",
            (document, text, 1, 2, digest),
        ).lastrowid
        if kind == "rule":
            self.db.execute("INSERT INTO rules VALUES (?,?,?,?,?)",
                            (key, document, json.dumps(roles), json.dumps(triggers), mandatory))
        elif kind == "skill":
            self.db.execute("INSERT INTO skills VALUES (?,?)", (key, document))
        return chunk

    def relation(self, source, target, kind="requires"):
        self.db.execute("INSERT INTO relationships VALUES (?,?,?)", (source, target, kind))

    def compile(self, task="Complete task", role="gameplay-developer", budget=3000, operation="", **kwargs):
        return compiler.compile_context(self.db, task, role, budget, operation, **kwargs)

    def test_mandatory_kernel_rule_trigger_dependencies_survive_budget(self):
        self.document("qa-handoff", "Check acceptance.", kind="rule", roles=["developer"],
                      triggers=["task_completed", "ready_for_review"])
        self.document("evidence-reuse", "Inspect matching evidence.", kind="skill")
        self.document("defect-routing", "Route defects to owner.", kind="skill")
        self.document("pm-rule", "PM admin only.", kind="rule", roles=["PM"])
        self.relation("qa-handoff", "evidence-reuse")
        self.relation("evidence-reuse", "defect-routing")
        self.relation("defect-routing", "qa-handoff")
        result = self.compile(operation="ready-for-review", budget=1)
        self.assertEqual(set(result["mandatoryIds"]),
                         {"root", "kit", "qa-handoff", "evidence-reuse", "defect-routing"})
        self.assertTrue(result["overBudget"])
        self.assertTrue(all(row["mandatory"] for row in result["passages"]))
        self.assertNotIn("pm-rule", result["mandatoryIds"])
        self.assertEqual(len(result["passages"]), 5)
        self.assertEqual(result["passages"][0]["revision"], "v1")
        self.assertEqual(result["passages"][0]["start_line"], 1)
        self.assertEqual(compiler.dependencies(self.db, "qa-handoff")["requires"],
                         ["defect-routing", "evidence-reuse"])

    def test_specific_roles_and_task_phrase_are_deterministic(self):
        self.document("gameplay", "Gameplay task-specific rule.", kind="rule",
                      roles=["gameplay-developer"], triggers=["tower_movement"])
        self.document("backend", "Backend task-specific rule.", kind="rule",
                      roles=["backend-developer"], triggers=["tower_movement"])
        self.document("always", "Always applicable rule.", kind="rule")
        result = self.compile(task="Fix tower movement jitter")
        self.assertIn("gameplay", result["mandatoryIds"])
        self.assertIn("always", result["mandatoryIds"])
        self.assertNotIn("backend", result["mandatoryIds"])
        self.assertFalse(any("Backend task" in row["text"] for row in result["passages"]))
        self.assertNotIn("gameplay", self.compile(task="Fix tower movable part")["mandatoryIds"])

    def test_role_specific_replacement_cannot_override_another_role(self):
        self.document("review", "Original approval required.", kind="rule")
        self.document("finance", "Finance approval required.", kind="rule", roles=["finance"], authority=90)
        self.relation("finance", "review", "supersedes")
        for role, wanted, forbidden in (("qa", "review", "finance"), ("finance", "finance", "review")):
            result = self.compile(role=role, budget=1)
            self.assertIn(wanted, result["mandatoryIds"])
            self.assertNotIn(forbidden, result["mandatoryIds"])
            self.assertEqual(result["mandatoryIds"], compiler.rules(self.db, role, "")["mandatoryIds"])

    def test_unrelated_workflow_is_not_an_implicit_instruction(self):
        path = ".agents/skills/optimization-coordinator/SKILL.md"
        self.document("optimization-coordinator", "Run trials after a failure.", kind="skill", path=path)
        self.document("fixture", "A connection failure shows a retry button.")
        result = self.compile(task="Handle connection failure")
        self.assertEqual([p["path"] for p in result["passages"] if not p["mandatory"]], ["fixture.md"])
        self.assertIn(path, [p["path"] for p in self.compile(task="optimization coordinator trials")["passages"]])
        self.assertEqual(compiler.skill(self.db, "optimization-coordinator")["passages"][0]["path"], path)

    def test_incomplete_optional_procedure_never_served_as_complete(self):
        self.document("policy", "Refund procedure.")
        self.relation("policy", "absent", "requires")
        self.assertFalse(any(p["path"] == "policy.md" for p in self.compile(task="refund")["passages"]))

    def test_builtin_operation_route_and_dependencies(self):
        for key in ("department-delegation", "verification-evidence", "pause-resume"):
            self.document(key, f"{key} skill instructions.", kind="skill")
        self.document("custom", "Required evidence workflow.")
        self.relation("verification-evidence", "custom")
        self.assertEqual(set(self.compile(operation="task_completed")["mandatoryIds"]),
                         {"root", "kit", "department-delegation", "verification-evidence", "custom"})
        self.assertEqual(set(compiler.rules(self.db, "qa", "resume")["mandatoryIds"]),
                         {"root", "kit", "pause-resume"})
        self.assertEqual(len(compiler.skill(self.db, "verification-evidence")["passages"]), 2)

    def test_supersession_retains_kernel_and_higher_authority(self):
        self.document("old", "Obsolete movement instructions.", kind="rule", authority=60)
        self.document("new", "Current movement instructions.", authority=80)
        self.document("minor", "Lower authority movement advice.", authority=10)
        self.relation("new", "old", "supersedes")
        self.relation("minor", "new", "supersedes")
        self.relation("minor", "root", "supersedes")
        result = self.compile(task="movement")
        self.assertEqual(set(result["mandatoryIds"]), {"root", "kit", "new"})
        self.assertFalse(any("Obsolete" in row["text"] for row in result["passages"]))
        self.assertEqual(compiler.dependencies(self.db, "old")["supersededBy"], ["new"])

    def test_conflicting_cycles_retain_authoritative_replacement(self):
        self.document("a", "First rule.", authority=70, kind="rule")
        self.document("b", "Second rule.", authority=70, kind="rule")
        self.relation("a", "b", "supersedes")
        self.relation("b", "a", "supersedes")
        self.relation("a", "b")
        self.relation("b", "a")
        result = self.compile()
        self.assertEqual(set(result["mandatoryIds"]), {"root", "kit", "b"})

    def test_rank_fusion_optional_dependencies_and_budget(self):
        exact = self.document("exact", "Tower movement mechanics.")
        semantic = self.document("semantic", "Locomotion behavior.")
        shared = self.document("shared", "Tower tactics " + "details " * 100)
        self.relation("exact", "shared")
        self.assertEqual(compiler.ranked_ids([exact, semantic], [semantic]), [semantic, exact])
        result = self.compile(task="Tower movement", budget=32, vector_ids=[semantic, exact])
        self.assertTrue(any("Locomotion" in row["text"] for row in result["passages"]))
        self.assertFalse(any("Tower movement" in row["text"] for row in result["passages"]))
        self.assertLessEqual(result["estimatedTokens"], 32)
        self.assertEqual(result, self.compile(task="Tower movement", budget=32, vector_ids=[semantic, exact]))
        full = self.compile(task="Tower movement", vector_ids=[semantic, exact])
        self.assertTrue(any(row["path"] == "shared.md" for row in full["passages"]))
        self.assertEqual(sum(row["path"] == "shared.md" for row in full["passages"]), 1)

    def test_defaults_and_live_context_budget(self):
        result = compiler.compile_context(self.db, "Inspect", "project manager", live={"card": "EXAMPLE-01"})
        self.assertEqual(result["budget"], 1000)
        self.assertEqual(result["live"], {"card": "EXAMPLE-01"})
        without = compiler.compile_context(self.db, "Inspect", "project manager")
        self.assertGreater(result["estimatedTokens"], without["estimatedTokens"])

    def test_unresolved_mandatory_dependencies_are_reported(self):
        self.document("required", "Required workflow.", kind="rule")
        self.relation("required", "unindexed-skill")
        self.assertEqual(self.compile()["missingMandatoryIds"], ["unindexed-skill"])
        self.assertEqual(compiler.dependencies(self.db, "required")["missingRequiredIds"], ["unindexed-skill"])

    def test_retrieval_limits_incidental_and_semantic_only_matches(self):
        target = self.document("target", "Tower collision movement.")
        incidental = self.document("incidental", "Tower packaging.")
        first_vector = self.document("vector1", "Locomotion mechanics.")
        second_vector = self.document("vector2", "Export validation.")
        third_vector = self.document("vector3", "User account.")
        candidates = compiler.retrieval_candidates(
            self.db, "Fix the tower collision movement", [first_vector, second_vector, third_vector, target], set()
        )
        ids = {candidate["id"] for candidate in candidates}
        self.assertEqual(ids, {target, first_vector})
        self.assertNotIn(incidental, ids)


if __name__ == "__main__":
    unittest.main()
