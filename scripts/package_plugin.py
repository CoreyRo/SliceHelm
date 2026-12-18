"""Sync the repo's canonical skills and templates into the Codex plugin."""

import argparse
import re
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from install import SKILLS, SKILL_FILES, TEMPLATE_FILES, RUNTIME


def sync_package(root, *, check):
    plugin = root / "plugins" / "software-delivery-kit"
    pairs = [(path, Path(*path.parts[1:])) for path in SKILL_FILES]
    pairs.extend((path, path) for path in TEMPLATE_FILES)
    stale = []
    for source, relative in pairs:
        # Markdown mirrors use LF regardless of the source checkout's line endings.
        contents = (root / source).read_bytes().replace(b"\r\n", b"\n")
        destination = plugin / relative
        if destination.exists() and destination.read_bytes() == contents:
            continue
        if check:
            stale.append(relative)
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(contents)
    return stale


def audit(root):
    """Check the distributable surface, not private maintainer skills."""
    plugin = root / "plugins/software-delivery-kit"
    expected = set(SKILLS) | {"delivery-kit-setup"}
    actual = {p.parent.name for p in (plugin / "skills").glob("*/SKILL.md")}
    if expected != actual:
        yield f"Skill discovery mismatch: {sorted(expected ^ actual)}"
    for name in RUNTIME:
        if not (plugin / "runtime" / (name + ".py")).is_file():
            yield f"Missing runtime module: {name}"
    paths = [root / p for p in (*SKILL_FILES, *TEMPLATE_FILES)]
    paths.extend((plugin / "skills").rglob("*.md"))
    paths.extend((plugin / "Templates").glob("*.md"))
    paths.extend(root.glob("*.md"))
    for path in paths:
        source = path.read_text(encoding="utf-8")
        if path.name == "SKILL.md":
            match = re.match(r"---\nname: ([a-z0-9-]+)\ndescription: (.+?)\n---\n", source)
            if not match or match[1] != path.parent.name or not match[2].strip():
                yield f"Invalid skill metadata: {path.relative_to(root)}"
        for link in re.findall(r"\]\(([^)]+)\)", source):
            target = link.partition("#")[0]
            if target and ":" not in target and not (path.parent / target).exists():
                yield f"Broken reference in {path.relative_to(root)}: {link}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Report stale packaged assets")
    args = parser.parse_args()
    stale = sync_package(ROOT, check=args.check)
    for path in stale:
        print(f"Stale plugin asset: {path}", file=sys.stderr)
    errors = list(audit(ROOT)) if args.check else []
    for error in errors:
        print(error, file=sys.stderr)
    return int(bool(stale or errors))


if __name__ == "__main__":
    sys.exit(main())
