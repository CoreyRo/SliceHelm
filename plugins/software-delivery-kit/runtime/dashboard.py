"""Read-only loopback dashboard for an initialized project."""

import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
from functools import partial
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
import webbrowser

from storage import read_state


STATUSES = ("backlog", "ready", "in_progress", "review", "done", "blocked")
REFRESH_SECONDS = 5
STALE_AFTER = timedelta(hours=24)
STYLE = """
body {background:#f6f8fc;color:#15223b;font:16px system-ui;margin:0}
main {max-width:78rem;margin:auto;padding:1.5rem}
h1,h2,h3 {line-height:1.2}
.summary,.board {display:grid;grid-template-columns:repeat(auto-fit,minmax(12rem,1fr));gap:1rem}
.column,.metric,.panel {background:white;border:1px solid #cad5e5;border-radius:.6rem;padding:1rem}
.metric strong {display:block;font-size:1.5rem}
.column ul {padding-left:1.25rem}.column li+li {margin-top:.8rem}
a {color:#174a8b}.warning {color:#813800;font-weight:600}
small {color:#42536d}.panel {margin-top:1rem}
"""


def _text(value):
    return escape(value, quote=True) if isinstance(value, str) else ""


def _rows(value):
    return [row for row in value if isinstance(row, dict)] if isinstance(value, list) else []


def _link(value):
    if not isinstance(value, str) or value.strip() != value or any(
        ord(char) < 33 or char == "\\" for char in value
    ):
        return ""
    try:
        parsed = urlsplit(value)
        if parsed.scheme in ("https", "http") and parsed.hostname and not parsed.username and not parsed.password:
            return f' <a href="{_text(value)}" rel="noreferrer">Tracker</a>'
    except ValueError:
        pass
    return ""


def _freshness(timestamp, now):
    if not isinstance(timestamp, str):
        return "Freshness unknown"
    try:
        observed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        if observed.tzinfo is not None and observed <= now:
            return "Stale" if now - observed >= STALE_AFTER else ""
    except ValueError:
        pass
    return "Freshness unknown"


def _dependencies(row, issues):
    blockers = row.get("blockedBy")
    if not isinstance(blockers, list):
        return ["Dependency status unknown"]
    notes = []
    for blocker in blockers:
        if not isinstance(blocker, str):
            notes.append("Dependency status unknown")
            continue
        dependency = issues.get(blocker)
        if dependency is None:
            notes.append(f"{blocker} (missing)")
        elif dependency.get("status") != "done":
            notes.append(f'{blocker} ({dependency.get("status") or "unknown"})')
    return notes


