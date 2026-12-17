"""Copy the kit's project instructions and Codex skills into an existing directory."""

import argparse
from pathlib import Path
import stat
import sys


SKILLS = (
    "department-delegation",
    "normal-work",
    "project-administration",
    "project-knowledge",
    "slice-operations",
    "swarm",
    "verification-evidence",
)
INSTRUCTIONS = Path("AGENTS.md")
COMPANION = Path("AGENTS.software-delivery-kit.md")
SKILL_FILES = tuple(Path(".agents", "skills", name, "SKILL.md") for name in SKILLS)
ALLOWLIST = (INSTRUCTIONS, *SKILL_FILES)


class InstallError(Exception):
    """The source or destination failed an installation check."""


def inspect_path(path, *, directory):
    """Check each component without following links."""
    if ".." in path.parts:
        raise InstallError(f"Use a path without parent traversal: {path}")
    components = (*reversed(path.parents), path)
    for component in components:
        try:
            info = component.lstat()
        except FileNotFoundError:
            return False
        if stat.S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise InstallError(f"Link or reparse point: {component}")
        if component != path or directory:
            if not stat.S_ISDIR(info.st_mode):
                raise InstallError(f"Expected a directory: {component}")
        elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise InstallError(f"Expected a regular file with one link: {component}")
    return True


def install(source, target, *, dry_run):
    if not inspect_path(target, directory=True):
        raise InstallError(f"Target directory must already exist: {target}")

    plan = []
    for relative in ALLOWLIST:
        original = source / relative
        if not inspect_path(original, directory=False):
            raise InstallError(f"Missing kit file: {original}")
        contents = original.read_bytes()
        destination = target / relative
        if relative == INSTRUCTIONS and inspect_path(destination, directory=False):
            if destination.read_bytes() != contents:
                print(f"Preserve {INSTRUCTIONS}; review {COMPANION} for manual integration.")
                destination = target / COMPANION

        exists = inspect_path(destination, directory=False)
        if exists and destination.read_bytes() != contents:
            raise InstallError(f"Existing file differs: {destination}")
        plan.append((destination, contents, exists))

    for destination, contents, exists in plan:
        relative = destination.relative_to(target)
        if exists:
            print(f"Already present: {relative}")
        elif dry_run:
            print(f"Would create: {relative}")
        else:
            # Recheck before creating directories and files. Exclusive creation
            # also prevents replacing a file that appeared since preflight.
            if inspect_path(destination, directory=False):
                raise InstallError(f"Destination appeared during installation: {destination}")
            destination.parent.mkdir(parents=True, exist_ok=True)
            if inspect_path(destination, directory=False):
                raise InstallError(f"Destination appeared during installation: {destination}")
            with destination.open("xb") as output:
                output.write(contents)
            print(f"Created: {relative}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help="Existing project directory")
    parser.add_argument("--dry-run", action="store_true", help="Show planned changes")
    args = parser.parse_args(argv)

    try:
        install(Path(__file__).absolute().parent, args.target.absolute(), dry_run=args.dry_run)
    except (InstallError, OSError) as error:
        print(f"Installation stopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
