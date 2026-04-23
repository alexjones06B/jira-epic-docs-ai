"""GitHub REST API client (read-only, Phase 3).

Fetches PR metadata referenced from Jira tickets. Deliberately metadata-only:
titles, descriptions, commit messages, and changed file paths. No raw source
content is pulled down.
"""

from __future__ import annotations

import logging
import re
from typing import Optional

import httpx

from .config import GitHubSettings
from .models import PullRequest

log = logging.getLogger(__name__)

_PR_URL_RE = re.compile(r"https?://github\.com/([^/]+)/([^/]+)/pull/(\d+)")


class GitHubClient:
    def __init__(self, settings: GitHubSettings, http: httpx.Client | None = None) -> None:
        self._settings = settings
        headers = {"Accept": "application/vnd.github+json"}
        if settings.token:
            headers["Authorization"] = f"Bearer {settings.token}"
        self._http = http or httpx.Client(
            base_url=settings.api_url.rstrip("/"),
            headers=headers,
            timeout=30.0,
        )

    def fetch_pull_request(self, url: str) -> Optional[PullRequest]:
        match = _PR_URL_RE.match(url)
        if not match:
            log.warning("Unrecognised PR URL: %s", url)
            return None
        owner, repo, number = match.groups()

        pr = self._http.get(f"/repos/{owner}/{repo}/pulls/{number}")
        if pr.status_code == 404:
            log.warning("PR not found: %s", url)
            return None
        pr.raise_for_status()
        pr_data = pr.json()

        commits = self._http.get(f"/repos/{owner}/{repo}/pulls/{number}/commits")
        commits.raise_for_status()
        commit_messages = [c.get("commit", {}).get("message", "") for c in commits.json()]

        files = self._http.get(f"/repos/{owner}/{repo}/pulls/{number}/files")
        files.raise_for_status()
        changed_paths = [f.get("filename", "") for f in files.json()]

        return PullRequest(
            url=pr_data.get("html_url", url),
            title=pr_data.get("title", ""),
            description=pr_data.get("body") or "",
            author=(pr_data.get("user") or {}).get("login", "unknown"),
            merged_at=pr_data.get("merged_at"),
            changed_paths=changed_paths,
            commit_messages=commit_messages,
        )
