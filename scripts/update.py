"""Preview or apply a reviewable update of TeamStaq's managed project files."""

import argparse
from dataclasses import dataclass
import os
from pathlib import Path
import stat
import sys
from tempfile import NamedTemporaryFile

# Running a preview must leave both checkouts and the target untouched.
sys.dont_write_bytecode = True
SOURCE_ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(SOURCE_ROOT))
from install import audit_instructions, COMPANION, INSTRUCTIONS, InstallError, inspect_path, _source_files, _validate_close_reference, _validate_workflow


PLUGIN_ROOTS = (Path("plugins/teamstaq"), Path("plugins/software-delivery-kit"))
PLUGIN_MANIFEST = Path(".codex-plugin/plugin.json")


@dataclass(frozen=True)
class FileState:
    contents: bytes
    mode: int


@dataclass(frozen=True)
class Change:
    destination: Path
    before: FileState | None
    after: FileState
    action: str
    detail: str = ""


def _relative(path):
    if not path.parts or path.anchor or ".." in path.parts or any(
        ":" in part or "\\" in part or part.endswith((".", " ")) for part in path.parts
    ):
        raise InstallError(f"Unsafe managed path: {path}")
    return path


def _plugin_root(source):
    found = [path for path in PLUGIN_ROOTS if inspect_path(source / path / PLUGIN_MANIFEST, directory=False)]
    if len(found) != 1:
        raise InstallError(f"Expected one TeamStaq plugin checkout at {source}")
    return found[0]


def _read(path):
    if not inspect_path(path, directory=False):
        return None
    return FileState(path.read_bytes(), stat.S_IMODE(path.stat().st_mode))


def _plan(source, baseline, target):
    roots = [source.absolute(), baseline.absolute(), target.absolute()]
    for root in roots:
        if not inspect_path(root, directory=True):
            raise InstallError(f"Directory must already exist: {root}")
    for index, root in enumerate(roots):
        if any(root.is_relative_to(other) or other.is_relative_to(root) for other in roots[:index]):
            raise InstallError("Source, baseline and target must be separate, non-nested directories.")

    source, baseline, target = roots
    new_paths = _source_files(_plugin_root(source))
    old_paths = _source_files(_plugin_root(baseline))
    baseline_payload = {}
    changes = []
    for relative, original in sorted(new_paths.items()):
        _relative(relative)
        new_file = source / _relative(original)
        after = _read(new_file)
        if after is None:
            raise InstallError(f"Missing new release file: {new_file}")
        previous = _read(baseline / _relative(old_paths[relative]))
        if previous is not None:
            baseline_payload[relative] = previous.contents
        destination = target / relative
        if relative == INSTRUCTIONS:
            # A companion marks an install whose primary instructions belong to the project.
            if inspect_path(target / COMPANION, directory=False):
                inspect_path(destination, directory=False)
                destination = target / COMPANION
        before = _read(destination)
        if before is not None and before.contents == after.contents:
            action, detail = "already-current", ""
        elif previous is None and before is None:
            action, detail = "create", ""
        elif before is None:
            action, detail = "conflict", "baseline file is missing from the target"
        elif previous is not None and before.contents == previous.contents:
            action, detail = "update", ""
        else:
            action, detail = "conflict", "target differs from the baseline"
        changes.append(Change(destination, before, after, action, detail))
    _validate_close_reference(baseline_payload)
    _validate_workflow(baseline_payload)
    return changes


def _make_parents(path, created):
    if inspect_path(path, directory=True):
        return
    _make_parents(path.parent, created)
    path.mkdir()
    created.append(path)


def _replace(path, expected, desired):
    """Publish one complete file and refuse unexpected changes since planning."""
    if _read(path) != expected:
        raise InstallError(f"Target changed during update: {path}")
    if desired is None:
        path.unlink()
        return

    with NamedTemporaryFile(dir=path.parent, prefix=".teamstaq-update-", delete=False) as temp:
        staged = Path(temp.name)
        try:
            temp.write(desired.contents)
            temp.close()
            staged.chmod(desired.mode)
            if _read(path) != expected:
                raise InstallError(f"Target changed during update: {path}")
            if expected is None:
                # Windows rename fails on collision. POSIX rename would replace.
                if os.name == "nt":
                    os.rename(staged, path)
                else:
                    os.link(staged, path)
            else:
                os.replace(staged, path)
        finally:
            staged.unlink(missing_ok=True)


def _apply(changes):
    pending = [change for change in changes if change.action in {"create", "update"}]
    applied = []
    directories = []
    try:
        for change in pending:
            _make_parents(change.destination.parent, directories)
            mode = change.before.mode if change.before else change.after.mode
            result = FileState(change.after.contents, mode)
            _replace(change.destination, change.before, result)
            applied.append((change, result))
    except (OSError, InstallError, KeyboardInterrupt):
        failed = []
        for change, result in reversed(applied):
            try:
                _replace(change.destination, result, change.before)
            except (OSError, InstallError):
                failed.append(str(change.destination))
        for directory in reversed(directories):
            try:
                if inspect_path(directory, directory=True):
                    directory.rmdir()
            except (OSError, InstallError):
                failed.append(str(directory))
        if failed:
            raise InstallError("Rollback could not restore " + ", ".join(failed))
        raise


def main(argv=None, *, source=SOURCE_ROOT):
    parser = argparse.ArgumentParser(
        description="Compare installed TeamStaq files against a clean checkout of the installed release. "
                    "Run this script from the reviewed new release. Preview is the default."
    )
    parser.add_argument("target", type=Path, help="existing project directory")
    parser.add_argument("--baseline", type=Path, required=True, help="clean checkout of the installed release")
    parser.add_argument("--apply", action="store_true", help="apply the plan only if every file passes preflight")
    args = parser.parse_args(argv)
    try:
        changes = _plan(source, args.baseline, args.target)
        runtime = SOURCE_ROOT / _plugin_root(SOURCE_ROOT) / "runtime/kit.py"
        audit_instructions(runtime, args.target.absolute())
        for change in changes:
            relative = change.destination.relative_to(args.target.absolute()).as_posix()
            suffix = f" ({change.detail})" if change.detail else ""
            print(f"{change.action}: {relative}{suffix}")
        if any(change.action == "conflict" for change in changes):
            print("Conflicts prevent the update. No files written.", file=sys.stderr)
            return 1
        if args.apply:
            _apply(changes)
            print("Update complete.")
        else:
            print("Preview only. No files written.")
    except (InstallError, OSError, KeyboardInterrupt) as exc:
        print(f"Update stopped: {exc or 'interrupted'}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
