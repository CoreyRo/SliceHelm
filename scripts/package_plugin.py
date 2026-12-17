"""Sync the repo's canonical skills and templates into the Codex plugin."""

import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from install import SKILL_FILES, TEMPLATE_FILES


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Report stale packaged assets")
    args = parser.parse_args()
    stale = sync_package(ROOT, check=args.check)
    for path in stale:
        print(f"Stale plugin asset: {path}", file=sys.stderr)
    return int(bool(stale))


if __name__ == "__main__":
    sys.exit(main())
