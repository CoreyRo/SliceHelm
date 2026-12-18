"""Local delivery cards, slice packets and worker coordination."""

import argparse
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from storage import initialized, locked_state, read_state

STATUSES = ("backlog", "ready", "in_progress", "review", "done", "blocked")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")
MAX_ROWS = 200
MAX_TEXT = 4000


def now():
    return datetime.now(timezone.utc).isoformat()


def event(state, kind, card, **details):
    state["events"].append({"type": kind, "at": now(), "card": card, **details})
    # Rolling activity must never evict verification receipts referenced by a card.
    events = state["events"]
    if len(events) > 1000:
        keep_from = len(events) - 1000
        events[:keep_from] = [row for row in events[:keep_from] if row.get("type") == "evidence"]


def get_card(state, card_id):
    if not isinstance(card_id, str) or not ID.fullmatch(card_id):
        raise ValueError("Supply an exact card ID.")
    matches = [row for row in state["issues"] if row.get("id") == card_id]
    if len(matches) != 1:
        raise ValueError(f"Expected one card for {card_id}.")
    return matches[0]


def packet(state, card_id):
    parent = get_card(state, card_id)
    if parent.get("parentId") is not None:
        raise ValueError("Start and packet require an exact parent slice ID.")
    children = []
    frontier = {card_id}
    seen = {card_id}
    while frontier:
        level = [row for row in state["issues"] if row.get("parentId") in frontier]
        frontier = {row["id"] for row in level}
        if len(frontier) != len(level) or frontier & seen:
            raise ValueError("Slice hierarchy has duplicate or circular card IDs.")
        seen.update(frontier)
        children.extend(level)
    issues = {row["id"]: row for row in state["issues"]}
    blockers = []
    for row in [parent, *children]:
        if row["status"] == "done":
            continue
        if row["status"] == "blocked":
            blockers.append({"card": row["id"], "status": "blocked"})
        for dependency in row.get("blockedBy", []):
            required = issues.get(dependency)
            if required is None or required["status"] != "done":
                blockers.append({
                    "card": row["id"],
                    "dependsOn": dependency,
                    "status": required["status"] if required else "missing",
                    "withinSlice": dependency in seen,
                })
    return {"slice": parent, "cards": children, "blockers": blockers}


def _bounded(value):
    if not value.strip() or len(value) > MAX_TEXT:
        raise ValueError(f"Text must contain 1–{MAX_TEXT} characters.")
    return value.strip()


def require_released(state, card_id):
    checkpoints = state.get("coordination", {}).get("checkpoints", {})
    seen = set()
    while card_id:
        if card_id in seen:
            raise ValueError("Circular card hierarchy.")
        seen.add(card_id)
        if checkpoints.get(card_id, {}).get("holds"):
            raise ValueError(f"Explicit hold on {card_id}. Record owner authorization before resuming.")
        card_id = get_card(state, card_id).get("parentId")


def _add(state, args):
    if not ID.fullmatch(args.id) or any(row["id"].casefold() == args.id.casefold() for row in state["issues"]):
        raise ValueError("Use a unique card ID containing letters, digits, dots, underscores or hyphens.")
    parent = get_card(state, args.parent) if args.parent else {}
    dependencies = list(dict.fromkeys(args.blocked_by))
    for dependency in dependencies:
        get_card(state, dependency)
    card = {
        "id": args.id, "title": _bounded(args.title), "status": "backlog",
        "parentId": args.parent, "blockedBy": dependencies,
        "acceptance": _bounded(args.acceptance), "source": "local", "url": None,
    }
    milestone = _bounded(args.milestone) if args.milestone else parent.get("milestone")
    if milestone:
        if args.parent and milestone != parent.get("milestone"):
            raise ValueError("Use the milestone recorded on the parent.")
        card["milestone"] = milestone
    state["issues"].append(card)
    event(state, "card_added", args.id)
    return card


