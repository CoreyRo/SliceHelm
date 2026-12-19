"""Conservative, project-local instruction reconciliation."""
import argparse
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

from storage import prepare_state_directory, _reject_redirect

FILES = ("AGENTS.override.md", "AGENTS.md", "AGENTS.software-delivery-kit.md")
# Only complete, single-purpose declarations qualify for automatic replacement.
PREFERENCE = re.compile(r"TeamStaq (report language|report format|test command)[ \t]*=[ \t]*(\S.{0,255})", re.I)
GATE = re.compile(r"(?:TeamStaq )?(qa_merge|github|mcp|dashboard)\s*=\s*(on|off)", re.I)
TOPICS = {
    "authority": r"\b(?:merge|deploy|publish|push|approval|authorization|permission|permissions)\b",
    "staffing": r"\b(?:swarm|workers?|subagents?|staffing|parallelism)\b",
    "verification": r"\b(?:tests?|regression|evidence|verification|UAT|builds?)\b",
    "communication": r"\b(?:notify|reports?|messages?|updates?)\b",
    "integrations": r"\b(?:github|dashboard|mcp|linear|graphrag)\b",
}
DIRECTIVE = re.compile(r"\b(?:always|never|only|must|shall|may|skip|ignore|allow|require|without|"
                       r"do not|don't|instead|every|before|after|automatically|disable|enable)\b", re.I)
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")


def review_action(row):
    if "configured" in row:
        return (f"Compare {row['path']}:{row['line']} with saved {row['key']}={row['configured']}. "
                "Keep the gate closed until the owner confirms the rule. Reconfigure only with approval.")
    other = row["conflict"]
    return (f"Compare {other['path']}:{other['line']} and {row['path']}:{row['line']}. "
            f"Ask the owner which {row['key']} rule applies, then verify the corrected instructions.")


def analyze(sources, settings=None):
    winners, review, omitted, preserved = {}, [], [], 0
    semantic, duplicates, seen = [], [], {}
    for name in FILES:
        local = {}
        fenced = None
        comment = False
        for number, line in enumerate(sources.get(name, "").splitlines(), 1):
            mark = FENCE.fullmatch(line)
            if fenced:
                if mark and mark[1].startswith(fenced) and not mark[2].strip():
                    fenced = None
                continue
            if mark and not comment:
                fenced = mark[1]
                continue
            if comment or "<!--" in line:
                if "-->" in line:
                    comment = line.rfind("<!--") > line.rfind("-->")
                else:
                    comment = True
                preserved += 1
                continue
            if not line.strip():
                continue
            location = dict(path=name, line=number)
            pref = PREFERENCE.fullmatch(line)
            gate = GATE.fullmatch(line)
            if not pref and not gate:
                preserved += 1
                # Matching prose can have different scopes. Never suppress it.
                if line in seen:
                    duplicates.append(dict(location, original=seen[line], classification="preserved-prose"))
                seen.setdefault(line, location)
                topics = [key for key, pattern in TOPICS.items() if re.search(pattern, line, re.I)]
                if (topics and (DIRECTIVE.search(line) or re.search(r"\b\d+\b", line))
                        or line.strip().lower().startswith("teamstaq ")):
                    semantic.append(dict(location, topics=topics, classification="needs-semantic-review",
                                         action="Compare scope and exceptions with project rules. Preserve uncertain wording."))
                continue
            key, value = (pref or gate).groups()
            key = key.lower()
            item = dict(location, value=value.lower() if gate else value)
            previous = local.setdefault(key, item)
            if pref and previous["value"] != value:
                review.append(dict(item, key=key, conflict=previous))
                continue
            if gate and (key in (settings or {}) or key == "qa_merge") and (settings or {}).get(key, "off") != value.lower():
                review.append(dict(item, key=key, configured=(settings or {}).get(key, "off")))
            if key not in winners:
                winners[key] = item
            elif gate and winners[key]["value"] != item["value"]:
                review.append(dict(item, key=key, conflict=winners[key]))
            elif pref:
                reason = "exact-duplicate" if winners[key]["value"] == value else "superseded-preference"
                omitted.append(dict(item, key=key, winner=winners[key], classification=reason))
    for row in review:
        row["classification"] = "gate-conflict" if row["key"] in ("qa_merge", "github", "mcp", "dashboard") else "ambiguous-preference"
        row["action"] = review_action(row)
        winners.pop(row["key"], None)
    omitted = [row for row in omitted if row["key"] in winners]
    lines = {name: text.splitlines() for name, text in sources.items()}
    migration = [row for row in omitted if row["classification"] == "exact-duplicate"
                 and row["winner"]["path"] == row["path"] and row["path"] != FILES[-1]
                 and lines[row["path"]][row["line"] - 1] == lines[row["path"]][row["winner"]["line"] - 1]]
    shadows = [row for row in omitted if row["winner"]["path"] != row["path"] and row["path"] != FILES[-1]]
    return dict(effective=winners, review=review, omitted=omitted, preserved=preserved, shadows=shadows,
                semanticReview=semantic, duplicates=duplicates, migration=migration)


def read(path, max_bytes=1024 * 1024):
    _reject_redirect(path)
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_nlink != 1 or path.stat().st_size > max_bytes:
        raise ValueError("Unsafe or oversized instruction source")
    return path.read_bytes().decode("utf-8")


