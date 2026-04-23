# Epic Doc Generator – POC Presentation

> **Automated Confluence documentation for completed Jira Epics, powered by AI**
>
> Presenter: Alex Jones | Date: April 2026

---

## The Problem

### Knowledge dies when Epics close

When a Jira Epic is marked **Done**, the work is finished – but the knowledge isn't captured.

- **Rationale** is buried across ticket descriptions and comments
- **Technical decisions** live only in PR reviews and Slack threads
- **Scope changes** are invisible unless you read every status transition
- **Who did what** requires manually piecing together assignees, commenters, and PR authors

### The cost

| Impact Area | Consequence |
|---|---|
| **Onboarding** | New engineers spend days reconstructing what was built and why |
| **Audits & compliance** | No consistent record of delivered scope vs. original intent |
| **Repeat mistakes** | Lessons learned are never captured, same pitfalls reoccur |
| **Cross-team visibility** | Stakeholders can't quickly understand what was delivered |

### Current state

Documentation is either:
- ❌ **Not written** – too manual, too tedious
- ❌ **Inconsistent** – every team/person formats differently
- ❌ **Stale** – written once, never updated

---

## The Solution

### AI-powered, automated Epic documentation

A lightweight Python service that:

1. **Pulls structured data** from Jira (Epic, child issues, comments, status history)
2. **Enriches with GitHub metadata** (PRs, commit messages, changed files)
3. **Sends context to an LLM** with a controlled prompt template
4. **Writes a structured Confluence page** – consistently formatted, every time

### Key principles

- **Read-only inputs** – never modifies Jira or GitHub data
- **Human-in-the-loop** – all AI-generated pages carry a visible ⚠️ review banner
- **Consistent output** – same template, same structure, every Epic
- **Low effort** – zero manual writing; triggered automatically or via CLI
- **Auditable prompts** – prompt templates are version-controlled in the repo

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    TRIGGER LAYER                        │
│                                                         │
│   Jira Automation Rule          CLI (manual run)        │
│   (Epic → Done webhook)        python -m app.main      │
│         │                            │                  │
└─────────┼────────────────────────────┼──────────────────┘
          │                            │
          ▼                            ▼
┌─────────────────────────────────────────────────────────┐
│              EPIC DOC GENERATOR SERVICE                  │
│                                                         │
│   FastAPI Webhook Server    ←or→    CLI Entry Point     │
│         │                                │              │
│         └──────────┬─────────────────────┘              │
│                    ▼                                    │
│             EpicAnalyser                                │
│        (orchestration layer)                            │
│           │         │         │                         │
│           ▼         ▼         ▼                         │
│     Jira Client  GitHub    LLM Client                   │
│     (read-only)  Client   (OpenAI /                     │
│                  (read)    Azure /                       │
│                            Anthropic)                    │
│                    │                                    │
│                    ▼                                    │
│           Confluence Client                             │
│          (create / update)                              │
└─────────────────────────────────────────────────────────┘
          │                    │
          ▼                    ▼
┌──────────────┐    ┌──────────────────┐
│  Jira Cloud  │    │   Confluence     │
│  REST API    │    │   REST API       │
└──────────────┘    └──────────────────┘
```

---

## What Data Feeds the LLM?

The LLM never sees raw source code. It receives **metadata only**:

| Source | Data Collected |
|---|---|
| **Jira Epic** | Key, summary, description, acceptance criteria, labels, components |
| **Child Issues** | Key, type, summary, description, status, assignee, comments, status history |
| **GitHub PRs** | Title, description, commit messages, changed file paths (no code content) |
| **Contributors** | Names and roles (Assignee, Commenter, PR Author, Status Updater) |

This structured context is injected into a **version-controlled prompt template** that instructs the LLM to produce a specific markdown structure.

---

## Output: What Gets Generated

Every Confluence page follows this consistent template:

```
# Epic: ABC-123 – <Epic Name>

