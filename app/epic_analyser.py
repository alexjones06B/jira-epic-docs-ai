"""Epic analyser – orchestrates data gathering and LLM summarisation."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict
from typing import Optional

from .confluence_client import ConfluenceClient
from .github_client import GitHubClient
from .jira_client import JiraClient
from .llm import LLM, load_prompt
from .models import EpicContext, JiraEpic, PullRequest, Contributor

log = logging.getLogger(__name__)


class EpicAnalyser:
    def __init__(
        self,
        jira: JiraClient,
        confluence: ConfluenceClient,
        llm: LLM,
        github: Optional[GitHubClient] = None,
    ) -> None:
        self._jira = jira
        self._github = github
        self._confluence = confluence
        self._llm = llm

    def generate_documentation(self, epic_key: str, dry_run: bool = False) -> str:
        epic = self._jira.fetch_epic(epic_key)
        pull_requests = self._collect_pull_requests(epic)
        contributors = self._collect_contributors(epic, pull_requests)
        context = EpicContext(epic=epic, pull_requests=pull_requests, contributors=contributors)

        markdown = self._draft_markdown(context)

        title = f"Epic: {epic.key} – {epic.summary}"
        if dry_run:
            log.info("Dry run – skipping Confluence upsert for %s", title)
            return markdown

        body_html = _markdown_to_confluence_storage(markdown)
        self._confluence.upsert_page(title=title, body_html=body_html)
        return markdown

    # ----------------------------------------------------------------- private

    def _collect_pull_requests(self, epic: JiraEpic) -> list[PullRequest]:
        if self._github is None:
            return []
        urls: list[str] = []
        for child in epic.children:
            urls.extend(child.pr_urls)
        seen: set[str] = set()
        prs: list[PullRequest] = []
        for url in urls:
            if url in seen:
                continue
            seen.add(url)
            pr = self._github.fetch_pull_request(url)
            if pr is not None:
                prs.append(pr)
        return prs

    def _collect_contributors(self, epic: JiraEpic, pull_requests: list[PullRequest]) -> list[Contributor]:
        """Collect unique contributors across the Epic and its pull requests."""
        contrib_map: dict[str, set[str]] = {}  # name -> set of roles

        # Contributors from all child issues
        for child in epic.children:
            for contrib in child.contributors:
                if contrib.name not in contrib_map:
                    contrib_map[contrib.name] = set()
                contrib_map[contrib.name].update(contrib.roles)

        # PR authors
        for pr in pull_requests:
            if pr.author and pr.author != "unknown":
                if pr.author not in contrib_map:
                    contrib_map[pr.author] = set()
                contrib_map[pr.author].add("PR Author")

        return [
            Contributor(name=name, roles=sorted(list(roles)))
            for name, roles in sorted(contrib_map.items())
        ]

    def _draft_markdown(self, context: EpicContext) -> str:
        system = load_prompt("system.txt")
        user_template = load_prompt("epic_summary.txt")
        payload = json.dumps(_context_to_dict(context), default=str, indent=2)
        user = f"{user_template}\n\n---\nEPIC DATA (JSON):\n{payload}"
        return self._llm.complete(system=system, user=user)


def _context_to_dict(context: EpicContext) -> dict:
    return {
        "epic": asdict(context.epic),
        "pull_requests": [asdict(pr) for pr in context.pull_requests],
    }


def _markdown_to_confluence_storage(markdown: str) -> str:
    """Placeholder converter.

    Confluence's storage format is XHTML-like. For the MVP we wrap the LLM
    markdown in a code block so nothing renders incorrectly; a proper
    markdown-to-storage conversion can be slotted in here later (e.g. via
    `mistune` + a custom renderer).
    """
    escaped = (
        markdown.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    return f"<pre>{escaped}</pre>"