def snapshot(root):
    return {key: text for key in FILES if (text := read(root / key)) is not None}


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def replace_source(path, before, after):
    if read(path) != before:
        raise ValueError("Instruction changed during reconciliation")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(after.encode())
    try:
        if read(path) != before:
            raise ValueError("Instruction changed during reconciliation")
        os.replace(stream.name, path)
    finally:
        Path(stream.name).unlink(missing_ok=True)


def migrate(current, rows):
    skip = {(row["path"], row["line"]) for row in rows}
    return {name: "".join(line for n, line in enumerate(text.splitlines(keepends=True), 1)
                           if (name, n) not in skip)
            for name, text in current.items()}


def resolve(result, root):
    from storage import state_directory
    passages = result["passages"]
    sources = snapshot(root)
    settings = json.loads(read(state_directory(root) / "preferences.json") or "{}")
    plan = analyze(sources, settings)
    if plan["review"]:
        raise ValueError("Conflicting project instructions. Run instructions audit before proceeding.")
    skip = {(r["path"], r["line"]) for r in plan["omitted"]}
    if not skip:
        return result
    lines = {name: text.splitlines() for name, text in sources.items()}
    out = []
    for p in passages:
        if p["path"] not in sources:
            out.append(p)
            continue
        content = p["text"].splitlines()
        start = p["start_line"] - 1
        if lines[p["path"]][start:start + len(content)] != content:
            raise ValueError("Stale instruction passage. Refresh approved context before reconciliation.")
        text = "\n".join("" if (p["path"], n) in skip else s
                         for n, s in enumerate(content, p["start_line"]))
        if text.strip():
            out.append(dict(p, text=text))
    return dict(result, passages=out)


def run(root, argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("audit", "reconcile", "explain", "verify", "restore"))
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--snapshot")
    parser.add_argument("--migrate", action="store_true", help="Remove reviewed same-file duplicate declarations")
    parser.add_argument("--resolve-shadows", action="store_true",
                        help="Also remove reviewed project preferences shadowed by AGENTS.override.md")
    args = parser.parse_args(argv)
    root = Path(root)
    from storage import state_directory
    directory = state_directory(root)
    current = snapshot(root)
    settings = json.loads(read(directory / "preferences.json") or "{}")
    plan = analyze(current, settings)
    record = current
    if args.action == "explain":
        plan["precedence"] = list(FILES)
        plan["policy"] = ("Preferences only. Compare flagged prose and surrounding scope with project rules. "
                          "Preserve uncertainty and resolve conflicts with the owner before affected work.")
    if args.resolve_shadows:
        if not args.migrate:
            parser.error("--resolve-shadows requires reconcile --migrate")
        plan["migration"] += plan["shadows"]
        record = {"scope": "resolve-shadows", "sources": current,
                  "deletions": fingerprint(plan["migration"])}
    token = fingerprint(record)
    plan.update(snapshot=token, sources=list(current))
    if args.migrate:
        if args.action != "reconcile":
            parser.error("Only reconcile accepts --migrate")
        if args.apply and args.snapshot != token:
            raise ValueError("Migration requires the current preview --snapshot")
        if args.apply and plan["review"]:
            raise ValueError("Resolve instruction conflicts before migration. " + plan["review"][0]["action"])
    if args.snapshot and not args.migrate:
        if not re.fullmatch("[0-9a-f]{64}", args.snapshot):
            parser.error("Invalid snapshot ID")
        old = json.loads(read(directory / ("instructions-" + args.snapshot + ".json"), 20 * 1024**2) or "{}")
        if not isinstance(old, dict) or fingerprint(old) != args.snapshot:
            raise ValueError("Invalid instruction backup")
        if old.get("scope") == "resolve-shadows" and set(old) == {"scope", "sources", "deletions"}:
            old = old["sources"]
        if (not isinstance(old, dict) or not old or not set(old) <= set(FILES)
                or not all(isinstance(v, str) and len(v.encode()) <= 1024**2 for v in old.values())):
            raise ValueError("Invalid instruction backup")
        plan["changed"] = [name for name in FILES if current.get(name) != old.get(name)]
    if args.action == "restore" and not args.snapshot:
        parser.error("restore requires --snapshot")
    if args.apply:
        if args.action not in ("restore", "reconcile"):
            parser.error("Only reconcile and restore accept --apply")
        if not current and args.action != "restore":
            parser.error("Missing project instructions")
        prepare_state_directory(root)
        backup = directory / ("instructions-" + token + ".json")
        if read(backup, 20 * 1024**2) is None:
            with backup.open("x", encoding="utf8") as stream:
                json.dump(record, stream)
        if json.loads(read(backup, 20 * 1024**2)) != record:
            raise ValueError("Backup mismatch")
        if args.action == "restore" or args.migrate:
            if snapshot(root) != current:
                raise ValueError("Instructions changed before reconciliation")
            target = migrate(current, plan["migration"]) if args.migrate else old
            changed = []
            for name, text in target.items():
                if current.get(name) != text:
                    replace_source(root / name, current.get(name), text)
                    changed.append(name)
            plan["migrated" if args.migrate else "restored"] = changed
    print(json.dumps(plan, indent=2))
    return int(args.action == "verify" and bool(not current or plan["review"] or plan.get("changed")))
