"""Plan a project-local handoff using verified evidence and target readback."""

import argparse
import hashlib
import json
import re

from evidence import check_acceptance, changed_settings, describe_changes, project_path, revision, settings, snapshot
from preferences import checked_path, enabled_features, read_preferences
from workflow import require_feature, require_released
from storage import read_state


def fingerprint(data):
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def read_json(root, path):
    file = project_path(root, path)
    checked_path(file)
    with file.open("rb") as stream:
        raw = stream.read(65537)
    if len(raw) > 65536:
        raise ValueError("JSON input exceeds the supported size.")
    return json.loads(raw.decode("utf-8"))


def target_enabled(root, target):
    if target == "local":
        return True
    directory = root / ".delivery-kit"
    if not checked_path(directory, directory=True, optional=True):
        return False
    selections = read_preferences(directory / "preferences.json")
    if selections is None:
        return False
    if target == "github":
        return selections["github"] == "on"
    return selections["tracker"] == target


def evidence_payload(state, root, scope, evidence_ids, head, mode, current_settings):
    if len(set(evidence_ids)) != len(evidence_ids):
        raise ValueError("Evidence IDs must be distinct.")
    issues = {row["id"]: row for row in state["issues"]}
    records = [row for row in state["events"] if row.get("type") == "evidence"]
    result = []
    for evidence_id in sorted(evidence_ids):
        matches = [row for row in records if row.get("id") == evidence_id]
        if len(matches) != 1:
            raise ValueError(f"Expected one evidence record for {evidence_id}.")
        row = matches[0]
        card = row["card"]
        parent = issues.get(card, {}).get("parentId")
        if card not in issues or (scope != card and scope != parent) or parent != row["parentCard"]:
            raise ValueError(f"Evidence {evidence_id} is outside the current scope.")
        check_acceptance(row, issues[card])
        if row["revision"] != head:
            if mode == "release" or not row.get("environment"):
                raise ValueError(f"Evidence {evidence_id} has a stale Git HEAD for this gate.")
        if current_settings or row["revision"] != head:
            changes = changed_settings(row["settings"], current_settings)
            if changes:
                raise ValueError(f"Confirm matching --setting values for evidence {evidence_id}: {', '.join(changes)}.")
        actual = snapshot(root, row["format"], row["report"]["path"],
                          [item["path"] for item in row["artifacts"]],
                          [item["path"] for item in row["inputs"]])
        changed = describe_changes(row, actual)
        if changed:
            raise ValueError(f"Evidence {evidence_id} changed: {', '.join(changed)}")
        result.append({key: row[key] for key in
                       ("id", "card", "kind", "revision", "report", "summary", "artifacts", "inputs", "settings",
                        "acceptance", "criteria") if key in row})
    return result


def reconcile(identity, payload_hash, existing):
    if existing is None:
        return {"action": "create"}
    if (
        not isinstance(existing, dict)
        or set(existing) != {"id", "payloadHash", "recordId"}
        or existing["id"] != identity
        or not isinstance(existing["payloadHash"], str)
        or not re.fullmatch(r"[a-f0-9]{64}", existing["payloadHash"])
        or not isinstance(existing["recordId"], str)
        or not existing["recordId"].strip()
        or len(existing["recordId"]) > 500
    ):
        raise ValueError("Conflicting or malformed target readback.")
    return {"action": "skip" if existing["payloadHash"] == payload_hash else "update",
            "recordId": existing["recordId"]}


def external_record(row):
    return {
        "id": row["id"], "card": row["card"], "kind": row["kind"], "summary": row["summary"],
        "revision": row["revision"],
        "report": {"sha256": row["report"]["sha256"]},
        "artifacts": [{"sha256": artifact["sha256"]} for artifact in row["artifacts"]],
        "inputs": [{"sha256": item["sha256"], "files": item["files"]} for item in row["inputs"]],
    }


def run(root, args):
    parser = argparse.ArgumentParser(prog="kit handoff", description=__doc__)
    parser.add_argument("operation", choices=("preview", "reconcile"))
    parser.add_argument("scope")
    parser.add_argument("--target", choices=("local", "markdown", "linear", "github"), required=True)
    parser.add_argument("--target-id", required=True, help="stable destination reference")
    parser.add_argument("--mode", choices=("progress", "review", "completion", "release"), required=True)
    parser.add_argument("--evidence", action="append", required=True)
    parser.add_argument("--setting", action="append", default=[], help="current KEY=VALUE for reused evidence")
    parser.add_argument("--require-integrated", action="store_true")
    parser.add_argument("--readback", help="project-relative target lookup JSON")
    options = parser.parse_args(args)
    features = enabled_features(root)
    require_feature(features, "kanban")
    if options.mode != "progress":
        require_feature(features, "qa")
    if options.mode == "release":
        require_feature(features, "release")
    if (options.operation == "reconcile") != (options.readback is not None):
        parser.error("Supply --readback for reconcile only.")
    if not options.target_id.strip() or len(options.target_id) > 500:
        parser.error("Use a nonempty stable destination reference of at most 500 characters.")
    destination = {"scope": options.scope, "target": options.target,
                   "targetId": options.target_id, "mode": options.mode}
    identity = fingerprint({"version": 1, **destination})
    if not target_enabled(root, options.target):
        print(json.dumps({"id": identity, "action": "disabled"}, sort_keys=True))
        return 0
    head = revision(root)
    state = read_state(root)
    require_released(state, options.scope)
    records = evidence_payload(state, root, options.scope, options.evidence, head,
                               options.mode, settings(options.setting))
    integrated_required = options.require_integrated or options.mode in {"completion", "release"}
    if integrated_required and not any(
        row["kind"] in {"integrated", "final"} and row["card"] == options.scope for row in records
    ):
        raise ValueError("Fresh integrated or final evidence, or matching reusable evidence, must be recorded on the scope card.")
    payload = {"version": 1, **destination, "revision": head, "evidence": records}
    external = options.target in {"linear", "github"}
    payload_hash = fingerprint({"version": 1, "disclosure": "digests" if external else "local",
                                "payload": payload})
    if external:
        payload["evidence"] = [external_record(row) for row in records]
    action = {"action": "preview"}
    if options.readback is not None:
        action = reconcile(identity, payload_hash, read_json(root, options.readback))
    if revision(root) != head:
        raise ValueError("Git HEAD changed while planning the handoff.")
    print(json.dumps({"id": identity, "payloadHash": payload_hash, "payload": payload, **action},
                     sort_keys=True))
    return 0
