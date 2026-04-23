"""Typed data models shared between clients and the analyser.

Keeping these as lightweight dataclasses avoids tying the MVP to any specific
ORM or API SDK. They describe only the fields the doc-generation flow needs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class JiraComment:
    author: str
    created: datetime
    body: str


@dataclass
class JiraStatusChange:
    from_status: str
    to_status: str
    changed_at: datetime
    author: str


@dataclass
class Contributor:
    """A person who contributed to the Epic (commenter, assignee, PR author, etc.)."""

    name: str
    roles: list[str] = field(default_factory=list)  # "Commenter", "Assignee", "PR Author", etc.


@dataclass
class JiraIssue:
    key: str
    issue_type: str  # "Story" | "Bug" | "Task" | ...
    summary: str
    description: str
    status: str
    assignee: Optional[str] = None  # Display name of assigned person
    labels: list[str] = field(default_factory=list)
    components: list[str] = field(default_factory=list)
    comments: list[JiraComment] = field(default_factory=list)
    status_history: list[JiraStatusChange] = field(default_factory=list)
    pr_urls: list[str] = field(default_factory=list)
    contributors: list[Contributor] = field(default_factory=list)  # Unique contributors to this issue


@dataclass
class JiraEpic:
    key: str
    summary: str
    description: str
    acceptance_criteria: Optional[str]
    labels: list[str] = field(default_factory=list)
    components: list[str] = field(default_factory=list)
    children: list[JiraIssue] = field(default_factory=list)


@dataclass
class PullRequest:
    url: str
    title: str
    description: str
    author: str
    merged_at: Optional[datetime]
    changed_paths: list[str] = field(default_factory=list)
    commit_messages: list[str] = field(default_factory=list)


@dataclass
class EpicContext:
    """Everything we hand to the LLM to draft a Confluence page."""

    epic: JiraEpic
    pull_requests: list[PullRequest] = field(default_factory=list)
    contributors: list[Contributor] = field(default_factory=list)  # All unique contributors across the epic
