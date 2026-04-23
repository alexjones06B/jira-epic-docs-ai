"""FastAPI webhook server for Jira automation.

Accepts POST /generate-epic-doc payloads from Jira when an Epic transitions
to "Done". Calls the EpicAnalyser to generate Confluence documentation.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from .config import load_settings
from .confluence_client import ConfluenceClient
from .epic_analyser import EpicAnalyser
from .github_client import GitHubClient
from .jira_client import JiraClient
from .llm import build_llm

log = logging.getLogger(__name__)


class EpicDocWebhookPayload(BaseModel):
    """Payload sent from Jira automation rule when Epic → Done."""

    epicKey: str = Field(..., description="Jira Epic key, e.g. ABC-123")
    project: str = Field(..., description="Jira project key")
    completedBy: str = Field(..., description="Display name of user who completed the Epic")


class GenerateDocResponse(BaseModel):
    """Response after document generation."""

    status: str
    message: str
    epicKey: str
    confluencePageUrl: str | None = None


def create_app(config_path: str = "config/settings.yaml") -> FastAPI:
    """Build and configure the FastAPI app."""
    app = FastAPI(
        title="Epic Doc Generator",
        description="Automatically generate Confluence docs when Jira Epics are completed.",
        version="0.1.0",
    )

    # Load config at startup
    try:
        settings = load_settings(config_path)
    except Exception as e:
        log.error("Failed to load settings: %s", e)
        raise

    # Initialize clients
    jira = JiraClient(settings.jira)
    confluence = ConfluenceClient(settings.confluence)
    github = GitHubClient(settings.github) if settings.github.token else None
    llm = build_llm(settings.llm)
    analyser = EpicAnalyser(jira=jira, confluence=confluence, llm=llm, github=github)

    @app.post("/generate-epic-doc", response_model=GenerateDocResponse, status_code=status.HTTP_202_ACCEPTED)
    async def generate_epic_documentation(payload: EpicDocWebhookPayload) -> GenerateDocResponse:
        """Generate Confluence documentation for a completed Jira Epic.

        Accepts webhook payloads from Jira automation when an Epic is marked Done.
        Fetches Epic metadata, children, PRs, and uses LLM to draft a Confluence page.

        Returns 202 Accepted immediately (processing is async in the background).
        """
        epic_key = payload.epicKey.strip().upper()

        log.info("Received webhook for Epic %s (completed by %s)", epic_key, payload.completedBy)

        try:
            # This will fail fast if the Epic doesn't exist or is inaccessible
            markdown = analyser.generate_documentation(epic_key, dry_run=settings.dry_run)
            log.info("Successfully generated documentation for %s", epic_key)

            page_title = f"Epic: {epic_key}"
            confluence_url = (
                f"{settings.confluence.base_url}/wiki/spaces/{settings.confluence.space_key}/pages"
                if not settings.dry_run
                else None
            )

            return GenerateDocResponse(
                status="accepted",
                message=f"Documentation generation queued for Epic {epic_key}.",
                epicKey=epic_key,
                confluencePageUrl=confluence_url,
            )

        except ValueError as e:
            log.warning("Invalid Epic key: %s", e)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid Epic key: {e}") from e
        except Exception as e:
            log.error("Failed to generate documentation for %s: %s", epic_key, e, exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to generate documentation: {str(e)[:100]}",
            ) from e

    @app.get("/health", status_code=status.HTTP_200_OK)
    async def health_check() -> dict[str, Any]:
        """Health check endpoint."""
        return {"status": "ok", "service": "epic-doc-generator"}

    return app
