"""Opt-in tracker snapshots in project-local delivery state."""

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from storage import initialized, locked_state, read_state


LINEAR_URL = "https://api.linear.app/graphql"
GITHUB_URL = "https://api.github.com"
CREDENTIALS = {"github": "GITHUB_TOKEN", "linear": "LINEAR_API_KEY"}
FULL_INTERVAL = timedelta(days=1)
STALE_INTERVAL = timedelta(hours=1)
OVERLAP = timedelta(minutes=2)
MAX_RESPONSE = 4 * 1024 * 1024
MAX_PAGES = 100
UUID = re.compile(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}")
LINEAR_QUERY = """
query DeliveryIssues($project: ID!, $scope: String!, $after: String, $since: DateTimeOrDuration) {
  approved: project(id: $scope) { id }
  issues(first: 50, after: $after, filter: {
    project: {id: {eq: $project}}, DATE_FILTER
  }) {
    nodes {
      id identifier title description updatedAt url
      project { id }
      state { type }
      parent { id project { id } }
    }
    pageInfo { hasNextPage endCursor }
  }
}
"""
LINEAR_STATUS = {
    "backlog": "backlog", "unstarted": "ready", "started": "in_progress",
    "completed": "done", "triage": "backlog", "canceled": "blocked",
    "duplicate": "blocked",
}


class SyncError(ValueError):
    """A fixed, credential-free error suitable for CLI output."""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


def _now():
    return datetime.now(timezone.utc)


def _stamp(value):
    return value.isoformat(timespec="seconds").replace("+00:00", "Z")