def _set_status(state, args):
    card = get_card(state, args.id)
    if card["status"] == args.value:
        return card
    if args.value in ("in_progress", "review", "done"):
        require_released(state, args.id)
    if args.value == "in_progress":
        require_milestone(state, args.id)
    if args.value == "done" and state.get("coordination", {}).get("qa", {}).get(args.id, {}).get("result") == "fail":
        raise ValueError("Resolve the failed QA result before closing this card.")
    if args.value in ("in_progress", "done"):
        unfinished = [
            dependency for dependency in card.get("blockedBy", [])
            if get_card(state, dependency)["status"] != "done"
        ]
        if args.value == "done":
            unfinished.extend(
                row["id"] for row in state["issues"]
                if row.get("parentId") == args.id and row["status"] != "done"
            )
        if unfinished:
            raise ValueError("Unfinished prerequisites or child cards: " + ", ".join(unfinished))
    card["status"] = args.value
    verification = state.get("coordination", {}).get("qa", {}).get(args.id, {})
    if verification.get("result") == "pass" and args.value not in ("review", "done"):
        verification["superseded"] = True
    event(state, "card_status", args.id, status=args.value)
    return card


def require_milestone(state, card_id):
    card = get_card(state, card_id)
    milestone = card.get("milestone")
    if not milestone:
        raise ValueError("Link the slice and its children to a verified milestone before implementation.")
    if card.get("parentId") and get_card(state, card["parentId"]).get("milestone") != milestone:
        raise ValueError("Reconcile the parent and child milestone before implementation.")


def _start(state, card_id):
    require_released(state, card_id)
    result = packet(state, card_id)
    parent = result["slice"]
    if parent["status"] not in ("backlog", "ready", "in_progress"):
        return {**result, "started": False, "reason": "Slice status does not allow start."}
    if not result["cards"]:
        return {**result, "started": False, "reason": "Plan child cards before starting."}
    if not parent.get("milestone") or any(
        child.get("milestone") != parent["milestone"] for child in result["cards"]
    ):
        return {**result, "started": False, "reason": "Verify the milestone on the slice and all children."}
    # Planned sequencing inside the authorized slice stays in the packet.
    if any(not blocker.get("withinSlice") for blocker in result["blockers"]):
        return {**result, "started": False, "reason": "Resolve external or explicit blockers first."}
    if any(blocker["card"] == card_id for blocker in result["blockers"]):
        return {**result, "started": False, "reason": "The parent has unfinished prerequisites."}
    if parent["status"] != "in_progress":
        parent["status"] = "in_progress"
        event(state, "slice_started", card_id)
    return {**result, "started": True}


def _project_path(root, item):
    raw = Path(item)
    if raw.is_absolute() or raw.anchor:
        raise ValueError("Use project-relative reservation paths.")
    root = Path(root).resolve(strict=True)
    path = (root / raw).resolve()
    if not path.is_relative_to(root):
        raise ValueError("Reservation paths must stay within the project.")
    return path.relative_to(root).as_posix()


def _overlaps(left, right):
    a = Path(os.path.normcase(left))
    b = Path(os.path.normcase(right))
    return a.is_relative_to(b) or b.is_relative_to(a)


def _claim(root, state, args):
    if not ID.fullmatch(args.id) or any(not ID.fullmatch(resource) for resource in args.resource):
        raise ValueError("Use simple IDs for workers and resources.")
    require_released(state, args.card)
    require_milestone(state, args.card)
    files = list(dict.fromkeys(_project_path(root, path) for path in args.file))
    resources = list(dict.fromkeys(resource.casefold() for resource in args.resource))
    if not files and not resources:
        raise ValueError("Reserve at least one file, directory or named resource.")
    for worker in state["workers"]:
        if worker["status"] != "active":
            continue
        if worker["id"] == args.id:
            raise ValueError("Stop the existing claim before claiming again.")
        if set(worker["resources"]) & set(resources) or any(
            _overlaps(left, right) for left in files for right in worker["files"]
        ):
            raise ValueError(f"Reservation overlaps active worker {worker['id']}.")
    worker = {
        "id": args.id, "card": args.card, "status": "active", "files": files,
        "resources": resources, "updatedAt": now(), "summary": _bounded(args.summary),
    }
    state["workers"] = [row for row in state["workers"] if row["id"] != args.id]
    state["workers"].append(worker)
    event(state, "worker_claimed", args.card, worker=args.id)
    return worker


