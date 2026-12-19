"""Record and verify project-local test evidence."""

import argparse
import hashlib
import json
import os
import platform
import re
import stat
import subprocess
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from storage import locked_state, read_state
import policy


KINDS = ("focused", "integrated", "final", "playtest", "uat")
REPORT_LIMIT = 32 * 1024 * 1024
TAP_TOTALS = {"tests", "suites", "pass", "fail", "cancelled", "skipped", "todo"}
# LF and CRLF fingerprints for the report-compatible verifiers.
# Recheck compatibility when changing validation or the evidence format.
COMPATIBLE_VERIFIERS = {
    "2e82d034fd5212381331de3c9761dfd24b2e5e565cd0d8da7d5fe858a3ac3f0b",
    "55772455c9dd579b0c61040a8b96ff3db6fecf1cfd33b954ce47b77a48c281c1",
    "7601ce91bc8a9cfd8483c9c3667ac9cb163002ddd394b469464f4faa99d1a76f",
    "7f6da1958c61c6efb71b5b8e51b062f148ad01637e8b8658095afa4dd533dea7",
    "04c52e82ed2a16e7d6bc3957d6014a9f5b1deed919603c4070c1c3d4343b7721",
    "04da821950dda404c0e4ec8ef018f42c67b55508cacef67a092b775c11d52a41",

    "755b9ae37a7fa321002541f3488896a847d7bc42b1d0b1b2af61a5f605a03fc4",
    "4d54593bf886a9a406fbc32ad009fdb1d4d84f36274f8f10a297d488800f0535",
}


def parse_tap(text):
    """Validate completed Node TAP 13, including nested subtests and suites."""
    lines = text.splitlines()
    if not lines or lines[0] != "TAP version 13" or not text.endswith("\n"):
        raise ValueError("Expected a complete Node TAP 13 report.")
    totals = {}
    observed = Counter()
    # Each frame holds its direct result count and eventual plan.
    frames = [[0, None]]
    pending = None
    diagnostic = None
    completed_child = False
    for line in lines[1:]:
        if diagnostic is not None:
            prefix, result = diagnostic
            if line == prefix + "...":
                diagnostic = None
            elif not line.startswith(prefix):
                raise ValueError("Unterminated TAP diagnostics.")
            elif line.strip() == "type: 'suite'":
                if result != "pass":
                    raise ValueError("Unexpected TAP suite status.")
                observed["pass"] -= 1
                observed["suites"] += 1
                diagnostic = (prefix, "suite")
            continue
        if not line.strip():
            continue
        content = line.lstrip(" ")
        indent = len(line) - len(content)
        if pending is not None and indent == pending[0] * 4 + 2 and content == "---":
            diagnostic = (" " * indent, pending[1])
            pending = None
            continue
        pending = None
        if indent % 4 or indent > 128:
            raise ValueError("Invalid Node TAP indentation.")
        depth = indent // 4
        if content.startswith("# Subtest: "):
            if depth < len(frames) - 1 or frames[-1][1] is not None:
                raise ValueError("Unexpected TAP subtest.")
            if depth == len(frames):
                frames.append([0, None])
            if depth != len(frames) - 1:
                raise ValueError("Invalid TAP subtest nesting.")
            continue
        if depth != len(frames) - 1:
            raise ValueError("Missing TAP subtest plan.")
        count, plan = frames[-1]
        result = re.fullmatch(r"(ok|not ok) (\d+)(?: - (.*))?", content)
        if completed_child and not result:
            raise ValueError("Missing parent result for TAP subtest plan.")
        if result:
            completed_child = False
            if plan is not None or int(result[2]) != count + 1:
                raise ValueError("TAP results must be sequential and precede their plan.")
            if result[1] == "not ok":
                raise ValueError("TAP contains a failing test.")
            status = "pass"
            directive = re.search(r"\s+#\s*(SKIP|TODO)\b", result[3] or "", re.I)
            if directive:
                status = {"SKIP": "skipped", "TODO": "todo"}[directive[1].upper()]
            observed[status] += 1
            frames[-1][0] += 1
            pending = (depth, status)
            continue
        result_plan = re.fullmatch(r"1\.\.(\d+)", content)
        if result_plan:
            if plan is not None or int(result_plan[1]) != count:
                raise ValueError("TAP plan does not match its results.")
            frames[-1][1] = count
            if depth:
                frames.pop()
                completed_child = True
                if not count:
                    raise ValueError("Empty TAP subtest plan.")
            continue
        total = re.fullmatch(r"# (\w+) (\d+)", content)
        if depth == 0 and plan is not None and total and total[1] in TAP_TOTALS:
            if total[1] in totals:
                raise ValueError("Duplicate TAP footer field.")
            totals[total[1]] = int(total[2])
            continue
        if content.startswith("# ") and (
            plan is None or (depth == 0 and re.fullmatch(r"# duration_ms \d+(?:\.\d+)?", content))
        ):
            continue
        raise ValueError(f"Unexpected TAP report line at depth {depth}.")
    observed["tests"] = observed["pass"] + observed["skipped"] + observed["todo"]
    if (
        diagnostic is not None
        or completed_child
        or len(frames) != 1
        or frames[0][1] is None
        or set(totals) != TAP_TOTALS
        or any(totals[key] != observed[key] for key in TAP_TOTALS)
        or not observed["pass"]
    ):
        raise ValueError("TAP plan, results or footer are incomplete or inconsistent.")
    return {"tests": totals["tests"], "passed": totals["pass"], "skipped": totals["skipped"],
            "todo": totals["todo"]}


