# Epic Doc Generator – Proof of Concept

> **Status: POC** | Not production-ready | `dry_run: true` by default

AI-assisted knowledge capture system that generates structured Confluence
documentation when a Jira Epic is marked `Done`.

See [PRESENTATION.md](PRESENTATION.md) for the full stakeholder presentation
(problem, solution, architecture, build plan, and discussion points).

## What This POC Proves

1. **Feasibility** – Jira Epic context can be reliably extracted and structured for LLM consumption
2. **Quality** – LLM-generated documentation is useful enough to warrant human review (not manual authoring)
3. **Automation** – The Jira → Service → Confluence pipeline can be triggered with zero manual effort
4. **Consistency** – A prompt template approach produces uniform, predictable documentation every time
5. **Safety** – Dry-run default, AI warning banners, and read-only API access keep the blast radius near zero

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

### CLI: Run against a single Epic

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in tokens
python -m app.main --epic ABC-123 --dry-run -v
```

### Webhook Server: Listen for Jira automation events

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in tokens
python -m app.server --port 8000 -v
```

Then POST to `http://localhost:8000/generate-epic-doc`:
```bash
curl -X POST http://localhost:8000/generate-epic-doc \
  -H "Content-Type: application/json" \
  -d '{"epicKey": "ABC-123", "project": "ABC", "completedBy": "John Doe"}'
```

Health check:
```bash
curl http://localhost:8000/health
```

## Governance & Safety

- Read-only Jira & GitHub access
- No auto-commits
- Confluence pages labelled: *"⚠️ AI-generated content – review for accuracy"*
- Humans can edit, refine, or delete
- Opt-in per project/team
- `dry_run: true` by default – prints output without writing to Confluence

## POC Limitations

This is a proof of concept. The following are **not** included:

- No authentication on the webhook endpoint (see [WEBHOOK_SETUP.md](WEBHOOK_SETUP.md) for guidance)
- No retry logic or circuit breakers for API calls
- No unit or integration tests
- No CI/CD pipeline
- No deployment configuration
- Confluence output uses a `<pre>` wrapper (proper markdown → storage format conversion is deferred)
- Only OpenAI is implemented as an LLM provider (the interface supports swapping in others)
