"""Bounded project discovery. No provider calls, imports of project code or credential reads."""
import argparse
import hashlib
import json
from itertools import islice
import os
from pathlib import Path
import stat

APP_MARKERS = {"package.json", "pyproject.toml", "go.mod", "cargo.toml", "pom.xml",
               "pubspec.yaml", "requirements.txt", "build.gradle", "composer.json"}
GAME_MARKERS = {"project.godot", "projectsettings", "assets.xcassets.game"}
ROOTS = {"apps", "packages", "services", "src", "game", "client", "server", "frontend", "backend"}
SKIP = {"node_modules", "vendor", "dist", "build", "builds", "target", "library", "temp",
        "generated", "logs", "cache", "qa", "tests", "test", "artifacts", "bin", "obj", "__pycache__"}


def direct(path):
    try:
        stats = path.lstat()
    except FileNotFoundError:
        return False
    return (not stat.S_ISLNK(stats.st_mode)
            and not getattr(stats, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def present(root, relative):
    for name in Path(relative).parts:
        root = root / name
        if not direct(root):
            return False
    return True


def discover(root):
    """Return categories only. No absolute paths, issue data or imported content."""
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Expected a project directory")
    signals = set()
    queue = [(root, 0)]
    remaining = 1024
    content = False
    while queue and remaining:
        directory, depth = queue.pop(0)
        with os.scandir(directory) as entries:
            for entry in islice(entries, remaining):
                remaining -= 1
                name = entry.name.casefold()
                if name.startswith(".") or name in SKIP or not direct(Path(entry.path)):
                    continue
                if not depth and name not in ("agents.md", "agents.software-delivery-kit.md", "templates"):
                    content = True
                if name in GAME_MARKERS or name.endswith(".uproject"):
                    signals.add("game")
                if name in APP_MARKERS or name.endswith((".sln", ".csproj")):
                    signals.add("application")
                if name in {"docs", "adr", "decisions", "architecture.md", "readme.md"}:
                    signals.add("documentation")
                if name in {"graphrag", "rag", "embeddings", "chroma"} or name.endswith((".db", ".sqlite", ".sqlite3")):
                    signals.add("knowledge")
                if name in {"kanban.md", "teamstaq-cards.md", "backlog.md", "board.md"}:
                    signals.add("board")
                if depth == 0 and name in {"apps", "services", "packages"}:
                    signals.add("workspace")
                if depth < 2 and (name in ROOTS or depth == 1) and entry.is_dir(follow_symlinks=False):
                    queue.append((Path(entry.path), depth + 1))
    for category, candidates in {
        "instructions": ("AGENTS.md", "AGENTS.override.md", "CLAUDE.md", ".github/copilot-instructions.md"),
        "skills": (".agents/skills", ".codex/skills"),
        "mcp-config-candidate": (".codex/config.toml", ".mcp.json"),
        "roster-candidate": (".coordination/registry.json", ".agents/registry.json", "departments.json"),
        "knowledge": (".coordination/state/harness.sqlite3", ".graphrag", ".rag"),
        "legacy": (".coordination", ".slicehelm", ".slicehelm-local"),
        "portable-profile": (".teamstaq/project.json",),
    }.items():
        if any(present(root, item) for item in candidates):
            signals.add(category)
    if present(root, ".delivery-kit/state.json"):
        scenario = "installed" if present(root, ".delivery-kit/runtime/kit.py") else "partial"
    elif present(root, ".delivery-kit/runtime/kit.py"):
        scenario = "partial"
    elif signals & {"legacy", "roster-candidate"}:
        scenario = "migration"
    elif content or signals or not remaining:
        scenario = "existing"
    else:
        scenario = "empty"
    return {"scenario": scenario, "signals": sorted(signals), "truncated": not remaining}


def identity(root):
    return hashlib.sha256(os.fsencode(os.path.normcase(str(root.resolve())))).hexdigest()


def profile(root):
    from storage import state_directory
    from preferences import checked_path
    path = state_directory(root) / "project-profile.json"
    if not checked_path(path, optional=True):
        return None
    if path.stat().st_size > 65536:
        raise ValueError("Project profile exceeds the local size limit")
    data = json.loads(path.read_text(encoding="utf8"))
    if not isinstance(data, dict) or data.get("schema") != 1 or data.get("workspace") != identity(root):
        raise ValueError("Foreign or invalid profile. Initialize separate local state for this worktree.")
    return data


def apply(root, discovery=None):
    from storage import prepare_state_directory
    from preferences import write_atomic
    previous = profile(root)
    details = discovery if discovery is not None else discover(root)
    allowed = {"game", "application", "documentation", "knowledge", "board", "workspace",
               "instructions", "skills", "mcp-config-candidate", "roster-candidate", "legacy", "portable-profile"}
    if (not isinstance(details, dict) or set(details) != {"signals", "scenario", "truncated"}
            or not isinstance(details["signals"], list) or not set(details["signals"]) <= allowed
            or details["scenario"] not in {"migration", "existing", "empty", "installed", "partial"}
            or type(details["truncated"]) is not bool):
        raise ValueError("Unexpected project discovery record")
    data = dict(details, schema=1, workspace=identity(root))
    if previous == data:
        return False
    directory = prepare_state_directory(root)
    write_atomic(directory / "project-profile.json", json.dumps(data, sort_keys=True) + "\n",
                 replace=previous is not None)
    return True


def portable(root):
    """Only explicit, non-authorizing defaults may cross machines."""
    from preferences import enabled_features, checked_path
    import policy
    candidate = {"schema": 1, "features": sorted(enabled_features(root)), "policy": policy.load(root)}
    directory = root / ".teamstaq"
    if not checked_path(directory, directory=True, optional=True):
        return candidate, None
    file = directory / "project.json"
    if not checked_path(file, optional=True):
        return candidate, None
    if file.stat().st_size > 8192:
        raise ValueError("Shared profile is too large")
    template = json.loads(file.read_text(encoding="utf8"))
    if (not isinstance(template, dict) or set(template) != set(candidate) or template["schema"] != 1
            or not isinstance(template["features"], list)):
        raise ValueError("Expected portable workflow features and policy only")
    from preferences import selected_features
    selected_features({"mode": "custom", "features": template["features"]})
    policy.validate(template["policy"])
    return candidate, template


def share(root, apply_changes):
    from preferences import checked_path, write_atomic
    candidate, existing = portable(root)
    if apply_changes and existing is None:
        directory = root / ".teamstaq"
        directory.mkdir(exist_ok=True)
        checked_path(directory, directory=True)
        write_atomic(directory / "project.json", json.dumps(candidate, indent=2, sort_keys=True) + "\n")
    return dict(proposed=candidate, existing=existing, created=apply_changes and existing is None)


def run(root, argv):
    from preferences import enabled_features
    from storage import read_state
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="save local discovery categories only")
    parser.add_argument("--share", action="store_true", help="preview a portable workflow profile without host IDs")
    args = parser.parse_args(argv)
    if args.share:
        return share(root, args.apply)
    features = enabled_features(root)
    discovery = discover(root)
    previous = profile(root)
    _, template = portable(root)
    state = read_state(root)
    actions = ["Review instructions and owner constraints before dispatch"]
    if "orchestration" in features:
        actions.append("Confirm the existing Coordinator and map accessible roles with refresh plan")
    if "kanban" in features:
        actions.append("Verify the authoritative tracker and existing scope before creating cards")
    if {"knowledge", "context"} <= features:
        actions.append("Review eligible sources before indexing or migration")
    if template is not None:
        actions.append("Review shared workflow suggestions. Existing local settings and approval gates prevail.")
    return dict(discovery, suggestedProfile=template, activeWorkers=sum(row.get("status") == "active" for row in state["workers"]),
                actions=actions, changed=previous != dict(discovery, schema=1, workspace=identity(root)),
                applied=apply(root, discovery) if args.apply else False, workStarted=False)
