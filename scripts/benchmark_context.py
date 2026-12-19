"""Benchmark local retrieval against a deterministic routed Markdown fixture."""
import argparse
import json
import math
import statistics
import sys
import tempfile
import time
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/software-delivery-kit/runtime"))


@dataclass(frozen=True)
class Task:
    name: str
    role: str
    operation: str
    query: str
    required: tuple
    relevant: tuple


# These judgments are authored independently of retrieval and held fixed across modes.
TASKS = (
    Task("feedback", "pm", "feedback", "Record duplicate caption feedback and preserve the screenshot.",
         ("owner-authority", "pm-readback"), ("feedback-intake",)),
    Task("review", "qa", "review", "Review a failed export and route the verification evidence.",
         ("owner-authority", "qa-evidence"), ("verification",)),
    Task("interruption", "coordinator", "resume", "Resume paused work after an interruption and locate the checkpoint.",
         ("owner-authority",), ("recovery",)),
    Task("paraphrase", "qa", "review", "A colleague already checked the download. Which earlier proof can I rely on?",
         ("owner-authority", "qa-evidence"), ("verification",)),
)
RULES = {
    "owner-authority": ("", "Preserve the owner's explicitly authorized scope."),
    "pm-readback": ("pm", "PM must verify tracker readback before issuing a receipt."),
    "qa-evidence": ("qa", "QA must preserve matching verification evidence."),
}
SKILLS = {
    "feedback-intake": ("Feedback intake", "Link duplicate caption feedback to the existing item. "
                        "Keep the screenshot and earlier acceptance criteria when applying a correction."),
    "verification": ("Verification evidence", "For a failed export, send the defect to the responsible department. "
                     "Reuse earlier verification evidence when the same inputs and acceptance criteria still apply."),
    "recovery": ("Interruption recovery", "Compare the checkpoint with actual branches and active workers. "
                 "Preserve explicit holds before resuming paused work."),
    "packaging": ("Packaging", "Check package contents against the approved manifest. "
                  "Verify installation into a fresh directory and preserve existing project preferences."),
}
RETIRED = "OBSOLETE_FIXTURE_INSTRUCTION"


def document_path(identifier):
    return f"docs/{identifier}.md"


def fixture(root):
    docs = root / "docs"
    docs.mkdir()
    sources = {}
    for identifier, (role, text) in RULES.items():
        selectors = f"roles: [{role}]\n" if role else ""
        sources[identifier] = (f"---\nid: {identifier}\ntype: rule\nmandatory: true\n{selectors}---\n"
                               f"# {identifier}\n\n{text}\n")
    for identifier, (title, text) in SKILLS.items():
        sources[identifier] = f"---\nid: {identifier}\ntype: skill\n---\n# {title}\n\n{text}\n"
    for identifier, text in sources.items():
        (root / document_path(identifier)).write_text(text, encoding="utf-8")
    return [document_path(identifier) for identifier in sources]


def text_harness(root, task):
    # The baseline reads the standing rules file set plus the routed task procedure.
    return [{"path": document_path(name), "text": (root / document_path(name)).read_text(encoding="utf-8")}
            for name in (*RULES, *task.relevant)]


def token_estimate(text):
    return math.ceil(len(text) / 4)


def score(task, passages, seen, latency):
    expected = {document_path(name) for name in (*task.required, *task.relevant)}
    paths = {row["path"] for row in passages}
    missing = [name for name in task.required if not any(
        row["path"] == document_path(name) and RULES[name][1] in row["text"] for row in passages
    )]
    # Compare each task against previously supplied nonempty lines in this mode.
    tokens = repeated = 0
    new_lines = set()
    for row in passages:
        for line in row["text"].splitlines():
            line = line.strip()
            if line:
                size = token_estimate(line)
                tokens += size
                if line in seen:
                    repeated += size
                new_lines.add(line)
    seen.update(new_lines)
    return {"task": task.name, "role": task.role, "latencyMs": round(latency * 1000, 3),
            "estimatedTextTokens": tokens, "repeatedEstimatedTokens": repeated,
            "mandatoryExpected": len(task.required), "mandatoryMissing": missing,
            "relevantFound": len(expected & paths), "relevantExpected": len(expected),
            "unexpectedPaths": sorted(paths - expected), "retrievedPaths": sorted(paths),
            "stalePassages": sum(RETIRED in row["text"] for row in passages)}