## Overview              → Business goal, user impact, why it was needed
## Scope                 → What was included / explicitly excluded
## Work Delivered        → Stories, bugs, and tasks completed
## Technical Implementation → Architecture changes, key components, design decisions
## Code References       → Key PRs, major modules affected
## Contributors          → Team members and their roles
## Known Limitations     → Tech debt, deferred work
## Follow-up Work        → Suggested next steps
## Lessons Learned       → What went well, what could improve
```

Every page is prefixed with:
> ⚠️ **AI-generated content – review for accuracy.**

---

## Safety & Governance

| Concern | Mitigation |
|---|---|
| **AI hallucination** | LLM prompt explicitly says: *"If a section has no evidence, write 'Not documented.'"* |
| **Inaccurate content** | Every page carries an AI-generated warning banner |
| **Secrets in prompts** | Only metadata is sent to the LLM – no code, no credentials |
| **Overwriting pages** | Confluence client uses upsert (create or update) – never deletes |
| **Dry-run mode** | Default config is `dry_run: true` – prints output without writing to Confluence |
| **Prompt auditability** | All prompts are plain text files in `/prompts/`, version-controlled in Git |

---

## What's Built (Current State)

| Component | Status | Notes |
|---|---|---|
| **Data models** (`models.py`) | ✅ Complete | Typed dataclasses for Epic, Issue, PR, Contributors |
| **Jira client** (`jira_client.py`) | ✅ Scaffolded | Fetches Epic + children, comments, status history, PR URLs |
| **GitHub client** (`github_client.py`) | ✅ Scaffolded | Fetches PR metadata, commits, changed files |
| **Confluence client** (`confluence_client.py`) | ✅ Scaffolded | Create/update pages with AI banner |
| **LLM abstraction** (`llm.py`) | ✅ Complete | OpenAI implemented, provider-agnostic protocol |
| **Epic Analyser** (`epic_analyser.py`) | ✅ Complete | Orchestrates data → LLM → Confluence pipeline |
| **CLI entry point** (`main.py`) | ✅ Complete | `--epic`, `--dry-run`, `--no-github`, `-v` flags |
| **Webhook server** (`webhook.py` / `server.py`) | ✅ Complete | FastAPI, POST `/generate-epic-doc`, health check |
| **Prompt templates** (`prompts/`) | ✅ Complete | System prompt + epic summary template |
| **Config management** | ✅ Complete | YAML + env var overlay for secrets |

---

## Demo Flow

### CLI (Manual Run)
```bash
python -m app.main --epic ABC-123 --dry-run -v
```
→ Fetches Epic from Jira → Sends to LLM → Prints structured markdown to terminal

### Webhook (Automated)
```
Epic transitions to Done in Jira
  → Jira Automation fires POST /generate-epic-doc
    → Service fetches Epic data
      → LLM generates documentation
        → Confluence page created/updated
