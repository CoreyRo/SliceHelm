"""Adopt an explicitly reviewed local knowledge snapshot as non-authoritative text."""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import stat
from contextlib import closing
from pathlib import Path

import context
import context_store
import knowledge
import preferences
from storage import prepare_state_directory

MAX_SOURCE = 32 * 1024 * 1024
MAX_RECORDS = 10000
TABLES = ("decisions", "documents", "records", "text_units")
FIELDS = ("id", "title", "name", "text", "content", "body", "decision", "rationale", "description")
BODY = set(FIELDS[3:])
FIELDS += ("path", "hash", "superseded", "replacement", "superseded_by")
SECRET = re.compile(
    r"(?i)(?:-----BEGIN [^-]*PRIVATE KEY|(?:password|passwd|secret|api[-_ ]?key|token|authorization)"
    r"""["']?\s*[:=]\s*\S|bearer\s+\S+|(?:gh[pousr]_|github_pat_|sk-|AKIA)[\w-]{12,}|://[^/\s:]+:[^/\s]+@)"""
)


HARNESS = ".coordination/state/harness.sqlite3"
RAG_ROOTS = {".rag", ".graphrag", "rag", "graphrag"}
TEXT = {".txt", ".md", ".rst", ".json", ".jsonl"}
DATABASE = {".db", ".sqlite", ".sqlite3"}
ADMIN_FIELDS = {"role", "user_id", "session_id", "permissions", "email", "chat_id", "account_id"}
ADMIN = re.compile(
    r"(?i)(?:^|[./_ -])(?:admin|agents?|auth|chats?|config|credentials?|employees?|logs?|"
    r"members?|permissions?|preferences|registry|roster|sessions?|settings|state|users?|workers?)(?:$|[./_ -])"
)


def check_sidecars(path):
    for suffix in ("-wal", "-shm", "-journal"):
        if os.path.lexists(str(path) + suffix):
            raise ValueError("Use a closed, checkpointed SQLite export without sidecars.")


def columns(db, table):
    row = db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()
    if not row or not re.match(r"CREATE\s+TABLE\b", row[0] or "", re.I):
        return set()
    return {row[1] for row in db.execute(f'PRAGMA table_xinfo("{table}")') if row[6] == 0}


def chunk_rows(db, docs, chunks):
    if not {"id", "path"} <= docs or not {"document_id", "text", "start_line"} <= chunks or BODY & docs:
        raise ValueError("Ambiguous document/chunk schema. Export reviewed text instead.")
    paths = {}
    seen = set()
    for ident, path in db.execute('SELECT id, path FROM documents'):
        if (len(paths) >= MAX_RECORDS or type(ident) not in (int, str) or ident in paths
                or not isinstance(path, str) or not path or path.casefold() in seen):
            raise ValueError("Missing or duplicate document identity.")
        paths[ident] = path
        seen.add(path.casefold())
    last = {}
    for ident, start, text in db.execute(
        "SELECT document_id, start_line, text FROM chunks ORDER BY document_id, start_line"
    ):
        if ident not in paths or type(start) is not int or start < 1 or start <= last.get(ident, 0):
            raise ValueError("Missing document or ambiguous chunk position.")
        last[ident] = start
        yield "chunks", {"id": f"{ident}:{start}", "path": paths[ident], "text": text}
    if paths.keys() != last.keys():
        raise ValueError("Incomplete document/chunk store.")


def sql_rows(path, direct=False):
    check_sidecars(path)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA query_only=ON")
        if hasattr(db, "setlimit"):
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_SOURCE)
        steps = iter(range(10000))
        db.set_progress_handler(lambda: next(steps, None) is None, 1000)
        schema = {name: columns(db, name) for name in (*TABLES, "chunks")}
        if direct and any(schema[key] & ADMIN_FIELDS for key in ("documents", "chunks", "decisions", "text_units")):
            raise ValueError("Mixed administrative schema. Supply a reviewed knowledge export.")
        if schema["chunks"]:
            yield from chunk_rows(db, schema["documents"], schema["chunks"])
        for table in TABLES:
            # Generic records from a mixed-purpose harness may include chats or user data.
            if direct and table == "records":
                continue
            fields = [field for field in FIELDS if field in schema[table]]
            if not BODY.intersection(fields):
                continue
            projection = ",".join(f'"{field}"' for field in fields)
            for values in db.execute(f'SELECT {projection} FROM "{table}"'):
                yield table, dict(zip(fields, values))
    check_sidecars(path)


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON keys.")
    return obj


