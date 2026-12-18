"""Bounded project knowledge and optional Microsoft GraphRAG commands."""

import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path

from storage import prepare_state_directory, state_directory

MAX_FILES = 128
MAX_BYTES = 128 * 1024
MAX_QUERY = 500
TEXT_TYPES = {".md", ".txt", ".rst", ".py", ".js", ".ts", ".tsx", ".cs",
              ".go", ".java", ".rb", ".rs", ".sql", ".html", ".css"}
BLOCKED = {"node_modules", "vendor", "dist", "build", "builds", "qa",
           "qa-results", "qa-reports", "qa-artifacts", "build-output",
           "testresults", "test-results", "coverage", "bin", "obj", "__pycache__",
           "secrets", "credentials", "private", "log", "logs", "cache", "caches",
           "temp", "tmp", "dependencies", "deps", "venv", "target", "out",
           "test-output", "qa-output", "qa-logs", "artifacts"}
BLOCKED_SUFFIXES = {".log", ".tmp", ".temp", ".cache", ".bak", ".swp", ".pyc"}
SENSITIVE = {"secret", "credential", "password", "token", "private-key"}


def root_path(root):
    return Path(root).resolve(strict=True)


def checked_path(base, relative):
    path = Path(relative)
    if path.is_absolute() or path.anchor or ".." in path.parts or not path.parts:
        raise ValueError("A project-relative path is required.")
    current = base
    for component in path.parts:
        current /= component
        try:
            info = current.lstat()
        except FileNotFoundError:
            continue
        if (stat.S_ISLNK(info.st_mode)
                or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                or current.resolve() != current):
            raise ValueError("Linked paths are excluded.")
    return current


def source_path(base, relative):
    path = checked_path(base, relative)
    parts = path.relative_to(base).parts
    if (any(part.startswith(".") or part.casefold() in BLOCKED for part in parts)
            or path.name.startswith("~")
            or any(ext.casefold() in BLOCKED_SUFFIXES for ext in path.suffixes)
            or any(word in path.stem.casefold() for word in SENSITIVE)
            or path.suffix.casefold() not in TEXT_TYPES):
        raise ValueError("Path is outside the supported source scope.")
    if not path.is_file():
        raise ValueError("An existing regular source file is required.")
    return path


def source(base, relative):
    path = source_path(base, relative)
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES or b"\0" in data:
        raise ValueError("Source exceeds the text file limits.")
    return path.relative_to(base).as_posix(), data.decode("utf-8-sig")


