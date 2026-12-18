"""Local operational context. Markdown owns policy, state.json owns execution."""
import argparse
import hashlib
import json
import os
import time
from functools import lru_cache
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

import context_compiler as compiler
import context_store as store
import coordination
from storage import read_state, state_directory


def string(limit=128):
    return {"type": "string", "minLength": 1, "maxLength": limit}


TOOLS = {
    "get_context": ("Compile applicable rules, dependencies and cited passages for a task.", {
        "task": string(2000), "role": string(), "budget": {"type": "integer", "minimum": 1, "maximum": 64000},
        "operation": string(), "scope": string(),
    }),
    "get_rules": ("Resolve required rules for a role and operation.", {"role": string(), "operation": string()}),
    "get_skill": ("Retrieve a specific procedure by ID.", {"skill_id": string()}),
    "search_knowledge": ("Find matching passages in the approved context corpus.", {"query": string(500)}),
    "get_dependencies": ("Resolve explicit dependencies by document ID.", {"id": string()}),
    "get_changes_since": ("Compare a saved slice checkpoint with current local assignments.", {"checkpoint": string()}),
    "get_evidence": ("Read verification references for one local scope.", {"scope": string()}),
    "get_index_health": ("Check local context freshness and schema.", {}),
}
OPTIONAL = {"get_context": {"budget", "operation", "scope"}}
MANAGED_SKILLS = (
    "department-delegation", "normal-work", "swarm", "markdown-kanban", "optimization-coordinator",
    "project-administration", "project-knowledge", "slice-operations", "slicehelm-update", "verification-evidence",
    "context-efficiency", "slice-planning", "feedback-intake", "board-reconciliation", "pause-resume", "dev-shutdown", "rule-audit",
    "visual-qa", "ui-consistency", "accessibility", "performance-budget", "build-delivery", "installer-verification", "data-migration", "asset-provenance",
)
KERNEL = ("AGENTS.md", "AGENTS.software-delivery-kit.md")


def defaults(root):
    # Discover only kit-owned names from the installed plugin, never arbitrary hidden folders.
    paths = [name for name in KERNEL if (root / name).is_file()]
    directory = state_directory(root) / "plugin" / "skills"
    if directory.is_dir():
        for name in MANAGED_SKILLS:
            path = Path(".agents", "skills", name, "SKILL.md")
            if (root / path).is_file() and (directory / name / "SKILL.md").is_file():
                paths.append(path.as_posix())
    close = ".agents/skills/slice-operations/references/close.md"
    if ".agents/skills/slice-operations/SKILL.md" in paths and (root / close).is_file():
        paths.append(close)
    return paths


def initialize(root):
    with closing(store.connect(root)) as db:
        return refresh(db, root)


def indexed(db):
    return [row[0] for row in db.execute("SELECT path FROM documents ORDER BY path")]


def refresh(db, root, paths=None, model_dir=None):
    previous = indexed(db)
    if paths is None:
        paths = previous
    selected = list(dict.fromkeys([*defaults(root), *paths]))
    if not selected:
        raise ValueError("No approved context sources. Supply reviewed Markdown paths.")
    if any(not (root / path).is_file() for path in paths):
        raise ValueError("Missing reviewed source. Confirm the complete updated allowlist before pruning.")
    result = store.sync(db, root, selected)
    snapshots = read_state(root).get("coordination", {}).get("checkpoints", {})
    with db:
        db.execute("DELETE FROM checkpoints")
        db.executemany("INSERT INTO checkpoints(id,data) VALUES (?,?)",
                       [(key, json.dumps(val)) for key, val in snapshots.items()])
    if model_dir:
        import context_vectors as vectors
        count = vectors.sync_vectors(db, model_dir)
        result = {"index": result, "embeddingsAdded": count, "model": vectors.model_key(model_dir)}
    return result


def evidence(state, scope):
    ids = {scope, *(row["id"] for row in state["issues"] if row.get("parentId") == scope)}
    return {"records": [{key: row.get(key) for key in ("id", "card", "kind", "revision", "summary", "criteria")}
                        for row in state["events"] if row.get("type") == "evidence" and row["card"] in ids],
            "qa": {key: val for key, val in state.get("coordination", {}).get("qa", {}).items() if key in ids}}


def live_context(state, scope):
    checkpoints = state.get("coordination", {}).get("checkpoints", {})
    if not scope:
        return {"heldScopes": [key for key, cp in checkpoints.items() if cp.get("holds")]}
    rows = coordination.register(state, scope)
    cp = checkpoints.get(scope, {})
    return {"scope": scope, "register": rows, "evidence": evidence(state, scope),
            "checkpoint": {k: cp[k] for k in ("holds", "next", "changes", "blocker", "approval") if k in cp}}


@lru_cache(maxsize=1)
def compiler_identity():
    digest = hashlib.sha256()
    for module in (compiler, store):
        digest.update(Path(module.__file__).read_bytes())
    return digest.hexdigest()


def validated_context(result):
    if result.get("missingMandatoryIds"):
        raise ValueError("Missing required context: " + ", ".join(result["missingMandatoryIds"]))
    return result