```

---

## Build Plan: Phases to Production

### Phase 1 – Core Pipeline (MVP) 🔧 *← We are here*
> Get the end-to-end flow working with real credentials

| Step | Task | Effort |
|---|---|---|
| 1.1 | Set up `.env` with Jira API token, Confluence API token, OpenAI API key | Config |
| 1.2 | Point `settings.yaml` at a real Jira project and Confluence space | Config |
| 1.3 | Run CLI against a real completed Epic in dry-run mode | Validation |
| 1.4 | Review LLM output quality, tune prompts if needed | Iteration |
| 1.5 | Disable dry-run, write first real page to Confluence | Milestone ✅ |

### Phase 2 – Webhook Integration
> Automate triggering from Jira

| Step | Task | Effort |
|---|---|---|
| 2.1 | Deploy service to a reachable endpoint (e.g. Azure App Service, internal VM) | Infra |
| 2.2 | Configure Jira Automation rule (Epic → Done → POST webhook) | Jira Admin |
| 2.3 | Add webhook secret authentication | Security |
| 2.4 | Test end-to-end: transition an Epic → check Confluence page appears | Validation |

### Phase 3 – GitHub Enrichment
> Add PR context for richer technical documentation

| Step | Task | Effort |
|---|---|---|
| 3.1 | Configure GitHub token with repo read access | Config |
| 3.2 | Validate PR URL extraction from Jira remote links | Validation |
| 3.3 | Test enriched output (PR titles, commit messages in generated docs) | Validation |

### Phase 4 – Production Hardening
> Make it reliable and maintainable

| Step | Task | Effort |
|---|---|---|
| 4.1 | Add retry logic and error handling for API failures | Code |
| 4.2 | Add structured logging and monitoring | Observability |
| 4.3 | Add unit tests and integration tests | Quality |
| 4.4 | Evaluate LLM provider options (Azure OpenAI, Anthropic) | Decision |
| 4.5 | Add rate limiting for webhook endpoint | Security |
| 4.6 | CI/CD pipeline for deployment | DevOps |

### Phase 5 – Enhancements (Future)
> Expand value beyond the MVP

| Enhancement | Value |
|---|---|
| Multi-project support | Scale across the organisation |
| Confluence template customisation per team | Teams own their doc format |
| Sprint-level summaries (not just Epics) | More granular knowledge capture |
| Slack notifications on page creation | Visibility without checking Confluence |
| Feedback loop (thumbs up/down on pages) | Improve LLM quality over time |
| Source code analysis (opt-in) | Deeper technical docs for complex Epics |

---

## Tech Stack

| Layer | Technology | Why |
|---|---|---|
| **Language** | Python 3.11+ | Fast to prototype, rich AI ecosystem |
| **HTTP Client** | httpx | Async-capable, modern Python HTTP |
| **Web Framework** | FastAPI | Lightweight, auto-docs, async-ready |
| **LLM** | OpenAI (gpt-4o-mini) | Cost-effective, high quality; swappable |
| **Config** | YAML + env vars | Secrets never in repo |
| **APIs** | Jira REST v3, Confluence REST, GitHub REST | Standard Atlassian / GitHub APIs |

---

## Risks & Mitigations

| Risk | Likelihood | Mitigation |
|---|---|---|
| LLM produces inaccurate summaries | Medium | AI banner on every page; "Not documented" for unsupported sections; human review |
| Jira data is incomplete (poor ticket hygiene) | High | Output quality reflects input quality – this also incentivises better ticket writing |
| LLM costs scale with usage | Low | gpt-4o-mini is cheap (~$0.15/1M input tokens); usage is bounded by Epic completion rate |
| API rate limits (Jira/Confluence) | Low | Paginated queries, retry logic in Phase 4 |
| Security (API tokens, webhook auth) | Medium | Env vars for secrets, webhook secret header, HTTPS |

---

## What This POC Proves

1. **Feasibility** – Can we reliably extract Jira Epic context and generate useful documentation?
2. **Quality** – Is LLM-generated output good enough to be useful after human review?
3. **Automation** – Can we trigger this seamlessly from Jira workflows?
4. **Consistency** – Does the template approach produce uniform, predictable documentation?
5. **Effort** – Is the ROI worthwhile vs. manual documentation?

---

## Questions for the Team

- **AI Lead**: Which LLM provider should we target for production? OpenAI / Azure OpenAI / Anthropic? Any guardrails or policies to consider?
- **Tech Lead**: Where should we host the webhook service? Any concerns about the Jira → service → Confluence data flow?
- **Solutions Architect**: How does this fit into the broader documentation strategy? Should we expand to Sprint summaries or project-level docs?

---

## Next Steps

1. ✅ Review this POC repo and presentation
2. 🔜 Obtain API credentials (Jira, Confluence, LLM)
3. 🔜 Run first dry-run against a real completed Epic
4. 🔜 Evaluate output quality and iterate on prompts
5. 🔜 Decide on deployment strategy for webhook server

---

*Repository: `jira-epic-docs-ai` | Status: POC | Licence: Internal*