def _time(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _request(url, headers, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(url, headers=headers, data=data)
    try:
        with build_opener(NoRedirect()).open(request, timeout=15) as response:
            raw = response.read(MAX_RESPONSE + 1)
            if len(raw) > MAX_RESPONSE:
                raise SyncError("Tracker response exceeds the supported size.")
            return json.loads(raw), response.headers
    except HTTPError as error:
        error.close()
        raise SyncError(f"Tracker request failed (HTTP {error.code}).") from None
    except (URLError, OSError, ValueError, RecursionError):
        raise SyncError("Tracker request or response could not be read.") from None


def _scope(provider, scope):
    scope = scope.lower()
    if provider == "github" and re.fullmatch(r"[a-z0-9-]{1,39}/[a-z0-9_.-]{1,100}", scope):
        if scope.partition("/")[2] not in {".", ".."}:
            return scope
    if provider == "linear" and UUID.fullmatch(scope):
        return scope
    raise SyncError("Use an explicit GitHub OWNER/REPO or Linear project model UUID.")


def _id(source, remote_id):
    fingerprint = hashlib.sha256(source.encode()).hexdigest()[:24]
    return f"{source.split('/', 1)[0]}-{fingerprint}-{remote_id}"


def _https_url(value, host):
    parsed = urlsplit(value)
    if parsed.scheme != "https" or parsed.netloc.lower() != host or parsed.query or parsed.fragment:
        raise SyncError("Tracker returned an unexpected URL.")
    return value


def _issue(source, remote_id, title, status, description, url, parent=None):
    if not isinstance(title, str) or not title.strip():
        raise SyncError("Tracker returned an issue without a title.")
    if description is not None and not isinstance(description, str):
        raise SyncError("Tracker returned an invalid issue description.")
    return {
        "id": _id(source, remote_id), "title": title[:4000], "status": status,
        "parentId": _id(source, parent) if parent else None, "blockedBy": [],
        "acceptance": (description or "")[:4000], "source": source, "url": url,
    }


def _github(source, scope, token, since):
    endpoint = f"{GITHUB_URL}/repos/{scope}/issues"
    params = {"state": "all", "per_page": 50, "sort": "created", "direction": "asc"}
    if since:
        params["since"] = since
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    for page in range(1, MAX_PAGES + 1):
        rows, response_headers = _request(f"{endpoint}?{urlencode(dict(params, page=page))}", headers)
        if not isinstance(rows, list):
            raise SyncError("GitHub returned an invalid issue page.")
        for row in rows:
            if row["repository_url"].lower() != f"{GITHUB_URL}/repos/{scope}":
                raise SyncError("GitHub returned an issue outside the approved repository.")
            if "pull_request" in row:
                continue
            number = row["number"]
            if type(number) is not int or not 0 < number < 10**18:
                raise SyncError("GitHub returned an invalid issue number.")
            url = _https_url(row["html_url"], "github.com")
            if urlsplit(url).path.lower() != f"/{scope}/issues/{number}":
                raise SyncError("GitHub returned an issue URL outside the approved repository.")
            if row["state"] not in {"open", "closed"}:
                raise SyncError("GitHub returned an unknown issue state.")
            status = "backlog" if row["state"] == "open" else "done"
            if row.get("state_reason") in {"not_planned", "duplicate"}:
                status = "blocked"
            issue = _issue(source, number, row["title"], status, row.get("body"), url)
            issue["remoteKey"] = str(number)
            yield issue
        if not re.search(r';\s*rel="next"', response_headers.get("Link", "")):
            return
    raise SyncError("GitHub pagination limit reached. No partial snapshot was saved.")


def _linear(source, scope, token, since):
    headers = {"Content-Type": "application/json", "Authorization": token}
    query = LINEAR_QUERY.replace("DATE_FILTER", "updatedAt: {gte: $since}" if since else "")
    variables = {"project": scope, "scope": scope, "after": None}
    if since:
        variables["since"] = since
    else:
        query = query.replace(", $since: DateTimeOrDuration", "")
    cursors = set()
    for _ in range(MAX_PAGES):
        payload, _headers = _request(LINEAR_URL, headers, {"query": query, "variables": variables})
        if payload.get("errors"):
            raise SyncError("Linear rejected the issue query. Check scope, access, and rate limits.")
        data = payload["data"]
        if data["approved"]["id"].lower() != scope:
            raise SyncError("Linear could not verify the approved project.")
        connection = data["issues"]
        if not isinstance(connection["nodes"], list):
            raise SyncError("Linear returned an invalid issue page.")
        for row in connection["nodes"]:
            if row["project"]["id"].lower() != scope:
                raise SyncError("Linear returned an issue outside the approved project.")
            remote_id = row["id"].lower()
            parent = row["parent"]
            parent_id = parent["id"].lower() if parent and (parent["project"] or {}).get("id") == scope else None
            if not UUID.fullmatch(remote_id) or parent_id and not UUID.fullmatch(parent_id):
                raise SyncError("Linear returned an invalid issue ID.")
            status = LINEAR_STATUS.get(row["state"]["type"], "blocked")
            url = _https_url(row["url"], "linear.app")
            issue = _issue(source, remote_id, row["title"], status, row["description"], url, parent_id)
            issue["remoteKey"] = row["identifier"]
            yield issue
        page = connection["pageInfo"]
        if page["hasNextPage"] is False:
            return
        cursor = page["endCursor"]
        if page["hasNextPage"] is not True or not isinstance(cursor, str) or not cursor or cursor in cursors:
            raise SyncError("Linear returned an invalid pagination cursor.")
        cursors.add(cursor)
        variables = {**variables, "after": cursor}
    raise SyncError("Linear pagination limit reached. No partial snapshot was saved.")


def _cache(state):
    return state.get("trackerSync", {})


def sync(root, provider, scope, *, allow_network=False, full=False):
    if not allow_network:
        raise SyncError("Network sync requires --allow-network and an explicit scope. Use local tasks offline.")
    if provider not in CREDENTIALS:
        raise SyncError("Choose GitHub or Linear.")
    scope = _scope(provider, scope)
    token = os.environ.get(CREDENTIALS[provider], "")
    if not token or any(char.isspace() or ord(char) < 32 for char in token):
        raise SyncError(f"Supply a valid {CREDENTIALS[provider]} through the environment.")
    if not initialized(root):
        raise SyncError("Initialize the approved project before synchronizing.")

    source = f"{provider}/{scope}"
    before = _cache(read_state(root)).get(source)
    started = _now()
    full = full or not before or started - _time(before["fullAt"]) >= FULL_INTERVAL
    since = None if full else _stamp(_time(before["startedAt"]) - OVERLAP)
    fetch = _github if provider == "github" else _linear
    incoming = {}
    try:
        for row in fetch(source, scope, token, since):
            if any(token in value for value in row.values() if isinstance(value, str)):
                raise SyncError("Tracker data contained the active credential. No snapshot was saved.")
            if row["id"] in incoming:
                raise SyncError("Tracker returned duplicate issue IDs. Retry the synchronization.")
            incoming[row["id"]] = row
    except (AttributeError, IndexError, KeyError, TypeError, ValueError) as error:
        if isinstance(error, SyncError):
            raise
        raise SyncError("Tracker returned unexpected issue data. No snapshot was saved.") from None

    with locked_state(root) as state:
        cache = state.setdefault("trackerSync", {})
        if cache.get(source) != before:
            raise SyncError("Another sync updated this scope. Retry with its newer snapshot.")
        kept = []
        for row in state["issues"]:
            if row.get("source") == source:
                if row["id"] in incoming or full:
                    continue
            elif str(row.get("id", "")).casefold() in incoming:
                raise SyncError("Tracker issue ID collides with an existing local card.")
            kept.append(row)
        state["issues"] = kept + list(incoming.values())
        metadata = {
            "startedAt": started.isoformat(), "syncedAt": _now().isoformat(),
            "fullAt": _stamp(started) if full else before["fullAt"],
        }
        cache[source] = metadata
    return {"source": source, "mode": "full" if full else "incremental", "fetched": len(incoming), **metadata}


def status(root):
    now = _now()
    state = read_state(root)
    return {
        "scopes": [
            {"source": source, **metadata, "stale": now - _time(metadata["syncedAt"]) >= STALE_INTERVAL}
            for source, metadata in sorted(_cache(state).items())
        ],
        "offline": "Local cards remain available without network access. See INTEGRATIONS.md for manual and connected-app options.",
        "credentialsPresent": {provider: bool(os.environ.get(variable)) for provider, variable in CREDENTIALS.items()},
    }


def run(root, args):
    parser = argparse.ArgumentParser(prog="kit integrations", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("status", help="show cache freshness and credential presence without network access")
    refresh = commands.add_parser("sync", help="read approved remote issues into the local cache")
    refresh.add_argument("provider", choices=CREDENTIALS)
    refresh.add_argument("--scope", required=True, help="GitHub OWNER/REPO or Linear project model UUID")
    refresh.add_argument("--allow-network", action="store_true", help="approve this network read")
    refresh.add_argument("--full", action="store_true", help="reconcile removed and moved issues")
    options = parser.parse_args(args)
    result = status(root) if options.command == "status" else sync(
        root, options.provider, options.scope, allow_network=options.allow_network, full=options.full,
    )
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