def compile_task(db, root, args, model_dir, readonly):
    start = time.perf_counter()
    live = live_context(read_state(root), args.get("scope"))
    model = None
    if model_dir:
        import context_vectors as vectors
        model = vectors.model_key(model_dir)
    manifest = [tuple(row) for row in db.execute("SELECT path,hash FROM documents ORDER BY path")]
    implementation = compiler_identity()
    key = hashlib.sha256(json.dumps([implementation, args, live, manifest, model], sort_keys=True).encode()).hexdigest()
    cached = db.execute("SELECT value FROM retrieval_cache WHERE key=?", (key,)).fetchone()
    if cached:
        try:
            result = json.loads(cached[0])
            if not isinstance(result, dict) or not {"mandatoryIds", "passages", "ranking", "estimatedTokens"} <= result.keys():
                cached = None
        except (ValueError, TypeError):
            cached = None
    if not cached:
        ranked = vectors.search_vectors(db, args["task"], model_dir) if model else []
        result = compiler.compile_context(db, args["task"], args["role"], args.get("budget"),
                                          args.get("operation", ""), vector_ids=ranked, live=live)
        result["ranking"] = "hybrid" if ranked else "fts5"
    validated_context(result)
    result["cacheHit"] = bool(cached)
    metric = {"estimatedTokens": result["estimatedTokens"], "cacheHit": bool(cached),
              "latencyMs": round((time.perf_counter() - start) * 1000, 3),
              "mandatoryCount": len(result["mandatoryIds"]), "ranking": result["ranking"]}
    if not readonly:
        with db:
            if not cached and (not model or result["ranking"] == "hybrid"):
                db.execute("INSERT OR REPLACE INTO retrieval_cache(key,value) VALUES (?,?)", (key, json.dumps(result)))
                db.execute("DELETE FROM retrieval_cache WHERE rowid NOT IN "
                           "(SELECT rowid FROM retrieval_cache ORDER BY rowid DESC LIMIT 64)")
            db.execute("INSERT INTO metrics(data) VALUES (?)", (json.dumps(metric),))
            db.execute("DELETE FROM metrics WHERE rowid NOT IN (SELECT rowid FROM metrics ORDER BY rowid DESC LIMIT 500)")
    return result


def query(root, name, args, *, readonly=True, model_dir=None):
    if name == "get_changes_since":
        return coordination.operate(read_state(root), SimpleNamespace(operation="resume", slice=args["checkpoint"]))
    if name == "get_evidence":
        return evidence(read_state(root), args["scope"])
    if not (state_directory(root) / "context.db").exists() and name == "get_index_health":
        return {"status": "missing", "next": "context sync"}
    with closing(store.connect(root, readonly=readonly)) as db:
        paths = indexed(db)
        changed = sorted(set(store.stale(db, root)) | (set(defaults(root)) - set(paths)))
        if name == "get_index_health":
            return {"status": "stale" if changed else ("ready" if paths else "empty"),
                    "changed": changed, "documents": len(paths),
                    "chunks": db.execute("SELECT count(*) FROM chunks").fetchone()[0]}
        if changed or not paths:
            if readonly:
                raise ValueError("Run context sync or read the governing Markdown directly.")
            refresh(db, root, model_dir=model_dir)
        if name in ("get_context", "get_rules") and not any(name in indexed(db) for name in KERNEL):
            raise ValueError("Missing project kernel. Read governing Markdown directly.")
        if name == "get_rules":
            return validated_context(compiler.rules(db, args["role"], args["operation"]))
        if name == "get_skill":
            return compiler.skill(db, args["skill_id"])
        if name == "get_dependencies":
            return compiler.dependencies(db, args["id"])
        if name == "search_knowledge":
            query_text = args["query"]
            return [dict(db.execute(
                "SELECT d.path,d.hash AS revision,c.start_line,c.end_line,c.text "
                "FROM chunks c JOIN documents d ON c.document_id=d.id WHERE c.id=?", (key,)).fetchone())
                    for key in store.search(db, query_text, limit=8)]
        return compile_task(db, root, args, model_dir, readonly)


def run(root, argv):
    parser = argparse.ArgumentParser(prog="kit context")
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("sync", "migrate", "metrics"):
        command = commands.add_parser(action)
        if action == "sync":
            command.add_argument("paths", nargs="*", help="complete additional approved Markdown list")
            command.add_argument("--defaults-only", action="store_true")
        if action != "metrics":
            command.add_argument("--model-dir", type=Path)
    for name, (description, fields) in TOOLS.items():
        command = commands.add_parser(name.replace("_", "-"), help=description)
        for field, spec in fields.items():
            command.add_argument("--" + field.replace("_", "-"), required=field not in OPTIONAL.get(name, ()),
                                 type=int if field == "budget" else str)
        if name == "get_context":
            command.add_argument("--model-dir", type=Path)
    args = vars(parser.parse_args(argv))
    action = args.pop("action")
    model = args.pop("model_dir", None) or os.environ.get("SLICEHELM_MODEL_DIR")
    if action == "get-context" and args["budget"] is not None and not 1 <= args["budget"] <= 64000:
        parser.error("Budget must be between 1 and 64000.")
    if action in ("sync", "migrate", "metrics"):
        with closing(store.connect(root, readonly=action == "metrics")) as db:
            if action == "metrics":
                result = [json.loads(row[0]) for row in db.execute("SELECT data FROM metrics ORDER BY rowid DESC")]
            elif action == "migrate":
                import knowledge
                selected = [p for p in knowledge.read_index(state_directory(root)) if p.lower().endswith(".md")]
                result = refresh(db, root, selected, model)
            else:
                if args["defaults_only"] and args["paths"]:
                    parser.error("Do not combine --defaults-only and paths.")
                result = refresh(db, root, [] if args["defaults_only"] else args["paths"] or None, model)
    else:
        result = query(root, action.replace("-", "_"), {k:v for k,v in args.items() if v is not None},
                       readonly=False, model_dir=model)
    print(json.dumps(result, ensure_ascii=True))
    return 0