def parse_junit(text):
    """Validate JUnit testcases against supplied suite and report counts."""
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)", text, re.I):
        raise ValueError("JUnit DTDs and entities are unsupported.")
    try:
        report = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError("Invalid or truncated JUnit XML.") from exc

    def tally(suite, depth=0):
        if depth > 32 or suite.tag not in {"testsuites", "testsuite"}:
            raise ValueError("Unexpected JUnit suite structure.")
        totals = Counter()
        for child in suite:
            if child.tag == "testsuite":
                totals.update(tally(child, depth + 1))
            elif child.tag == "testcase" and suite.tag == "testsuite":
                if not child.get("name"):
                    raise ValueError("JUnit testcase requires a name.")
                if set(item.tag for item in child) - {"skipped", "system-out", "system-err", "properties"}:
                    raise ValueError("JUnit testcase failed or has an unsupported result.")
                skips = len(child.findall("skipped"))
                if skips > 1 or child.get("status") not in (None, "run", "notrun"):
                    raise ValueError("Unexpected JUnit testcase status.")
                if child.get("status") == "notrun" and not skips:
                    raise ValueError("JUnit unrun case needs an explicit skipped result.")
                totals["tests"] += 1
                totals["skipped"] += skips
            elif child.tag not in {"properties", "system-out", "system-err"}:
                raise ValueError("Unexpected JUnit result element.")
        for field in ("tests", "skipped", "failures", "errors", "disabled"):
            declared = suite.get(field)
            if declared is not None and (
                not re.fullmatch(r"[0-9]+", declared) or int(declared) != totals[field]
            ):
                raise ValueError(f"Inconsistent JUnit {field} count.")
        return totals

    counts = tally(report)
    passed = counts["tests"] - counts["skipped"]
    if not passed:
        raise ValueError("JUnit report contains no passing tests.")
    return {"tests": counts["tests"], "passed": passed, "skipped": counts["skipped"], "todo": 0}


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(block)
    return checksum.hexdigest()


def project_path(root, value):
    relative = Path(value)
    if (
        relative.is_absolute()
        or relative.anchor
        or not relative.parts
        or ".." in relative.parts
        or any(part.lower() in {".git", ".delivery-kit"} or ":" in part for part in relative.parts)
    ):
        raise ValueError("Evidence requires explicit project-relative paths outside Git and kit state.")
    path = root
    for part in relative.parts:
        path /= part
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"Redirected evidence path: {value}")
    if path.resolve(strict=True) != path:
        raise ValueError(f"Redirected evidence path: {value}")
    return path


def file_identity(root, value):
    path = project_path(root, value)
    if not path.is_file():
        raise ValueError(f"Expected a regular evidence file: {value}")
    return {"path": path.relative_to(root).as_posix(), "sha256": digest(path)}


