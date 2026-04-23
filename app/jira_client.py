"""Jira REST API client (read-only).

Thin wrapper around the Jira Cloud REST API v3. The MVP only needs read access
to the Epic, its child issues, their comments, status history, and any linked
pull request URLs surfaced via the development panel / remote links.

NOTE: this is a stub scaffold. Network calls are intentionally minimal; fill
in response parsing once credentials are available for integration testing.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from .config import JiraSettings
from .models import JiraComment, JiraEpic, JiraIssue, JiraStatusChange

log = logging.getLogger(__name__)


class JiraClient:
    def __init__(self, settings: JiraSettings, http: httpx.Client | None = None) -> None:
        self._settings = settings
        self._http = http or httpx.Client(
            base_url=settings.base_url.rstrip("/"),
            auth=(settings.email, settings.api_token),
            headers={"Accept": "application/json"},
            timeout=30.0,
        )

    # ------------------------------------------------------------------ public

    def fetch_epic(self, epic_key: str) -> JiraEpic:
        """Fetch an Epic and its completed children."""
        log.info("Fetching Jira epic %s", epic_key)
        epic_raw = self._get_issue(epic_key)
        children_raw = self._search_children(epic_key)

        children = [self._to_issue(child) for child in children_raw]
        return self._to_epic(epic_raw, children)

    # ----------------------------------------------------------------- private

    def _get_issue(self, key: str) -> dict[str, Any]:
        resp = self._http.get(f"/rest/api/3/issue/{key}", params={"expand": "changelog,renderedFields"})
        resp.raise_for_status()
        return resp.json()

    def _search_children(self, epic_key: str) -> list[dict[str, Any]]:
        jql = f'parent = {epic_key} OR "Epic Link" = {epic_key}'
        issues: list[dict[str, Any]] = []
        start_at = 0
        page_size = 50
        while True:
            resp = self._http.get(
                "/rest/api/3/search",
                params={
                    "jql": jql,
                    "startAt": start_at,
                    "maxResults": page_size,
                    "expand": "changelog",
                },
            )
            resp.raise_for_status()
            payload = resp.json()
            issues.extend(payload.get("issues", []))
            if start_at + page_size >= payload.get("total", 0):
                break
            start_at += page_size
        return issues

    # ------------------------------------------------------------ conversions

    @staticmethod
    def _to_epic(raw: dict[str, Any], children: list[JiraIssue]) -> JiraEpic:
        fields = raw.get("fields", {})
        return JiraEpic(
            key=raw["key"],
            summary=fields.get("summary", ""),
            description=_adf_to_text(fields.get("description")),
            acceptance_criteria=None,  # project-specific custom field; wire up later
            labels=fields.get("labels", []) or [],
            components=[c.get("name", "") for c in fields.get("components", []) or []],
            children=children,
        )

    @staticmethod
    def _to_issue(raw: dict[str, Any]) -> JiraIssue:
        fields = raw.get("fields", {})
        comments = [
            JiraComment(
                author=(c.get("author") or {}).get("displayName", "unknown"),
                created=c.get("created"),  # left as ISO string for MVP
                body=_adf_to_text(c.get("body")),
            )
            for c in (fields.get("comment", {}) or {}).get("comments", [])
        ]
        history: list[JiraStatusChange] = []
        for entry in (raw.get("changelog", {}) or {}).get("histories", []):
            for item in entry.get("items", []):
                if item.get("field") == "status":
                    history.append(
                        JiraStatusChange(
                            from_status=item.get("fromString", ""),
                            to_status=item.get("toString", ""),
                            changed_at=entry.get("created"),
                            author=(entry.get("author") or {}).get("displayName", "unknown"),
                        )
                    )
        return JiraIssue(
            key=raw["key"],
            issue_type=(fields.get("issuetype") or {}).get("name", "Unknown"),
            summary=fields.get("summary", ""),
            description=_adf_to_text(fields.get("description")),
            status=(fields.get("status") or {}).get("name", ""),
            labels=fields.get("labels", []) or [],
            components=[c.get("name", "") for c in fields.get("components", []) or []],
            comments=comments,
            status_history=history,
            pr_urls=[],  # populated via development panel lookup (Phase 3)
        )


def _adf_to_text(adf: Any) -> str:
    """Flatten Atlassian Document Format content to plain text.

    MVP: just pull out text nodes. Rich content handling can come later.
    """
    if adf is None:
        return ""
    if isinstance(adf, str):
        return adf
    if not isinstance(adf, dict):
        return ""

    out: list[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if node.get("type") == "text" and isinstance(node.get("text"), str):
                out.append(node["text"])
            for child in node.get("content", []) or []:
                walk(child)
        elif isinstance(node, list):
            for child in node:
                walk(child)

    walk(adf)
    return "\n".join(out).strip()
