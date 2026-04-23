# Epic Doc Generator

AI-assisted knowledge capture system that generates structured Confluence
documentation when a Jira Epic is marked `Done`.

## Problem

Jira Epics are rarely documented well once completed. While tickets are marked
"Done", the rationale, technical decisions, risks, and outcomes are scattered
across issues, comments, and pull requests. This leads to knowledge loss,
slower onboarding, and repeated mistakes.

## Solution

An AI-powered automation that, given a Jira Epic key, pulls data from Jira
(and optionally GitHub), asks an LLM to summarise it against a structured
template, and writes the result to Confluence.

- Human-readable
- Consistent
- Low manual effort
- Safe (read-only inputs, no auto-commits)

## MVP Scope

- **Input:** Jira Epic key (e.g. `ABC-123`)
- **Output:** Structured Confluence page documenting the Epic
- **Trigger:** Manual run OR Epic transitioned to `Done` via Jira webhook
- **Not in MVP:** Source code analysis

## Architecture

```
 Jira Webhook (Epic -> Done)
        |
        v
 Epic Documentation Generator Service
        |           |
        v           v
   Jira API    GitHub API (Phase 3)
        |
        v
       LLM
        |
        v
   Confluence API
```

## Repo Structure

```
epic-doc-generator/
├─ app/
│  ├─ jira_client.py
│  ├─ github_client.py
│  ├─ confluence_client.py
│  ├─ llm.py
│  ├─ epic_analyser.py
│  └─ main.py
├─ prompts/
│  ├─ epic_summary.txt
│  └─ technical_summary.txt
├─ config/
│  └─ settings.yaml
└─ README.md
```

## Getting Started

1. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and populate credentials.
4. Run against an Epic:
   ```bash
   python -m app.main --epic ABC-123
   ```

## Governance & Safety

- Read-only Jira & GitHub access
- No auto-commits
- Confluence pages labelled: *"⚠️ AI-generated content – review for accuracy"*
- Humans can edit, refine, or delete
- Opt-in per project/team