def input_identity(root, value, outputs):
    path = project_path(root, value)
    selection = path.relative_to(root).as_posix()
    if path.is_file():
        candidates = [selection]
    elif path.is_dir():
        candidates = []
        def walk_error(exc):
            raise exc
        for directory, folders, files in os.walk(path, onerror=walk_error):
            for name in folders + files:
                relative = (Path(directory) / name).relative_to(root).as_posix()
                member = project_path(root, relative)
                if name in files or not member.is_dir():
                    candidates.append(relative)
    else:
        raise ValueError(f"Expected a regular file or directory input: {value}")
    output_keys = {os.path.normcase(item) for item in outputs}
    if not candidates or any(os.path.normcase(item) in output_keys for item in candidates):
        raise ValueError(f"Empty input or input contains evidence output: {value}")
    members = [file_identity(root, item) for item in sorted(candidates)]
    fingerprint = json.dumps(members, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return {"path": selection, "files": len(members), "sha256": hashlib.sha256(fingerprint).hexdigest()}


def revision(root):
    def git(*args):
        return subprocess.run(
            ["git", "-C", str(root), *args], check=True, capture_output=True,
            text=True, encoding="utf-8", timeout=10,
        ).stdout.strip()
    if Path(git("rev-parse", "--show-toplevel")).resolve() != root:
        raise ValueError("Evidence root must be the Git repository root.")
    return git("rev-parse", "--verify", "HEAD")


def report_identity(root, path, format_name):
    file = project_path(root, path)
    if not file.is_file():
        raise ValueError("Report must be a regular file.")
    with file.open("rb") as stream:
        data = stream.read(REPORT_LIMIT + 1)
    if len(data) > REPORT_LIMIT:
        raise ValueError("Evidence report exceeds the supported size.")
    parser = {"tap": parse_tap, "junit": parse_junit}[format_name]
    summary = parser(data.decode("utf-8-sig"))
    return {"path": file.relative_to(root).as_posix(), "sha256": hashlib.sha256(data).hexdigest()}, summary


def settings(values):
    result = {}
    for entry in values:
        key, delimiter, value = entry.partition("=")
        if not delimiter or not re.fullmatch(r"[A-Za-z0-9_.-]+", key) or not value or key in result:
            raise ValueError("Settings must be unique KEY=VALUE pairs.")
        result[key] = value
    return result


def changed_settings(recorded, current):
    return sorted(key for key in recorded.keys() | current.keys() if recorded.get(key) != current.get(key))


def environment_digest():
    facts = [platform.system(), platform.release(), platform.machine(), platform.python_version()]
    return hashlib.sha256(json.dumps(facts).encode("utf-8")).hexdigest()


def snapshot(root, format_name, report_path, artifact_paths, input_paths):
    report, summary = report_identity(root, report_path, format_name)
    artifacts = sorted((file_identity(root, path) for path in artifact_paths), key=lambda row: row["path"])
    outputs = {report["path"], *(artifact["path"] for artifact in artifacts)}
    if len({os.path.normcase(path) for path in outputs}) != len(artifacts) + 1:
        raise ValueError("Report and artifact paths must be distinct.")
    inputs = sorted((input_identity(root, path, outputs) for path in input_paths), key=lambda row: row["path"])
    if len({os.path.normcase(item["path"]) for item in inputs}) != len(inputs):
        raise ValueError("Input paths must be distinct.")
    return {"report": report, "summary": summary, "artifacts": artifacts, "inputs": inputs,
            "environment": environment_digest(), "verifier": digest(Path(__file__))}


def changed_fields(record, actual):
    changed = [key for key, value in actual.items() if record.get(key) != value]
    if "environment" in changed and "environment" not in record and record.get("verifier") in COMPATIBLE_VERIFIERS:
        changed.remove("environment")
    if "verifier" in changed and record.get("verifier") in COMPATIBLE_VERIFIERS:
        changed.remove("verifier")
    return changed


def acceptance_identity(card):
    """Track the current card acceptance without copying its potentially private text."""
    acceptance = card.get("acceptance")
    if acceptance is None:
        return None
    encoded = json.dumps(acceptance, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def check_acceptance(record, card):
    if card is None:
        raise ValueError("Evidence card no longer exists.")
    if "acceptance" in record and record["acceptance"] != acceptance_identity(card):
        raise ValueError("Evidence acceptance criteria changed.")


def changed_inputs(record, actual):
    """Return the affected input selections for targeted rechecking."""
    old = {item["path"]: item for item in record["inputs"]}
    new = {item["path"]: item for item in actual["inputs"]}
    return sorted(path for path in old.keys() | new.keys() if old.get(path) != new.get(path))


def describe_changes(record, actual):
    changed = changed_fields(record, actual)
    if "inputs" in changed:
        changed[changed.index("inputs")] = "inputs (" + ", ".join(changed_inputs(record, actual)) + ")"
    return changed


def verify_record(root, event, card, current, input_paths=None):
    check_acceptance(event, card)
    if input_paths is None:
        input_paths = [item["path"] for item in event["inputs"]]
    evidence = snapshot(root, event["format"], event["report"]["path"],
                        [item["path"] for item in event["artifacts"]], input_paths)
    changed = describe_changes(event, evidence)
    if changed or revision(root) != current:
        raise ValueError("Evidence changed: " + ", ".join(changed or ["Git HEAD during verification"]))


def run(root: Path, args: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="kit evidence")
    commands = parser.add_subparsers(dest="command", required=True)
    record = commands.add_parser("record")
    record.add_argument("card")
    record.add_argument("--kind", choices=KINDS, required=True)
    record.add_argument("--format", choices=("tap", "junit"), required=True)
    record.add_argument("--report", required=True)
    record.add_argument("--artifact", action="append", default=[])
    record.add_argument("--criterion", action="append", default=[],
                        help="identifier of an acceptance requirement covered by this report")
    verify = commands.add_parser("verify")
    verify.add_argument("id")
    reuse = commands.add_parser("reuse")
    reuse.add_argument("id")
    for command in (record, reuse):
        command.add_argument("--input", action="append", required=True)
        command.add_argument("--setting", action="append", required=True)
    options = parser.parse_args(args)
    root = root.resolve(strict=True)
    current = revision(root)
    if options.command == "record":
        evidence = snapshot(root, options.format, options.report, options.artifact, options.input)
        with locked_state(root) as state:
            card = next((row for row in state["issues"] if row["id"] == options.card), None)
            if card is None:
                raise ValueError(f"Unknown evidence card: {options.card}")
            if revision(root) != current:
                raise ValueError("Git HEAD changed while recording evidence.")
            event = {
                "type": "evidence", "id": uuid4().hex, "timestamp": datetime.now(timezone.utc).isoformat(),
                "card": options.card, "parentCard": card.get("parentId"), "kind": options.kind,
                "revision": current, "format": options.format,
                "settings": settings(options.setting), "acceptance": acceptance_identity(card),
                "criteria": sorted(set(options.criterion)), **evidence,
            }
            state["events"].append(event)
    else:
        state = read_state(root)
        event = next((row for row in state["events"] if row.get("type") == "evidence"
                      and row.get("id") == options.id), None)
        if event is None:
            raise ValueError(f"Unknown evidence ID: {options.id}")
        card = next((row for row in state["issues"] if row["id"] == event["card"]), None)
        input_paths = None
        if options.command == "reuse":
            policy.require_current(root, event, current)
            if event["kind"] not in KINDS:
                raise ValueError("Unknown evidence kind.")
            if not event.get("environment") and event["revision"] != current:
                raise ValueError("Legacy evidence lacks an environment fingerprint for cross-revision reuse.")
            changes = changed_settings(event["settings"], settings(options.setting))
            if changes:
                raise ValueError("Evidence settings changed: " + ", ".join(changes))
            input_paths = options.input
        verify_record(root, event, card, current, input_paths)
    print(json.dumps({"id": event["id"], "card": event["card"], "kind": event["kind"],
                      "revision": event["revision"], "headMatches": event["revision"] == current,
                      **event["summary"]}, sort_keys=True))
    return 0


