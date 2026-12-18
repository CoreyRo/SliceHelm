"""Compare carrying prior instructions forward with scoped login-page retrieval.

Run from the kit checkout with tiktoken and a cached o200k_base vocabulary.
No project files are sent to a model. The fixture uses the shipped skills.
"""
import json
import sys
import tempfile
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/software-delivery-kit/runtime"))
import context_compiler
import context_store
from context import MANAGED_SKILLS

BRIEF = """# LOGIN-01
Build a responsive sign-in page for an existing application. Use the existing
authentication client. A successful sign-in opens the dashboard. On failure,
show an accessible error and let the user retry. Never log credentials.
No account creation, password recovery, backend changes or deployment.
"""
STAGES = [
    ("Plan the page", "coordinator", "planning", ["slice-planning"],
     "Define the login page scope and acceptance cases for success, rejection and network failure."),
    ("Design the form", "developer", "design_form", ["ui-consistency", "accessibility"],
     "Design email and password fields, labels, keyboard focus, loading states and accessible error text."),
    ("Connect sign-in", "developer", "connect_client", ["ui-consistency"],
     "Submit through the existing authentication client. Prevent duplicate submissions and redirect on success."),
    ("Run smoke checks", "developer", "task_completed", ["department-delegation", "verification-evidence"],
     "Exercise failed sign-in, retry, offline recovery and dashboard redirect. Hand off smoke evidence to QA."),
    ("Verify acceptance", "qa", "ready_for_review", ["department-delegation", "verification-evidence", "accessibility"],
     "Reuse passing smoke checks. Check the remaining keyboard and screen reader acceptance cases on narrow screens."),
    ("Close the slice", "coordinator", "closure", ["slice-operations", "board-reconciliation", "verification-evidence"],
     "Reconcile the sign-in cards with QA results and record remaining release gates. Do not deploy."),
]
CLOSE = ".agents/skills/slice-operations/references/close.md"


def benchmark(encode):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        paths = {"AGENTS.md": "AGENTS.md", CLOSE: CLOSE}
        paths.update({name: f".agents/skills/{name}/SKILL.md" for name in MANAGED_SKILLS})
        for path in paths.values():
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / path).read_bytes())
        (root / "login.md").write_text("---\nid: login\ntype: rule\nmandatory: true\n---\n" + BRIEF,
                                      encoding="utf-8")
        paths["login"] = "login.md"
        for _, _, operation, skills, task in STAGES:
            key = "login-" + operation
            paths[key] = key + ".md"
            (root / paths[key]).write_text(
                f"---\nid: {key}\ntype: rule\nmandatory: true\ntriggers: [{operation}]\n"
                f"requires: [{', '.join(skills)}]\n---\n{task}\n", encoding="utf-8")
        with closing(context_store.connect(root)) as db:
            context_store.sync(db, root, list(paths.values()))
            # Both sides count passage bodies only. Never count an earlier
            # packet twice inside a single handoff or include future steps.
            prior = {}
            rows = []
            for name, role, operation, skills, task in STAGES:
                result = context_compiler.compile_context(db, task, role, operation=operation)
                required = ["AGENTS.md", "login", "login-" + operation, *skills]
                if operation == "closure":
                    required.append(CLOSE)
                if result["missingMandatoryIds"] or not set(required) <= set(result["mandatoryIds"]):
                    raise ValueError(f"Incomplete mandatory coverage for {name}")
                supplied = {p["text"] for p in result["passages"] if p["mandatory"]}
                for key in required:
                    for row in db.execute("SELECT c.text FROM chunks c JOIN documents d ON d.id=c.document_id "
                                          "WHERE d.key=? ORDER BY c.start_line", (key,)):
                        if row[0] not in supplied:
                            raise ValueError(f"Missing mandatory passage for {name}: {key}")
                        prior.setdefault(row[0], None)
                manual = len(encode("\n".join(prior)))
                scoped = len(encode("\n".join(p["text"] for p in result["passages"])))
                rows.append({"stage": name, "manual": manual, "slicehelm": scoped})
            return rows


if __name__ == "__main__":
    import tiktoken
    rows = benchmark(tiktoken.get_encoding("o200k_base").encode_ordinary)
    print(json.dumps({"stages": rows, "total": {k: sum(r[k] for r in rows)
                                               for k in ("manual", "slicehelm")}}, indent=2))
