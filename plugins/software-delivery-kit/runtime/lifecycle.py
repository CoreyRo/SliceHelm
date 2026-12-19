"""Local ownership records for setup, upgrades and conservative recovery."""

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from tempfile import NamedTemporaryFile


DIRECTORY = Path(".delivery-kit/lifecycle")
MANIFEST = DIRECTORY / "manifest.json"
JOURNAL = DIRECTORY / "pending.json"


def _check(path):
    for part in (*reversed(path.parents), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            return False
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"Linked lifecycle path: {part}")
        if part != path:
            if not stat.S_ISDIR(info.st_mode):
                raise ValueError(f"Invalid lifecycle directory: {part}")
        elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError(f"Unsafe lifecycle file: {part}")
    return True


def _path(root, name):
    # Backups are project data. Never accept arbitrary destinations from them.
    if not isinstance(name, str) or not re.fullmatch(
        r"AGENTS(?:\.software-delivery-kit)?\.md|\.codex/config\.toml|\.agents/plugins/marketplace\.json|"
        r"\.delivery-kit/runtime/[a-z_]+\.py|\.delivery-kit/plugin/\.codex-plugin/plugin\.json|"
        r"(?:\.delivery-kit/plugin/)?Templates/(?:AGENTS|Evidence|Product-Brief|Pull-Request|Retrospective|Slice)\.md|"
        r"(?:\.agents|\.delivery-kit/plugin)/skills/[a-z-]+/(?:SKILL\.md|references/close\.md)", name
    ):
        raise ValueError(f"Invalid lifecycle destination: {name}")
    return root / name


def _encode(data, mode):
    if data is None:
        return None
    return {"data": base64.b64encode(data).decode("ascii"), "mode": mode,
            "sha256": hashlib.sha256(data).hexdigest()}


def _decode(entry):
    if entry is None:
        return None
    if not isinstance(entry, dict) or not isinstance(entry.get("data"), str):
        raise ValueError("Invalid lifecycle backup")
    data = base64.b64decode(entry["data"], validate=True)
    mode = entry.get("mode")
    if not isinstance(mode, int) or not 0 <= mode <= 0o777 or entry != _encode(data, mode):
        raise ValueError("Damaged lifecycle backup")
    return data


def _read(path):
    if not _check(path):
        return None
    return _encode(path.read_bytes(), stat.S_IMODE(path.stat().st_mode))


def _publish(path, before, after):
    if _read(path) != before:
        raise ValueError(f"File changed since preview: {path}")
    if after is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    _check(path)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        staged = Path(temp.name)
        try:
            temp.write(_decode(after))
            temp.close()
            staged.chmod(after["mode"])
            if _read(path) != before:
                raise ValueError(f"File changed during publication: {path}")
            if before is not None:
                os.replace(staged, path)
            elif os.name == "nt":
                os.rename(staged, path)
            else:
                os.link(staged, path)
        finally:
            staged.unlink(missing_ok=True)


def _record(value):
    if value is None:
        return None
    return _encode(json.dumps(value, sort_keys=True).encode(), 0o666 if os.name == "nt" else 0o600)


def _load(path):
    if not _check(path):
        return None
    value = json.loads(path.read_bytes())
    if not isinstance(value, dict) or value.get("version") != 1:
        raise ValueError(f"Invalid lifecycle record: {path}")
    return value


def _validate(root, files):
    if not isinstance(files, dict):
        raise ValueError("Invalid ownership manifest")
    for name, pair in files.items():
        _path(root, name)
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("Invalid ownership entry")
        for item in pair:
            _decode(item)


def _manifest(root):
    value = _load(root / MANIFEST)
    if value is not None:
        _validate(root, value.get("files"))
        if value.get("previous") is not None:
            _validate(root, value["previous"])
    return value


def health(root):
    manifest = _manifest(root)
    files = manifest["files"] if manifest else {}
    return {"managed": bool(files), "interrupted": _check(root / JOURNAL),
            "drift": sorted(name for name, (_, expected) in files.items()
                            if _read(_path(root, name)) != expected)}


def _restore(root, changes):
    pending = []
    for name, (before, after) in changes.items():
        path = _path(root, name)
        actual = _read(path)
        if actual == before:
            continue
        if actual != after:
            raise ValueError(f"Preserve local changes before recovery: {name}")
        pending.append((path, actual, before))
    for path, actual, before in reversed(pending):
        _publish(path, actual, before)