def summarize(rows):
    tokens = sum(row["estimatedTextTokens"] for row in rows)
    mandatory = sum(row["mandatoryExpected"] for row in rows)
    misses = sum(len(row["mandatoryMissing"]) for row in rows)
    hits = sum(row["relevantFound"] for row in rows)
    expected = sum(row["relevantExpected"] for row in rows)
    return {"estimatedTextTokens": tokens,
            "repeatedContextPercent": round(100 * sum(row["repeatedEstimatedTokens"] for row in rows) / max(tokens, 1), 2),
            "mandatoryCoveragePercent": round(100 * (mandatory - misses) / mandatory, 2),
            "relevantDocumentRecallPercent": round(100 * hits / expected, 2),
            "unexpectedDocumentCount": sum(len(row["unexpectedPaths"]) for row in rows),
            "stalePassages": sum(row["stalePassages"] for row in rows),
            "medianLatencyMs": statistics.median(row["latencyMs"] for row in rows), "tasks": rows}


def benchmark(root, model_dir=None, encode=None):
    import context_compiler
    import context_store

    paths = fixture(root)
    with closing(context_store.connect(root)) as db:
        changed = document_path("verification")
        file = root / changed
        current = file.read_text(encoding="utf-8")
        file.write_text(current.replace(SKILLS["verification"][1], RETIRED), encoding="utf-8")
        context_store.sync(db, root, paths)
        file.write_text(current, encoding="utf-8")
        context_store.sync(db, root, paths)
        modes = ["text", "keyword"]
        if model_dir is not None:
            import context_vectors
            if not context_vectors.sync_vectors(db, model_dir):
                raise ValueError("Hybrid benchmark requires a working local model and sqlite-vec. No embeddings were created.")
            modes.append("hybrid")
        results = {}
        for mode in modes:
            rows = []
            seen = set()
            for task in TASKS:
                start = time.perf_counter()
                if mode == "text":
                    passages = text_harness(root, task)
                else:
                    vectors = context_vectors.search_vectors(db, task.query, model_dir) if mode == "hybrid" else ()
                    if mode == "hybrid" and not vectors:
                        raise ValueError(f"No vector candidates for {task.name}. Hybrid comparison is unavailable.")
                    compiled = context_compiler.compile_context(db, task.query, task.role, operation=task.operation,
                                                                vector_ids=vectors)
                    passages = compiled["passages"]
                elapsed = time.perf_counter() - start
                row = score(task, passages, seen, elapsed)
                if encode:
                    row["passageTokens"] = len(encode("\n".join(p["text"] for p in passages)))
                if mode != "text":
                    row["compilerEstimatedTokens"] = compiled["estimatedTokens"]
                    row["compilerMandatoryIds"] = compiled["mandatoryIds"]
                    row["mandatoryMissing"] = sorted(set(row["mandatoryMissing"]) |
                                                     (set(task.required) - set(compiled["mandatoryIds"])))
                rows.append(row)
            results[mode] = summarize(rows)
            if encode:
                results[mode]["passageTokens"] = sum(row["passageTokens"] for row in rows)
    passed = all(mode["mandatoryCoveragePercent"] == 100 and mode["stalePassages"] == 0 for mode in results.values())
    return {"fixture": "Deterministic synthetic Markdown. Text baseline reads all standing rules and the routed procedure.",
            "estimator": "Sum of ceil(trimmed nonempty line characters / 4), supplied passage text only.",
            "metricsScope": "One sequential pass per mode with role-default budgets. Latency excludes indexing. "
                            "Unexpected paths are outside the fixture judgments. Repetition compares earlier tasks in each mode.",
            "cacheHitRate": None, "cacheNote": "Direct compiler calls bypass the persistent retrieval cache.",
            "taskCompletionQuality": None, "costPerCompletedTask": None,
            "outcomeNote": "No agent execution or billing.",
            "passed": passed, "modes": results}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, help="existing local model for the optional hybrid comparison")
    parser.add_argument("--tokens", action="store_true", help="count passage text using tiktoken o200k_base")
    options = parser.parse_args(argv)
    encode = None
    if options.tokens:
        import tiktoken
        encode = tiktoken.get_encoding("o200k_base").encode_ordinary
    try:
        with tempfile.TemporaryDirectory() as temporary:
            report = benchmark(Path(temporary), options.model_dir, encode)
    except ValueError as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
