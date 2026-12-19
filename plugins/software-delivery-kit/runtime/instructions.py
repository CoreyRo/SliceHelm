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
PREFERENCE = re.compile(r"TeamStaq (report language|report format|test command) = (.{1,256})")
GATE = re.compile(r"(?:TeamStaq )?(qa_merge|github|mcp|dashboard)\s*=\s*(on|off)", re.I)


def analyze(sources, settings=None):
    winners, review, omitted, preserved = {}, [], [], 0
    for name in FILES:
        fenced = False
        for number, line in enumerate(sources.get(name, "").splitlines(), 1):
            if line.startswith(("~~~", "```")):
                fenced = not fenced
            if fenced or not line.strip():
                continue
            pref = PREFERENCE.fullmatch(line)
            gate = GATE.fullmatch(line)
            if not pref and not gate:
                preserved += 1
                continue
            key, value = (pref or gate).groups()
            key = key.lower()
            item = dict(path=name, line=number, value=value)
            if gate and (key in (settings or {}) or key == "qa_merge") and (settings or {}).get(key, "off") != value.lower():
                review.append(dict(item, key=key, configured=(settings or {}).get(key, "off")))
            if key not in winners:
                winners[key] = item
            elif winners[key]["value"] != value and (gate or winners[key]["path"] == name):
                review.append(dict(item, key=key, conflict=winners[key]))
            elif pref:
                omitted.append(dict(item, key=key, winner=winners[key]))
    for row in review:
        winners.pop(row["key"], None)
    return dict(effective=winners, review=review, omitted=omitted, preserved=preserved)


def read(path):
    _reject_redirect(path)
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_nlink != 1 or path.stat().st_size > 1024 * 1024:
        raise ValueError("Unsafe or oversized instruction source")
    return path.read_bytes().decode("utf-8")


def snapshot(root):
    return {key: text for key in FILES if (text := read(root / key)) is not None}


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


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
    out = []
    for p in passages:
        if p["path"] not in sources:
            out.append(p)
            continue
        text = "\n".join("" if (p["path"], n) in skip else s
                         for n, s in enumerate(p["text"].splitlines(), p["start_line"]))
        if text.strip():
            out.append(dict(p, text=text))
    return dict(result, passages=out)


def run(root, argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("audit", "reconcile", "explain", "verify", "restore"))
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--snapshot")
    args = parser.parse_args(argv)
    root = Path(root)
    from storage import state_directory
    directory = state_directory(root)
    current = snapshot(root)
    settings = json.loads(read(directory / "preferences.json") or "{}")
    plan = analyze(current, settings)
    token = fingerprint(current)
    plan.update(snapshot=token, sources=list(current))
    if args.action == "explain":
        plan["precedence"] = list(FILES)
        plan["policy"] = "Preferences only. Preserve prose and review conflicting gates before work."
    if args.snapshot:
        if not re.fullmatch("[0-9a-f]{64}", args.snapshot):
            parser.error("Invalid snapshot ID")
        old = json.loads(read(directory / ("instructions-" + args.snapshot + ".json")) or "{}")
        if (not isinstance(old, dict) or not old or fingerprint(old) != args.snapshot
                or not set(old) <= set(FILES) or not all(isinstance(v, str) for v in old.values())):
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
        if read(backup) is None:
            with backup.open("x", encoding="utf8") as stream:
                json.dump(current, stream)
        if json.loads(read(backup)) != current:
            raise ValueError("Backup mismatch")
        if args.action == "restore":
            if snapshot(root) != current:
                raise ValueError("Instructions changed before restore")
            for name, text in old.items():
                path = root / name
                if read(path) != current.get(name):
                    raise ValueError("Instruction changed during restore")
                with tempfile.NamedTemporaryFile(dir=root, delete=False) as stream:
                    stream.write(text.encode())
                try:
                    os.replace(stream.name, path)
                finally:
                    Path(stream.name).unlink(missing_ok=True)
            plan["restored"] = list(old)
    print(json.dumps(plan, indent=2))
    return int(args.action == "verify" and bool(not current or plan["review"] or plan.get("changed")))
