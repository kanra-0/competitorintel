# Competitive Intelligence System — Architecture Plan

**Status:** Planning complete. Next step: test scrapers, then build.
**Last updated:** June 27, 2026

---

## Overview

Multi-agent system that scrapes competitor data, analyzes feature/content gaps, and produces prioritized recommendations for product and marketing.

**Two outputs:**
1. **Product gaps** — "they have X, we don't" → product roadmap
2. **Content gaps** — "they wrote about X, we haven't" → feeds blog agent

---

## Competitors (12)

1. Langfuse
2. LangSmith (LangChain)
3. AgentOps
4. Arize/Phoenix
5. Maxim AI
6. Helicone
7. Braintrust
8. Raindrop
9. Galileo
10. Latitude
11. Patronus AI
12. Pydantic Logfire

---

## Architecture

```
SUPERVISOR AGENT
│   Manages flow, handles failures, routes between agents
│   Does NOT analyze — only orchestrates
│
├── Per competitor (sequential):
│   ├── SCRAPER AGENT (features, pricing, docs, changelog)
│   │   Autonomous — handles failures, tries alternate sources
│   │   Output: structured competitor profile
│   │
│   ├── SENTIMENT AGENT (G2, Reddit, HN)
│   │   Separate — can fail without blocking the scraper
│   │   Output: praise/complaints/switching reasons
│   │
│   └── COMPARISON AGENT (single structured LLM call)
│       Input: profile + Neatlogs facts + taxonomy
│       Output: mapped features per taxonomy category
│       Flags: "found feature outside taxonomy: [X]"
│
├── After all competitors:
│   ├── RECONCILIATION AGENT
│   │   Input: all comparison reports at once
│   │   Task: verify consistency per taxonomy category
│   │   Adds new taxonomy entries from flagged items
│   │   Output: clean matrix + inconsistency log
│   │
│   └── STRATEGIST AGENT
│       Input: matrix + all sentiment + Neatlogs positioning
│       Output: prioritized recommendations (BUILD / SKIP / DOUBLE DOWN)
│       With reasoning: competitor count, user demand, strategic fit
│
└── DIFF (code, not agent — deterministic)
    Compare this week's matrix JSON to last week's
    Output: changes file for n8n → Slack alert
```

---

## Shared Feature Taxonomy

Base categories (extensible — agents can flag new ones):

1. **Tracing** — span capture, visualization, timeline, span tree
2. **Prompt Management** — versioning, playground, rollback, labels
3. **Evaluations** — automated evals, human evals, custom forms, scoring
4. **Collaboration** — comments, sharing, non-engineer access, @mentions
5. **Detections/Alerts** — automated rules, notifications, flagging
6. **AI-powered Analysis** — root cause, search, investigation, explanation
7. **Fix Generation** — triage, suggestions, PR creation, coding agent dispatch
8. **Integrations** — framework support, tool connections, exports
9. **Pricing Model** — free tier, per-event, seats, enterprise
10. **Self-hosting** — open-source, on-prem, cloud-only
11. **Data Import/Export** — migration from other tools, data portability
12. **Guardrails/Safety** — content filtering, PII detection, output validation

---

## Output Files

```
output/
├── competitors/
│   ├── langfuse.md          # Full profile (features, pricing, sentiment)
│   ├── langsmith.md
│   ├── agentops.md
│   └── ... (one per competitor)
├── matrix.csv               # Feature comparison (all competitors × taxonomy)
├── matrix.json              # Same data, versioned for weekly diff
├── product_gaps.md          # Prioritized gaps with BUILD/SKIP/DOUBLE DOWN
├── content_gaps.md          # Topics to write about (feeds blog agent)
├── sentiment_summary.md     # What users love/hate per competitor
└── weekly_diff.md           # What changed since last run (for Slack alert)
```

---

## Strategist Recommendation Format

Per gap:
```
## [Feature/Capability Name]

**Verdict:** BUILD / SKIP / DOUBLE DOWN / MONITOR

**Competitors who have it:** Langfuse, LangSmith, Arize (3/12)
**User demand signal:** Reddit posts asking for it (X threads), G2 reviews mentioning it
**Strategic fit:** Does it align with our "collaboration + intelligence layer" positioning?
**Effort estimate:** Low / Medium / High
**Reasoning:** [Why this verdict]
```

---

## Key Design Decisions

1. **Scraper + Sentiment are separate agents** — sentiment sources (G2, Reddit) are less reliable and can fail without blocking feature analysis.

2. **Comparison Agent is a single LLM call, not a full agent loop** — saves time/cost. The taxonomy makes it structured enough that one call suffices.

3. **Taxonomy is extensible** — agents flag features that don't fit existing categories. Reconciliation Agent adds new categories when multiple competitors have the same unfitted feature.

4. **Weekly diff is code, not an agent** — deterministic JSON comparison doesn't need LLM judgment. Just detect additions/removals in the matrix.

5. **One competitor at a time** — keeps context manageable. Reconciliation handles cross-competitor consistency after all are processed.

6. **Reconciliation Agent uses a checklist approach** — "For each taxonomy category, list which competitors have it. Flag any where confidence < 80%." Structured, not open-ended.

---

## Build Order

### Phase 1: Test Scrapers (NEXT)
- [ ] Test scraping features/pricing pages for 3-4 competitors
- [ ] Test G2 reviews via Apify
- [ ] Test Reddit/HN sentiment search
- [ ] Identify which sources work, which need alternatives
- [ ] Determine data quality per source

### Phase 2: Build Core System
- [ ] Scraper Agent (handles failures, tries alternates)
- [ ] Sentiment Agent (G2 + Reddit + HN)
- [ ] Comparison Agent (taxonomy mapping)
- [ ] Reconciliation Agent (consistency check)
- [ ] Strategist Agent (recommendations)
- [ ] Supervisor Agent (orchestration)
- [ ] Output generation (markdown + CSV + JSON)

### Phase 3: Weekly Run + Diff
- [ ] Store matrix.json per run (versioned by date)
- [ ] Build diff logic (code, not agent)
- [ ] Format diff output for n8n webhook → Slack

### Phase 4: Integration
- [ ] Content gaps feed into blog agent
- [ ] Product gaps formatted for product team
- [ ] Dashboard (future — once data shape is stable)

---

## Rate Limit Considerations

- **Gemini free tier:** 15 RPM. With 12 competitors × ~5 LLM calls each = 60 calls + reconciliation + strategy = ~70 total. At 15 RPM with 2s delays = ~10 minutes.
- **Reddit:** 5s between requests, retry on 429
- **Apify (G2):** Check actor cost/limits before committing
- **Competitor websites:** Respectful scraping, 2-3s between requests per domain
- **OTEL export:** 30s timeout, batch spans to avoid staging 429s

---

## Risks & Mitigations

| Risk | Mitigation |
|---|---|
| Competitor pages change structure | Scraper tries multiple selectors, falls back to full-page text extraction |
| G2 has no reviews for smaller competitors | Mark as "insufficient data" — don't guess |
| Feature naming differs across competitors | Taxonomy + Reconciliation Agent handles this |
| Context overflow on Reconciliation | Structured checklist approach, not open-ended |
| Fabricated analysis | Strategist only recommends based on counted evidence (X/12 have it, Y Reddit threads ask) |
| Scraping blocked | Rotate user agents, use Apify for protected sites, cache results |

---

*Ready to test scrapers. Then build.*