def json_lines(data):
    for line in data.decode("utf-8-sig").splitlines():
        if line.strip():
            try:
                yield "text_units", json.loads(line, object_pairs_hook=unique_keys)
            except (ValueError, RecursionError):
                raise ValueError("Invalid JSON Lines knowledge record.") from None


def json_rows(data):
    try:
        obj = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_keys)
    except (ValueError, RecursionError):
        raise ValueError("Invalid JSON knowledge export.") from None
    if isinstance(obj, list):
        obj = {"records": obj}
    if not isinstance(obj, dict):
        raise ValueError("Expected a knowledge record list.")
    for key in TABLES:
        records = obj.get(key, [])
        if not isinstance(records, list):
            raise ValueError("Expected a knowledge record list.")
        for record in records:
            yield key, record


def format_rows(rows, limit):
    parts = []
    seen = set()
    total = 0
    for number, (kind, record) in enumerate(rows, 1):
        if number > MAX_RECORDS or not isinstance(record, dict):
            raise ValueError("Unsupported record or too many records.")
        if not any(isinstance(record.get(k), str) and record[k].strip() for k in BODY):
            raise ValueError("Each knowledge record needs text.")
        if "id" in record:
            if type(record["id"]) not in {int, str} or not str(record["id"]).strip():
                raise ValueError("Expected a nonempty record identity.")
            identity = kind, str(record["id"])
            if identity in seen:
                raise ValueError("Duplicate record identity.")
            seen.add(identity)
        if "path" in record:
            validate_origin(record["path"])
        if ADMIN_FIELDS.intersection(key.casefold() for key in record):
            raise ValueError("Mixed administrative record. Export knowledge only.")
        lines = [f"# {kind} {number}"]
        for key in FIELDS:
            value = record.get(key)
            if value is None:
                continue
            numeric = key in {"id", "superseded", "replacement", "superseded_by"}
            if not isinstance(value, str) and not (numeric and type(value) in {int, bool}):
                raise ValueError("Unsupported knowledge field type.")
            lines.append(f"{key}: {value}")
        block = "\n".join(lines)
        total += len(block.encode()) + 2
        if total > limit:
            raise ValueError("Split the export or review the index budget.")
        parts.append(block)
    return "\n\n".join(parts), len(parts)


def validate_origin(name):
    if not isinstance(name, str) or not name or any(ord(ch) < 32 for ch in name):
        raise ValueError("Expected a safe source name.")
    normalized = name.replace("\\", "/")
    relative = Path(normalized)
    if (not relative.name or relative.anchor or ":" in normalized or ".." in relative.parts
            or SECRET.search(normalized) or ADMIN.search(normalized)
            or knowledge.source_exclusion(relative.with_name(relative.name + ".txt"))):
        raise ValueError("Use an approved local source outside administrative or reserved paths.")


def validate_source(relative):
    name = relative.as_posix()
    if name == HARNESS:
        return True
    if relative.parts[0] in RAG_ROOTS:
        # Only known data locations get the exception for a hidden project directory.
        inner = relative.parts[1:]
        if not inner or len(inner) > 2 or (len(inner) == 2 and inner[0] not in {"input", "documents", "output"}):
            raise ValueError("Select a RAG input directory or supported data file.")
        if inner[0] == "output" and relative.stem not in {"text_units", "documents"}:
            raise ValueError("Only reviewed text units or documents are supported in output.")
        validate_origin("/".join(inner))
        return True
    validate_origin(name)
    return False


def read_file(base, path, limit):
    relative = path.relative_to(base)
    direct = validate_source(relative)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > MAX_SOURCE:
        raise ValueError("Use a bounded, private regular export.")
    suffix = path.suffix.casefold()
    if suffix not in TEXT | DATABASE:
        raise ValueError("Use UTF-8 Markdown, plain text, reStructuredText, JSON, JSONL or SQLite.")
    digest = knowledge.digest_file(path)
    if suffix in DATABASE:
        try:
            body, count = format_rows(sql_rows(path, direct), limit)
        except sqlite3.Error:
            raise ValueError("Unsupported or invalid SQLite export.") from None
    elif suffix in {".json", ".jsonl"}:
        rows = json_lines if suffix == ".jsonl" else json_rows
        body, count = format_rows(rows(path.read_bytes()), limit)
    else:
        body, count = path.read_text(encoding="utf-8-sig"), 1
    if digest != knowledge.digest_file(knowledge.checked_path(base, relative)):
        raise ValueError("Export changed during inspection.")
    name = relative.as_posix()
    if not body.strip() or "\0" in body or SECRET.search(body):
        raise ValueError("Empty, incompatible or potentially sensitive export. Review a sanitized copy.")
    content = f"Historical reference only. Source: {name}\nSHA256: {digest}\n\n{body}\n".encode()
    return {"source": name, "sha256": digest, "records": count}, content


