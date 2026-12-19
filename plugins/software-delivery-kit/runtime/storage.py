"""Portable project-local state and transactional writes."""

import json
import os
import stat
import tempfile
from contextlib import contextmanager
from pathlib import Path

STATE_DIR = ".delivery-kit"
STATE_FILE = "state.json"
MAX_BYTES = 8 * 1024 * 1024


def empty_state():
    return {"version": 1, "issues": [], "events": [], "workers": []}


def _reject_redirect(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if path.is_symlink() or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError(f"Redirected state path: {path.name}")


def state_directory(root):
    path = Path(root).resolve(strict=True)
    if not path.is_dir():
        raise ValueError("Root must be an existing directory.")
    directory = path / STATE_DIR
    _reject_redirect(directory)
    return directory


def prepare_state_directory(root: Path) -> Path:
    """Create or protect the project directory before storing local data."""
    directory = state_directory(root)
    directory.mkdir(exist_ok=True)
    ignore = directory / ".gitignore"
    _reject_redirect(ignore)
    try:
        with ignore.open("xb") as stream:
            stream.write(b"*\n")
    except FileExistsError:
        info = ignore.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("Local state ignore rules must be in a regular, unlinked file.")
        if ignore.read_bytes().rstrip(b"\r\n").split(b"\n")[-1] != b"*":
            # Put the protection last so existing negation rules cannot expose state.
            with ignore.open("ab") as stream:
                stream.write(b"\n*\n")
    return directory


def initialized(root):
    path = state_directory(root) / STATE_FILE
    _reject_redirect(path)
    return path.is_file()


def read_state(root: Path) -> dict:
    path = state_directory(root) / STATE_FILE
    _reject_redirect(path)
    if not path.exists():
        return empty_state()
    if not path.is_file():
        raise ValueError("State path must be a regular file.")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("State exceeds the supported size.")
    state = json.loads(raw)
    if (
        not isinstance(state, dict)
        or state.get("version") != 1
        or any(not isinstance(state.get(key), list) for key in ("issues", "events", "workers"))
        or any(not isinstance(row, dict) for key in ("issues", "events", "workers") for row in state[key])
    ):
        raise ValueError("Invalid or unsupported delivery state.")
    return state


@contextmanager
def locked_state(root: Path):
    directory = prepare_state_directory(root)
    lock = directory / "state.lock"
    try:
        lock.mkdir()
    except FileExistsError as exc:
        raise ValueError(
            "State is locked. Retry when the current writer finishes. After a crash, "
            "confirm every writer has stopped before removing the empty state.lock directory."
        ) from exc
    temporary = None
    try:
        existing = initialized(root)
        state = read_state(root)
        before = json.dumps(state, ensure_ascii=False, indent=2)
        # Retire old routing only on successful writes. Holds, reservations,
        # tasks and verification receipts live outside the chat registry.
        continuity = state.get("continuity")
        if isinstance(continuity, dict) and isinstance(continuity.get("members"), dict):
            members = continuity["members"]
            for key, row in list(members.items()):
                if isinstance(row, dict) and row.get("kind") in ("worker", "department"):
                    del members[key]
        yield state
        after = json.dumps(state, ensure_ascii=False, indent=2)
        if existing and before == after:
            return
        payload = (after + "\n").encode("utf-8")
        if len(payload) > MAX_BYTES:
            raise ValueError("State exceeds the supported size.")
        with tempfile.NamedTemporaryFile(dir=directory, prefix="state-", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, directory / STATE_FILE)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        lock.rmdir()