def render(state, now=None):
    now = now or datetime.now(timezone.utc)
    rows = _rows(state.get("issues"))
    issues = {row["id"]: row for row in rows if isinstance(row.get("id"), str)}
    columns = {status: [] for status in (*STATUSES, "unknown")}
    counts = Counter()
    events = _rows(state.get("events"))
    last_task_event = {}
    for event in events:
        card = event.get("card")
        if isinstance(card, str) and event.get("type") in ("card_added", "card_status", "slice_started"):
            last_task_event[card] = event.get("at")
    for row in rows:
        status = row.get("status")
        status = status if isinstance(status, str) and status in columns else "unknown"
        counts[status] += 1
        blockers = _dependencies(row, issues)
        if blockers:
            counts["dependencies"] += 1
        parent = _text(row.get("parentId"))
        card_id = row.get("id")
        recorded_at = row.get("updatedAt")
        if recorded_at is None and isinstance(card_id, str):
            recorded_at = last_task_event.get(card_id)
        freshness = _freshness(recorded_at, now)
        columns[status].append(
            f'<li><strong>{_text(row.get("id"))}</strong> {_text(row.get("title"))}'
            + _link(row.get("url"))
            + (f'<div><small>Parent {parent}</small></div>' if parent else "")
            + (f'<div class="warning">Blocked by {_text(", ".join(blockers))}</div>' if blockers else "")
            + (f'<div><small>{freshness}</small></div>' if freshness else "")
            + "</li>"
        )

    metrics = {"Total tasks": len(rows), "Done": counts["done"], "Open dependencies": counts["dependencies"]}
    summary = "".join(f'<div class="metric"><strong>{count}</strong>{label}</div>' for label, count in metrics.items())
    board = "".join(
        f'<section class="column"><h3>{status.replace("_", " ").title()} ({counts[status]})</h3>'
        + ("<ul>" + "".join(items) + "</ul>" if items else "<p>No tasks</p>")
        + "</section>"
        for status, items in columns.items()
        if status != "unknown" or items
    )

    workers = []
    for worker in _rows(state.get("workers")):
        freshness = _freshness(worker.get("updatedAt"), now)
        worker_id = _text(worker.get("id")) or "Unknown worker"
        card = _text(worker.get("card") or worker.get("issueId"))
        workers.append(
            f'<li><strong>{worker_id}</strong> {_text(worker.get("status"))} {card}'
            + (f' <small>{freshness}</small>' if freshness else "")
            + "</li>"
        )

    evidence_items = [event for event in events if event.get("type") == "evidence"]
    evidence_rows = []
    for event in reversed(evidence_items[-20:]):
        summary = event.get("summary")
        counts_text = ""
        if isinstance(summary, dict):
            counts_text = ", ".join(
                f"{summary[field]} {field}"
                for field in ("passed", "failed", "skipped")
                if type(summary.get(field)) is int
            )
        evidence_rows.append(
            f'<li><strong>{_text(event.get("card"))}</strong> {_text(event.get("kind"))} '
            f'{counts_text} <small>{_text(event.get("revision"))} {_text(event.get("timestamp"))}</small></li>'
        )

    activity = []
    for event in reversed(events[-20:]):
        stamp = _text(event.get("at") or event.get("timestamp"))
        kind = _text(event.get("action") or event.get("type")) or "Activity"
        subject = _text(event.get("card") or event.get("issueId") or event.get("workerId") or event.get("id"))
        worker = _text(event.get("worker"))
        activity.append(f'<li><strong>{kind}</strong> {subject} {worker} <small>{stamp}</small></li>')

    worker_list = "<ul>" + "".join(workers) + "</ul>" if workers else "<p>No workers recorded</p>"
    evidence_list = "<ul>" + "".join(evidence_rows) + "</ul>" if evidence_rows else "<p>No evidence recorded</p>"
    event_list = "<ul>" + "".join(activity) + "</ul>" if activity else "<p>No activity recorded</p>"
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<meta http-equiv="refresh" content="{REFRESH_SECONDS}"><title>SliceHelm Dashboard</title>'
        f'<style>{STYLE}</style></head><body><main><h1>SliceHelm Dashboard</h1>'
        f'<div class="summary">{summary}</div><h2>Task board</h2><div class="board">{board}</div>'
        f'<section class="panel"><h2>Workers</h2>{worker_list}</section>'
        f'<section class="panel"><h2>Verification evidence</h2>{evidence_list}</section>'
        f'<section class="panel"><h2>Recent activity</h2>{event_list}</section>'
        "</main></body></html>"
    )


class _Handler(BaseHTTPRequestHandler):
    def __init__(self, *args, root, **kwargs):
        self.root = root
        super().__init__(*args, **kwargs)

    def do_GET(self):
        port = self.server.server_port
        if self.headers.get_all("Host") != [f"127.0.0.1:{port}"]:
            self.send_error(403)
            return
        if self.path != "/":
            self.send_error(404)
            return
        try:
            body = render(read_state(self.root)).encode("utf-8")
        except (OSError, ValueError, TypeError, RuntimeError):
            self.send_error(503, "Project state unavailable")
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


def create_server(root, port):
    return ThreadingHTTPServer(("127.0.0.1", port), partial(_Handler, root=root))


def run(root, args):
    parser = argparse.ArgumentParser(prog="kit.py dashboard", description=__doc__)
    parser.add_argument("--port", type=int, default=8765, help="loopback port (0 picks a free port)")
    parser.add_argument("--open", action="store_true", help="open the dashboard in your browser")
    options = parser.parse_args(args)
    if not 0 <= options.port <= 65535:
        parser.error("--port must be between 0 and 65535")
    try:
        with create_server(root, options.port) as server:
            url = f"http://127.0.0.1:{server.server_port}/"
            print(f"Dashboard at {url} (Ctrl+C to stop)", flush=True)
            if options.open:
                webbrowser.open(url)
            server.serve_forever()
    except KeyboardInterrupt:
        return 0
    except OSError as exc:
        parser.exit(1, f"Dashboard could not start: {exc.strerror or exc}\n")
    return 0
