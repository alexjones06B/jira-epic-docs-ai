"""CLI / webhook entry point for the Epic Doc Generator."""

from __future__ import annotations

import argparse
import logging
import sys

from .config import load_settings
from .confluence_client import ConfluenceClient
from .epic_analyser import EpicAnalyser
from .github_client import GitHubClient
from .jira_client import JiraClient
from .llm import build_llm


def _configure_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
    )


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate Confluence documentation for a completed Jira Epic.")
    parser.add_argument("--epic", required=True, help="Jira Epic key, e.g. ABC-123")
    parser.add_argument("--config", default="config/settings.yaml", help="Path to settings YAML")
    parser.add_argument("--dry-run", action="store_true", help="Print generated markdown without writing to Confluence")
    parser.add_argument("--no-github", action="store_true", help="Skip GitHub enrichment (Phase 3)")
    parser.add_argument("-v", "--verbose", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv if argv is not None else sys.argv[1:])
    _configure_logging(args.verbose)

    settings = load_settings(args.config)
    dry_run = args.dry_run or settings.dry_run

    jira = JiraClient(settings.jira)
    confluence = ConfluenceClient(settings.confluence)
    github = None if args.no_github else GitHubClient(settings.github)
    llm = build_llm(settings.llm)

    analyser = EpicAnalyser(jira=jira, confluence=confluence, llm=llm, github=github)
    markdown = analyser.generate_documentation(args.epic, dry_run=dry_run)

    if dry_run:
        print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
