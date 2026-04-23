"""Configuration loader.

Reads `config/settings.yaml` and overlays environment variables for secrets.
Secrets must never be committed to the repo.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass
class JiraSettings:
    base_url: str
    email: str
    api_token: str


@dataclass
class GitHubSettings:
    api_url: str
    token: str


@dataclass
class ConfluenceSettings:
    base_url: str
    email: str
    api_token: str
    space_key: str
    parent_page_id: str | None


@dataclass
class LLMSettings:
    provider: str  # "openai" | "anthropic" | "azure-openai" | ...
    model: str
    api_key: str
    temperature: float = 0.2


@dataclass
class Settings:
    jira: JiraSettings
    github: GitHubSettings
    confluence: ConfluenceSettings
    llm: LLMSettings
    dry_run: bool = True


def _require(value: Any, name: str) -> str:
    if not value:
        raise RuntimeError(f"Missing required configuration value: {name}")
    return str(value)


def load_settings(path: str | Path = "config/settings.yaml") -> Settings:
    raw: dict[str, Any] = {}
    p = Path(path)
    if p.exists():
        with p.open("r", encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}

    jira_cfg = raw.get("jira", {})
    gh_cfg = raw.get("github", {})
    conf_cfg = raw.get("confluence", {})
    llm_cfg = raw.get("llm", {})

    return Settings(
        jira=JiraSettings(
            base_url=_require(jira_cfg.get("base_url") or os.getenv("JIRA_BASE_URL"), "jira.base_url"),
            email=_require(jira_cfg.get("email") or os.getenv("JIRA_EMAIL"), "jira.email"),
            api_token=_require(os.getenv("JIRA_API_TOKEN"), "JIRA_API_TOKEN"),
        ),
        github=GitHubSettings(
            api_url=gh_cfg.get("api_url") or os.getenv("GITHUB_API_URL", "https://api.github.com"),
            token=os.getenv("GITHUB_TOKEN", ""),
        ),
        confluence=ConfluenceSettings(
            base_url=_require(conf_cfg.get("base_url") or os.getenv("CONFLUENCE_BASE_URL"), "confluence.base_url"),
            email=_require(conf_cfg.get("email") or os.getenv("CONFLUENCE_EMAIL"), "confluence.email"),
            api_token=_require(os.getenv("CONFLUENCE_API_TOKEN"), "CONFLUENCE_API_TOKEN"),
            space_key=_require(conf_cfg.get("space_key"), "confluence.space_key"),
            parent_page_id=conf_cfg.get("parent_page_id"),
        ),
        llm=LLMSettings(
            provider=llm_cfg.get("provider", "openai"),
            model=llm_cfg.get("model", "gpt-4o-mini"),
            api_key=os.getenv("LLM_API_KEY", ""),
            temperature=float(llm_cfg.get("temperature", 0.2)),
        ),
        dry_run=bool(raw.get("dry_run", True)),
    )