def _transaction(root, previous, manifest, changes, verify=None):
    journal = {"version": 1, "changes": changes, "before": previous, "after": manifest}
    marker = _record(journal)
    # Configuration snapshots may contain private project settings.
    ignore = root / DIRECTORY / ".gitignore"
    if not _check(ignore):
        _publish(ignore, None, _encode(b"*\n", 0o666 if os.name == "nt" else 0o600))
    elif ignore.read_bytes().strip() != b"*":
        raise ValueError("Cannot protect local lifecycle backups. Check lifecycle/.gitignore")
    _publish(root / JOURNAL, None, marker)
    created = set()
    try:
        if _manifest(root) != previous:
            raise ValueError("Ownership changed during planning")
        for name, (before, after) in changes.items():
            path = _path(root, name)
            parent = path.parent
            while parent != root and not parent.exists():
                created.add(parent)
                parent = parent.parent
            _publish(path, before, after)
        if verify:
            verify()
        if manifest != previous:
            _publish(root / MANIFEST, _record(previous), _record(manifest))
    except BaseException:
        _restore(root, changes)
        for directory in sorted(created, key=lambda item: len(item.parts), reverse=True):
            try:
                directory.rmdir()
            except OSError:
                pass  # A concurrent writer may have added project files.
        _publish(root / JOURNAL, marker, None)
        raise
    _publish(root / JOURNAL, marker, None)


def apply(root, plan, *, preview=False, verify=None):
    """Plan entries contain relative path, existing bytes, intended bytes and creation mode."""
    if _check(root / JOURNAL):
        raise ValueError("Interrupted lifecycle operation. Run rollback first.")
    previous = _manifest(root)
    files = dict(previous["files"]) if previous else {}
    changes = {}
    for relative, original, desired, mode in plan:
        name = relative.as_posix()
        current = _read(_path(root, name))
        if _decode(current) != original:
            raise ValueError(f"File changed since planning: {name}")
        if name in files and current != files[name][1]:
            raise ValueError(f"Managed file changed: {name}. Review local changes or run repair.")
        if original == desired:
            continue
        if os.name == "nt":
            mode = 0o666 if mode & 0o200 else 0o444
        updated = _encode(desired, current["mode"] if current else mode)
        _decode(updated)
        changes[name] = [current, updated]
        files[name] = [files[name][0] if name in files else current, updated]
    if preview:
        return
    if changes:
        manifest = {"version": 1, "files": files, "previous": previous["files"] if previous else None}
        _transaction(root, previous, manifest, changes, verify)
    elif verify:
        verify()


def run(root, argv):
    parser = argparse.ArgumentParser(prog="kit.py lifecycle")
    parser.add_argument("action", choices=("repair", "rollback", "uninstall"))
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument("--apply", action="store_true")
    flags.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    current = _manifest(root)
    pending = _load(root / JOURNAL)
    result = {"action": args.action, "preview": not args.apply, "paths": []}
    if pending is not None:
        if args.action != "rollback":
            raise ValueError("Interrupted lifecycle operation. Run rollback first.")
        _validate(root, pending.get("changes"))
        result["paths"] = sorted(pending["changes"])
        if current not in (pending.get("before"), pending.get("after")):
            raise ValueError("Ownership changed during interruption")
        if args.apply:
            _restore(root, pending["changes"])
            if current != pending["before"]:
                _publish(root / MANIFEST, _record(current), _record(pending["before"]))
            _publish(root / JOURNAL, _record(pending), None)
        return result
    if current is None:
        return result
    files = current["files"]
    next_manifest = current
    if args.action == "rollback":
        if "previous" not in current:
            return result
        previous = current["previous"]
        next_manifest = {"version": 1, "files": previous} if previous else None
    elif args.action == "uninstall":
        next_manifest = None
    target = next_manifest["files"] if next_manifest else {}
    changes = {}
    for name, (original, expected) in files.items():
        actual = _read(_path(root, name))
        desired = target[name][1] if name in target else original
        if actual == desired:
            continue
        if actual != expected and actual is not None:
            raise ValueError(f"Preserve local changes before {args.action}: {name}")
        changes[name] = [actual, desired]
    result["paths"] = sorted(changes)
    if args.apply and (changes or next_manifest != current):
        _transaction(root, current, next_manifest, changes)
    return result
