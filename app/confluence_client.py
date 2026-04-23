"""Confluence REST API client.

Creates or updates a page under a configured space. All AI-generated pages are
prefixed with a visible warning banner so reviewers know the content is draft.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

import httpx

from .config import ConfluenceSettings

log = logging.getLogger(__name__)

AI_BANNER = (
    '<ac:structured-macro ac:name="warning">'
    "<ac:rich-text-body><p>⚠️ AI-generated content – review for accuracy.</p>"
    "</ac:rich-text-body></ac:structured-macro>"
)


class ConfluenceClient:
    def __init__(self, settings: ConfluenceSettings, http: httpx.Client | None = None) -> None:
        self._settings = settings
        self._http = http or httpx.Client(
            base_url=settings.base_url.rstrip("/"),
            auth=(settings.email, settings.api_token),
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            timeout=30.0,
        )

    def upsert_page(self, title: str, body_html: str) -> dict[str, Any]:
        """Create the page if it doesn't exist, otherwise update in place."""
        existing = self._find_page_by_title(title)
        wrapped = f"{AI_BANNER}\n{body_html}"

        if existing is None:
            return self._create_page(title, wrapped)
        return self._update_page(existing, wrapped)

    # ----------------------------------------------------------------- private

    def _find_page_by_title(self, title: str) -> Optional[dict[str, Any]]:
        resp = self._http.get(
            "/wiki/rest/api/content",
            params={
                "title": title,
                "spaceKey": self._settings.space_key,
                "expand": "version",
            },
        )
        resp.raise_for_status()
        results = resp.json().get("results", [])
        return results[0] if results else None

    def _create_page(self, title: str, body_html: str) -> dict[str, Any]:
        log.info("Creating Confluence page: %s", title)
        payload: dict[str, Any] = {
            "type": "page",
            "title": title,
            "space": {"key": self._settings.space_key},
            "body": {"storage": {"value": body_html, "representation": "storage"}},
        }
        if self._settings.parent_page_id:
            payload["ancestors"] = [{"id": self._settings.parent_page_id}]

        resp = self._http.post("/wiki/rest/api/content", json=payload)
        resp.raise_for_status()
        return resp.json()

    def _update_page(self, existing: dict[str, Any], body_html: str) -> dict[str, Any]:
        page_id = existing["id"]
        current_version = existing.get("version", {}).get("number", 1)
        log.info("Updating Confluence page %s (v%d -> v%d)", page_id, current_version, current_version + 1)
        payload = {
            "id": page_id,
            "type": "page",
            "title": existing["title"],
            "space": {"key": self._settings.space_key},
            "body": {"storage": {"value": body_html, "representation": "storage"}},
            "version": {"number": current_version + 1},
        }
        resp = self._http.put(f"/wiki/rest/api/content/{page_id}", json=payload)
        resp.raise_for_status()
        return resp.json()