def rag_members(base, path, limits):
    relative = path.relative_to(base)
    if len(relative.parts) != 2 or relative.parts[0] not in RAG_ROOTS or relative.name not in {"input", "documents"}:
        raise ValueError("Choose a reviewed RAG input or documents directory.")
    members = []
    total = 0
    with os.scandir(path) as entries:
        for item in entries:
            candidate = knowledge.checked_path(base, relative / item.name)
            info = candidate.lstat()
            total += info.st_size
            if (len(members) >= min(128, limits["files"]) or total > min(MAX_SOURCE, limits["total"])
                    or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or candidate.suffix.casefold() not in TEXT):
                raise ValueError("Expected a bounded, flat RAG folder containing only reviewed text inputs.")
            validate_source(candidate.relative_to(base))
            members.append(candidate)
    if not members or len({item.name.casefold() for item in members}) != len(members):
        raise ValueError("Empty or ambiguous RAG input directory.")
    return sorted(members)


def plan(root, source):
    base = knowledge.root_path(root)
    path = knowledge.checked_path(base, source)
    relative = path.relative_to(base)
    name = relative.as_posix()
    limits = knowledge.index_limits(base)
    limit = limits["bytes"]
    if path.is_dir():
        members = rag_members(base, path, limits)
        sources = []
        payload = bytearray()
        count = 0
        for member in members:
            details, data = read_file(base, member, limit)
            sources.append(details)
            count += details["records"]
            payload.extend(data + b"\n")
            if count > MAX_RECORDS or len(payload) > limit:
                raise ValueError("Split the corpus or review the index budget.")
        if members != rag_members(base, path, limits) or any(
            knowledge.digest_file(member) != item["sha256"] for member, item in zip(members, sources)
        ):
            raise ValueError("RAG inputs changed during inspection.")
        content = bytes(payload)
        digest = knowledge.fingerprint(json.dumps(sources, sort_keys=True))
        details = {"sources": sources, "format": "rag-directory"}
    else:
        item, content = read_file(base, path, limit)
        count, digest = item["records"], item["sha256"]
        details = {"format": path.suffix.casefold().lstrip(".")}
    if len(content) > limit:
        raise ValueError("Split the export or review the index budget.")
    token = hashlib.sha256(str(base).encode() + b"\0" + content).hexdigest()
    target = f".delivery-kit/adopted/{knowledge.fingerprint(name)}.txt"
    dest = knowledge.checked_path(base, target)
    if dest.exists() and (not dest.is_file() or dest.stat().st_nlink != 1
                          or dest.stat().st_size != len(content) or dest.read_bytes() != content):
        raise ValueError("Existing adoption differs. Preserve it and reconcile the source before replacing it.")
    return {**details, "source": name, "sha256": digest, "records": count, "bytes": len(content),
            "target": target, "approval": token, "existing": dest.exists()}, content


def adopt(root, source, approval):
    root = knowledge.root_path(root)
    report, content = plan(root, source)
    if approval != report["approval"]:
        raise ValueError("Approval does not match this project and snapshot. Preview again.")
    prepare_state_directory(root)
    dest = knowledge.checked_path(root, report["target"])
    dest.parent.mkdir(exist_ok=True)
    created = False
    try:
        if not report["existing"]:
            with dest.open("xb") as stream:
                created = True
                stream.write(content)
        with closing(context_store.connect(root)) as db:
            paths = context.indexed(db)
            if report["existing"] and report["target"] in paths and not context_store.stale(db, root):
                return {**report, "changed": False}
            selected = list(dict.fromkeys([*context.defaults(root), *paths, report["target"]]))
            if any(not (root / name).is_file() for name in selected):
                raise ValueError("Resolve missing reviewed sources before adoption.")
            result = context_store.sync(db, root, selected)
        return {**report, "changed": True, "index": result}
    except (Exception, KeyboardInterrupt):
        if created:
            dest.unlink(missing_ok=True)
        raise


def run(root, argv):
    if not {"knowledge", "context"} <= preferences.enabled_features(root):
        raise ValueError("Knowledge adoption requires knowledge and context.")
    parser = argparse.ArgumentParser(prog="kit.py migrate", allow_abbrev=False)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("preview").add_argument("source")
    apply = commands.add_parser("apply", allow_abbrev=False)
    apply.add_argument("source")
    apply.add_argument("--approve", required=True)
    args = parser.parse_args(argv)
    result = plan(root, args.source)[0] if args.action == "preview" else adopt(root, args.source, args.approve)
    print(json.dumps(result, indent=2))
    return 0
