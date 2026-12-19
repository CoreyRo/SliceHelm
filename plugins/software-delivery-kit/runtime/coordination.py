"""Project-local coordination records. No command contacts a tracker or starts work."""
import argparse
import json

from storage import initialized, locked_state, read_state
from preferences import enabled_features
from workflow import ID, STATUSES, _bounded, get_card, now, packet, require_feature, require_released, require_role
from workflow import assign_task


def register(state, scope, changed=None):
    if scope in state.get("tasks", {}):
        if changed:
            raise ValueError("Direct tasks have no child cards.")
        cards = [dict(state["tasks"][scope], status="task")]
    elif changed:
        if get_card(state, scope).get("parentId"):
            raise ValueError("Select a parent slice.")
        cards = [get_card(state, card) for card in dict.fromkeys(changed)]
        for card in cards:
            seen = set()
            ancestor = card
            while ancestor["id"] != scope:
                if ancestor["id"] in seen or not ancestor.get("parentId"):
                    raise ValueError("Changed cards must belong to the selected slice.")
                seen.add(ancestor["id"])
                ancestor = get_card(state, ancestor["parentId"])
    else:
        slice_packet = packet(state, scope)
        cards = [slice_packet["slice"], *slice_packet["cards"]]
    active = {}
    for worker in state["workers"]:
        if worker["status"] == "active":
            active.setdefault(worker["card"], []).append(worker)
    assignments = state.get("coordination", {}).get("assignments", {})
    rows = []
    for card in cards:
        workers = active.get(card["id"], [])
        assignment = assignments.get(card["id"], {})
        rows.append({
            "card": card["id"], "state": card["status"], "parent": card.get("parentId"),
            "milestone": card.get("milestone"), "owner": assignment.get("owner"),
            "workers": [worker["id"] for worker in workers],
            "claims": [{key: worker[key] for key in ("id", "files", "resources")} for worker in workers],
            "dependencies": card.get("blockedBy", []),
            "next": assignment.get("next") or [worker["summary"] for worker in workers],
        })
    return rows


def findings(state, scope, rows):
    if scope in state.get("tasks", {}):
        return []
    records = state.get("coordination", {})
    problems = []
    issues = {card["id"]: card for card in state["issues"]}
    for row in rows:
        card = row["card"]
        reasons = []
        if row["state"] == "in_progress" and not (row["owner"] or row["workers"]):
            reasons.append("Confirm an active owner")
        if not row["milestone"] or row["milestone"] != issues[scope].get("milestone"):
            reasons.append("Reconcile milestone relationship")
        if row["workers"] and row["state"] == "done":
            reasons.append("Confirm stopped workers and release claims")
        qa = records.get("qa", {}).get(card)
        if qa and qa["result"] == "pass" and not qa.get("superseded") and row["state"] == "review":
            reasons.append("Verified work awaits tracker closure")
        if qa and qa["result"] == "fail":
            reasons.append("Route failed verification to the responsible department")
        deps = row["dependencies"]
        if any(dep not in issues for dep in deps):
            reasons.append("Missing dependency")
        if row["state"] == "blocked" and deps and all(issues.get(dep, {}).get("status") == "done" for dep in deps):
            reasons.append("Confirm whether the blocker still applies")
        title = issues[card]["title"].strip().casefold()
        if any(other["id"] != card and other.get("parentId") == row["parent"]
               and other["title"].strip().casefold() == title for other in state["issues"]):
            reasons.append("Review possible duplicate sibling")
        if reasons:
            problems.append({"card": card, "findings": reasons})
    return problems