def _worker_update(state, args):
    for worker in state["workers"]:
        if worker["id"] == args.id and worker["status"] == "active":
            worker["summary"] = _bounded(args.summary)
            worker["updatedAt"] = now()
            if args.action == "stop":
                worker["status"] = "stopped"
            event(state, f"worker_{args.action}", worker["card"], worker=args.id, summary=worker["summary"])
            return worker
    raise ValueError("Expected an active worker claim.")


def handoff(state, card_id):
    result = packet(state, card_id)
    card_ids = {card_id, *(row['id'] for row in result['cards'])}
    return {
        "slice": card_id,
        "status": result["slice"]["status"],
        "acceptance": result["slice"]["acceptance"],
        "cardStatus": {row["id"]: row["status"] for row in result["cards"]},
        "blockers": result["blockers"],
        "workers": [worker for worker in state["workers"] if worker["card"] in card_ids][-10:],
    }


def summary(state):
    return {
        "counts": {status: sum(row["status"] == status for row in state["issues"]) for status in STATUSES},
        "issues": [
            {key: row.get(key) for key in ("id", "title", "status", "parentId")}
            for row in state["issues"][:MAX_ROWS]
        ],
        "truncated": len(state["issues"]) > MAX_ROWS,
    }


def register(parsers):
    for name, help_text in (
        ("status", "summarize the local tracker"),
        ("activity", "show recent activity and claims"),
        ("packet", "read a slice and its prerequisites"),
        ("start", "start one exact parent slice"),
        ("handoff", "summarize one slice for handoff"),
    ):
        cli = parsers.add_parser(name, help=help_text)
        if name in ("packet", "start", "handoff"):
            cli.add_argument("id")
    card = parsers.add_parser("card", help="manage local cards").add_subparsers(dest="action", required=True)
    add = card.add_parser("add")
    add.add_argument("id")
    add.add_argument("--title", required=True)
    add.add_argument("--acceptance", required=True)
    add.add_argument("--parent")
    add.add_argument("--milestone", help="milestone reference inherited from the parent when omitted")
    add.add_argument("--blocked-by", action="append", default=[])
    change = card.add_parser("status")
    change.add_argument("id")
    change.add_argument("value", choices=STATUSES)
    workers = parsers.add_parser("worker", help="reserve and release work").add_subparsers(dest="action", required=True)
    claim = workers.add_parser("claim")
    claim.add_argument("id")
    claim.add_argument("--card", required=True)
    claim.add_argument("--file", action="append", default=[])
    claim.add_argument("--resource", action="append", default=[])
    claim.add_argument("--summary", required=True)
    for action in ("update", "stop"):
        change = workers.add_parser(action)
        change.add_argument("id")
        change.add_argument("--summary", required=True)


def execute(root, args):
    if args.command in ("status", "packet", "handoff", "activity"):
        state = read_state(root)
        if args.command == "status":
            return summary(state)
        if args.command == "packet":
            return packet(state, args.id)
        if args.command == "handoff":
            return handoff(state, args.id)
        return {"events": state["events"][-30:], "workers": state["workers"][-30:]}
    if not initialized(root):
        raise ValueError("Initialize the project with kit.py init first.")
    with locked_state(root) as state:
        if args.command == "start":
            return _start(state, args.id)
        if args.command == "card":
            return _add(state, args) if args.action == "add" else _set_status(state, args)
        if args.command == "worker" and args.action == "claim":
            return _claim(root, state, args)
        return _worker_update(state, args)