def fingerprint(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_json(base, relative, default):
    path = checked_path(base, relative)
    if not path.exists():
        return default
    if not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError("State files must be private regular files.")
    return json.loads(path.read_text(encoding="utf-8"))


def atomic_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(data, stream, ensure_ascii=False)
            stream.close()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def lines_with_headings(text):
    heading = None
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("#") and line.lstrip("#").startswith(" "):
            heading = line.lstrip("# ").strip()[:200]
        yield number, line, heading


def build_index(root, paths, *, refresh=False):
    base = root_path(root)
    if not 1 <= len(paths) <= MAX_FILES:
        raise ValueError(f"Supply between 1 and {MAX_FILES} approved files.")
    state = prepare_state_directory(base)
    old = read_json(state, "knowledge.json", {})
    current = {}
    reused = 0
    for candidate in paths:
        checked = source_path(base, candidate)
        relative = checked.relative_to(base).as_posix()
        info = checked.stat()
        stamp = [info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_ino]
        entry = old.get(relative, {})
        if not refresh and entry.get("stamp") == stamp and "text" in entry and "digest" in entry:
            current[relative] = entry
            reused += 1
            continue
        path, contents = source(base, candidate)
        current[path] = {"digest": fingerprint(contents), "text": contents, "stamp": stamp}
    atomic_json(checked_path(state, "knowledge.json"), current)
    return {"indexed": len(current), "reused": reused, "removed": len(old.keys() - current.keys())}


def check_query(query):
    if not isinstance(query, str) or not 1 <= len(query) <= MAX_QUERY or not query.strip():
        raise ValueError(f"Supply a nonempty query of at most {MAX_QUERY} characters.")


def ranked_matches(entries, query):
    literal = query.casefold()
    for path, entry in sorted(entries.items()):
        for number, line, heading in lines_with_headings(entry["text"]):
            start = line.casefold().find(literal)
            if start >= 0:
                excerpt_start = max(0, start - 60)
                yield {"path": path, "line": number, "heading": heading,
                       "text": line[excerpt_start:excerpt_start + MAX_QUERY + 120]}


def fresh_entries(base, entries):
    for path, entry in entries.items():
        try:
            _, contents = source(base, path)
        except (OSError, ValueError):
            continue
        if "text" in entry and entry["digest"] == fingerprint(contents):
            yield path, entry


def search(root, query, limit=5):
    """Return literal source excerpts from current, explicitly indexed files."""
    check_query(query)
    if type(limit) is not int or not 1 <= limit <= 20:
        raise ValueError("Limit must be between 1 and 20.")
    base = root_path(root)
    entries = read_json(state_directory(base), "knowledge.json", {})
    results = []
    for path in sorted(entries):
        entry = entries[path]
        if query.casefold() not in entry.get("text", "").casefold():
            continue
        for match in ranked_matches(dict(fresh_entries(base, {path: entry})), query):
            results.append(match)
            if len(results) == limit:
                return results
    return results


def index_status(root):
    base = root_path(root)
    entries = read_json(state_directory(base), "knowledge.json", {})
    return {"indexed": len(entries),
            "stale": sorted(entries.keys() - dict(fresh_entries(base, entries)).keys())}


def impact(root, paths):
    base = root_path(root)
    if not 1 <= len(paths) <= MAX_FILES:
        raise ValueError(f"Supply between 1 and {MAX_FILES} changed paths.")
    result = {}
    for candidate in paths:
        path = checked_path(base, candidate)
        relative = path.relative_to(base).as_posix()
        references = search(base, path.name, limit=5)
        result[relative] = {
            "references": [match for match in references if match["path"] != relative],
            "checks": ["Run focused checks for the changed file and verify referenced behavior."],
        }
    return result


def graph_prepare(root, paths):
    base = root_path(root)
    if not 1 <= len(paths) <= MAX_FILES:
        raise ValueError(f"Supply between 1 and {MAX_FILES} reviewed files.")
    workspace = checked_path(prepare_state_directory(base), "graph")
    docs = {}
    for candidate in paths:
        path, contents = source(base, candidate)
        docs[path] = contents
    workspace.parent.mkdir(parents=True, exist_ok=True)
    workspace.mkdir()
    try:
        inputs = workspace / "input"
        inputs.mkdir()
        manifest = {}
        for number, (path, contents) in enumerate(sorted(docs.items()), 1):
            name = f"source-{number:03}.txt"
            (inputs / name).write_bytes((f"Source: {path}\n\n" + contents).encode("utf-8"))
            manifest[path] = {"file": name, "digest": fingerprint(contents)}
        atomic_json(workspace / "sources.json", manifest)
    except Exception:
        shutil.rmtree(workspace)
        raise
    return {"workspace": ".delivery-kit/graph", "sources": manifest}


def graph_archive(root):
    base = root_path(root)
    workspace = checked_path(prepare_state_directory(base), "graph")
    if not workspace.is_dir():
        raise ValueError("There is no prepared GraphRAG workspace to archive.")
    archive = Path(tempfile.mkdtemp(prefix="graph-archive-", dir=workspace.parent))
    workspace.rename(archive / "graph")
    return {"archive": (archive / "graph").relative_to(base).as_posix()}


def verify_graph_inputs(base, workspace):
    manifest = read_json(workspace, "sources.json", {})
    if not 1 <= len(manifest) <= MAX_FILES:
        raise ValueError("Prepare a reviewed GraphRAG corpus first.")
    inputs = checked_path(workspace, "input")
    if {path.name for path in inputs.iterdir()} != {item["file"] for item in manifest.values()}:
        raise ValueError("GraphRAG input scope changed. Prepare a new reviewed workspace.")
    for relative, item in manifest.items():
        file = checked_path(inputs, item["file"])
        _, text = source(base, relative)
        with file.open("rb") as stream:
            copied = stream.read(MAX_BYTES + 8192)
        if fingerprint(text) != item["digest"] or copied != (
            f"Source: {relative}\n\n" + text
        ).encode("utf-8"):
            raise ValueError("GraphRAG corpus is stale. Prepare a new reviewed workspace.")
    return manifest


def digest_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(128 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def graph_configuration(workspace):
    paths = [checked_path(workspace, name) for name in ("settings.yaml", "settings.yml", "settings.json")]
    configs = [path for path in paths if path.is_file()]
    if len(configs) != 1:
        raise ValueError("Initialize and review exactly one GraphRAG settings file.")
    return {configs[0].name: digest_file(configs[0])}


def graph_outputs(workspace):
    output = checked_path(workspace, "output")
    if not output.is_dir():
        return {}
    hashes = {}
    for directory, subdirs, files in os.walk(output):
        for entry in sorted(subdirs + files):
            path = Path(directory) / entry
            relative = path.relative_to(workspace).as_posix()
            checked_path(workspace, relative)
            if path.is_file():
                hashes[relative] = digest_file(path)
    return hashes


def graph_invoke(root, executable, operation, query=None, method="local"):
    if operation not in {"index", "query"} or method not in {"local", "global"}:
        raise ValueError("Unsupported GraphRAG operation or query method.")
    base = root_path(root)
    workspace = checked_path(prepare_state_directory(base), "graph")
    manifest = verify_graph_inputs(base, workspace)
    config = graph_configuration(workspace)
    receipt_path = checked_path(workspace, "indexed.json")
    command = Path(executable)
    if (not command.is_absolute() or not command.is_file()
            or command.name.casefold() not in {"graphrag", "graphrag.exe"}):
        raise ValueError("Supply the absolute GraphRAG executable path.")
    args = [str(command), operation, "--root", str(workspace)]
    if operation == "query":
        check_query(query)
        receipt = {"sources": manifest, "config": config, "outputs": graph_outputs(workspace)}
        if not receipt["outputs"] or read_json(workspace, "indexed.json", {}) != receipt:
            raise ValueError("GraphRAG index is missing or stale. Review and explicitly index again.")
        args.extend(["--method", method, "--", query])
    else:
        receipt_path.unlink(missing_ok=True)
    subprocess.run(args, cwd=workspace, check=True, shell=False, timeout=1800)
    if operation == "index":
        outputs = graph_outputs(workspace)
        if (not outputs or verify_graph_inputs(base, workspace) != manifest
                or graph_configuration(workspace) != config):
            raise ValueError("GraphRAG indexing did not produce verifiable output.")
        atomic_json(receipt_path, {"sources": manifest, "config": config, "outputs": outputs})


def run(root, args):
    parser = argparse.ArgumentParser(prog="kit.py knowledge")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("index", "impact", "graph-prepare"):
        command = commands.add_parser(name)
        command.add_argument("paths", nargs="+")
        if name == "index":
            command.add_argument("--refresh", action="store_true", help="ignore cached file metadata")
    commands.add_parser("status")
    commands.add_parser("graph-archive").add_argument("--confirm", action="store_true", required=True)
    search_parser = commands.add_parser("search")
    search_parser.add_argument("query")
    search_parser.add_argument("--limit", type=int, default=5)
    for name in ("graph-index", "graph-query"):
        graph = commands.add_parser(name)
        graph.add_argument("--executable", required=True)
        graph.add_argument("--approve-provider", action="store_true", required=True)
        if name == "graph-query":
            graph.add_argument("--method", choices=("local", "global"), default="local")
            graph.add_argument("query")
    options = parser.parse_args(args)
    if options.command in {"graph-index", "graph-query"}:
        graph_invoke(root, options.executable, options.command.removeprefix("graph-"),
                     getattr(options, "query", None), getattr(options, "method", "local"))
        return 0
    if options.command == "index":
        result = build_index(root, options.paths, refresh=options.refresh)
    elif options.command == "impact":
        result = impact(root, options.paths)
    elif options.command == "status":
        result = index_status(root)
    elif options.command == "graph-prepare":
        result = graph_prepare(root, options.paths)
    elif options.command == "graph-archive":
        result = graph_archive(root)
    else:
        result = search(root, options.query, options.limit)
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0