def feedback(state, records, options):
    if not ID.fullmatch(options.id):
        raise ValueError("Use a stable, simple feedback ID.")
    if options.card:
        get_card(state, options.card)
    table = records.setdefault("feedback", {})
    aliases = records.setdefault("feedbackAliases", {})
    key = aliases.get(options.id, options.id)
    current = table.get(key)
    if not current and (options.correct or options.retract):
        raise ValueError("Correction or retraction requires existing feedback.")
    detail = {"kind": options.kind, "text": _bounded(options.text), "retracted": options.retract,
              "card": options.card or (current or {}).get("card"),
              "references": list(dict.fromkeys([*(current or {}).get("references", []),
                                                *(_bounded(ref) for ref in options.reference)]))}
    content = tuple(detail)
    if current and all(current[field] == detail[field] for field in content):
        return {"feedback": key, "changed": False}
    if current and not (options.correct or options.retract):
        raise ValueError("Use --correct or --retract to amend existing feedback.")
    if not current:
        for other, record in table.items():
            if all(record[field] == detail[field] for field in content):
                aliases[options.id] = other
                return {"feedback": other, "changed": False}
    history = current["history"] if current else []
    if current:
        history.append({field: current[field] for field in (*content, "at")})
    table[key] = {**detail, "history": history, "at": now()}
    return {"feedback": key, "changed": True}


def operate(state, options):
    op = options.operation
    records = state.get("coordination", {})
    if op in ("register", "reconcile", "resume"):
        rows = register(state, options.slice, getattr(options, "card", None))
        if op == "register":
            return rows
        result = {"slice": options.slice, "findings": findings(state, options.slice, rows)}
        if op == "resume":
            checkpoint = records.get("checkpoints", {}).get(options.slice)
            if not checkpoint:
                raise ValueError("No checkpoint recorded for this slice.")
            before = {row["card"]: row for row in checkpoint["register"]}
            result.update(checkpoint=checkpoint, changed=[row for row in rows if before.get(row["card"]) != row],
                          removed=sorted(before.keys() - {row["card"] for row in rows}))
        return result
    records = state.setdefault("coordination", {})
    if op == "feedback":
        return feedback(state, records, options)
    if op == "feedback-show":
        key = records.get("feedbackAliases", {}).get(options.id, options.id)
        if key not in records.get("feedback", {}):
            raise ValueError("Unknown feedback ID.")
        return records["feedback"][key]
    if op in ("receipt", "receipts"):
        queue = records.setdefault("receipts", [])
        sequence = records.get("sequence", 0)
        if op == "receipts":
            if options.ack is not None:
                if not 0 <= options.ack <= sequence:
                    raise ValueError("Unknown receipt sequence.")
                queue[:] = [item for item in queue if item["sequence"] > options.ack]
            # The cursor is local transport metadata. Send only the lines to Coordinator.
            latest = {item["card"]: item["status"] for item in queue}
            return {"through": sequence, "lines": [f"{card} {status}" for card, status in latest.items()]}
        card = get_card(state, options.card)
        if card["status"] != options.status:
            raise ValueError("Readback disagrees with the reported tracker status.")
        last = records.setdefault("lastReceipt", {})
        if last.get(options.card) != options.status:
            last[options.card] = options.status
            records["sequence"] = sequence + 1
            queue.append({"sequence": sequence + 1, "card": options.card,
                          "status": {"review": "In Review"}.get(options.status, options.status.replace("_", " ").title())})
        return {"through": records.get("sequence", 0)}
    if op in ("assign", "unassign", "qa"):
        if options.card not in state.get("tasks", {}):
            get_card(state, options.card)
        if op == "unassign":
            records.setdefault("assignments", {}).pop(options.card, None)
            return {"card": options.card, "owner": None}
        if op == "assign":
            require_released(state, options.card)
            entry = {"owner": _bounded(options.owner), "next": _bounded(options.next)}
            records.setdefault("assignments", {})[options.card] = entry
        else:
            entry = {"result": options.result, "evidence": _bounded(options.evidence), "at": now()}
            records.setdefault("qa", {})[options.card] = entry
        return entry
    rows = register(state, options.slice)
    if op == "link-milestone":
        milestone = _bounded(options.milestone)
        for row in rows:
            get_card(state, row["card"])["milestone"] = milestone
        return {"slice": options.slice, "milestone": milestone, "cards": [row["card"] for row in rows]}
    checkpoints = records.setdefault("checkpoints", {})
    previous = checkpoints.get(options.slice, {})
    if op == "release":
        if not previous.get("holds"):
            raise ValueError("The slice has no recorded hold.")
        previous.setdefault("releases", []).append({"at": now(), "holds": previous["holds"],
                                                    "approval": _bounded(options.approval)})
        previous["holds"] = []
        return previous
    entry = dict(previous)
    for field in ("scope", "next", "branch", "revision", "changes", "blocker", "evidence", "process", "approval"):
        value = getattr(options, field)
        if value is not None:
            entry[field] = [_bounded(item) for item in value] if isinstance(value, list) else _bounded(value)
    entry.update(at=now(), register=rows,
                 holds=list(dict.fromkeys([*previous.get("holds", []), *(_bounded(item) for item in options.hold)])))
    checkpoints[options.slice] = entry
    return entry


