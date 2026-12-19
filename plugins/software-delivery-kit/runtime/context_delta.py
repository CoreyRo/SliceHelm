"""Lossless follow-ups for one acknowledged recipient and scoped board."""

from copy import deepcopy
import hashlib
import json


def _encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _receipt(identity, live):
    return hashlib.sha256(_encode([identity, live])).hexdigest()


def _cards(board, scope):
    if (not isinstance(board, dict) or board.keys() != {"scope", "register", "evidence", "checkpoint"}
            or board["scope"] != scope or not isinstance(board["register"], list)
            or not isinstance(board["checkpoint"], dict)):
        return None
    evidence = board["evidence"]
    if (not isinstance(evidence, dict) or evidence.keys() != {"records", "qa"}
            or not isinstance(evidence["records"], list) or not isinstance(evidence["qa"], dict)):
        return None
    cards = []
    for row in board["register"]:
        if not isinstance(row, dict) or not isinstance(row.get("card"), str) or not row["card"]:
            return None
        cards.append(row["card"])
    return cards if len(set(cards)) == len(cards) else None


def _patch(previous, live, identity, ack):
    if (not isinstance(identity, list) or len(identity) != 5 or not identity[1] or not identity[4]
            or not ack or previous is None or _receipt(identity, previous) != ack):
        return None
    cards = _cards(previous, identity[1])
    if not cards or cards != _cards(live, identity[1]):
        return None
    before, after = previous["evidence"], live["evidence"]
    if before["qa"].keys() != after["qa"].keys() or before["records"] != after["records"]:
        return None
    rows = {}
    for index, row in enumerate(live["register"]):
        old = previous["register"][index]
        if old.keys() != row.keys():
            return None
        if row != old:
            rows[str(index)] = row
    return {
        "base": ack,
        "register": rows,
        "qa": {key: value for key, value in after["qa"].items() if before["qa"][key] != value},
        "checkpoint": live["checkpoint"],
    }


def restore(previous, payload, identity, ack, target):
    """Verify against the separately supplied receipt, rejecting even redundant patch edits."""
    if not isinstance(payload, dict):
        raise ValueError("Invalid live payload.")
    if "base" not in payload:
        if _receipt(identity, payload) != target:
            raise ValueError("Invalid live receipt.")
        return payload
    if (not ack or payload.get("base") != ack or _receipt(identity, previous) != ack
            or payload.keys() != {"base", "register", "qa", "checkpoint"}
            or not isinstance(payload["register"], dict) or not isinstance(payload["qa"], dict)
            or not isinstance(identity, list) or len(identity) != 5 or not _cards(previous, identity[1])):
        raise ValueError("Request full live state.")
    live = deepcopy(previous)
    rows = live["register"]
    for index, row in payload["register"].items():
        if (not isinstance(index, str) or not index.isascii() or not index.isdecimal()
                or len(index) > len(str(len(rows))) or int(index) >= len(rows)):
            raise ValueError("Invalid register index.")
        rows[int(index)] = deepcopy(row)
    live["evidence"]["qa"].update(deepcopy(payload["qa"]))
    live["checkpoint"] = deepcopy(payload["checkpoint"])
    if _receipt(identity, live) != target or _patch(previous, live, identity, ack) != payload:
        raise ValueError("Request full live state.")
    return live


def deliver(live, previous, identity, ack=None):
    """Send a delta only when it round-trips and pays for both receipt fields."""
    target = _receipt(identity, live)
    patch = _patch(previous, live, identity, ack)
    if patch is not None:
        cost = len(_encode(patch)) + len(_encode({"liveReceipt": target, "liveAck": ack}))
        if cost < len(_encode(live)):
            try:
                restore(previous, patch, identity, ack, target)
            except ValueError:
                pass
            else:
                return patch, target
    return live, target