def run(root, args):
    parser = argparse.ArgumentParser(prog="kit.py coordination")
    commands = parser.add_subparsers(dest="operation", required=True)
    for name in ("register", "reconcile", "resume", "checkpoint", "release", "link-milestone"):
        sub = commands.add_parser(name)
        sub.add_argument("slice")
        if name in ("register", "reconcile"):
            sub.add_argument("--card", action="append")
        elif name == "checkpoint":
            for flag in ("scope", "next", "branch", "revision", "changes"):
                sub.add_argument("--" + flag, required=flag in ("scope", "next"))
            for flag in ("blocker", "evidence", "process", "approval", "hold"):
                sub.add_argument("--" + flag, action="append", default=[] if flag == "hold" else None)
        elif name == "release":
            sub.add_argument("--approval", required=True)
        elif name == "link-milestone":
            sub.add_argument("milestone")
    commands.add_parser("unassign").add_argument("card")
    sub = commands.add_parser("assign")
    sub.add_argument("card")
    sub.add_argument("--owner", required=True)
    sub.add_argument("--next", required=True)
    sub = commands.add_parser("qa")
    sub.add_argument("card")
    sub.add_argument("result", choices=("pass", "fail"))
    sub.add_argument("--evidence", required=True)
    sub = commands.add_parser("receipt")
    sub.add_argument("card")
    sub.add_argument("status", choices=STATUSES)
    commands.add_parser("receipts").add_argument("--ack", type=int)
    commands.add_parser("feedback-show").add_argument("id")
    sub = commands.add_parser("feedback")
    sub.add_argument("id")
    sub.add_argument("--kind", choices=("defect", "design", "preference", "question", "reference"), required=True)
    sub.add_argument("--text", required=True)
    sub.add_argument("--card")
    sub.add_argument("--reference", action="append", default=[])
    amendment = sub.add_mutually_exclusive_group()
    amendment.add_argument("--correct", action="store_true")
    amendment.add_argument("--retract", action="store_true")
    options = parser.parse_args(args)
    features = enabled_features(root)
    gates = {"assign": "orchestration", "qa": "qa", "reconcile": "kanban", "link-milestone": "planning",
             "receipt": "pm", "receipts": "pm", "feedback": "pm", "feedback-show": "pm"}
    if options.operation in gates:
        require_feature(features, gates[options.operation])
    roles = require_role(features, options.owner) if options.operation == "assign" else {"qa"}
    if not initialized(root):
        raise ValueError("Initialize the project before using coordination.")
    if options.operation in ("register", "reconcile", "resume", "feedback-show") or (
            options.operation == "receipts" and options.ack is None):
        result = operate(read_state(root), options)
    else:
        with locked_state(root) as state:
            if options.operation in ("assign", "qa"):
                if options.card in state.get("tasks", {}):
                    require_released(state, options.card)
                    assign_task(state, options.card, features, roles)
                else:
                    require_feature(features, "kanban")
            if options.operation == "link-milestone" and options.slice in state.get("tasks", {}):
                raise ValueError("Direct tasks have no milestone.")
            result = operate(state, options)
    print(json.dumps(result, ensure_ascii=False))
    return 0
