# Scraping Test Results — June 27, 2026

## Summary

Tested scraping landing pages, pricing, docs, and llms.txt for 3 competitors. Results:

### What Works Well:
- **llms.txt** — Langfuse has this and it's a goldmine (full page index, all integrations). Others don't have it yet.
- **Pricing pages** — all render cleanly, full tier details extractable
- **Landing pages** — positioning, hero copy, features, social proof all extractable
- **Docs overview pages** — feature descriptions and capabilities
- **Sitemaps** — Braintrust and Galileo have rich sitemaps. Langfuse's sitemap 404s but llms.txt compensates.

### What Needs Work:
- **Helicone's sitemap** is mostly model comparison pages (1000+ programmatic URLs), not features
- **Langfuse landing page** returned 404 on the root URL — need to use /docs instead
- **G2 reviews** — not tested yet, need Apify actor
- **Changelogs** — not all competitors have public changelogs

---

## Langfuse

**Positioning:** "Open-source AI engineering platform" — collaborative debugging, analysis, iteration for LLM applications

**Three pillars:** Observability, Prompt Management, Evaluation

**Pricing:**
- Hobby (Free): $0, 50k units/mo, 30 days retention, 2 users
- Core: $29/mo, 100k units, 90 days, unlimited users
- Pro: $199/mo, 100k units, 3 years, SOC2/ISO/HIPAA
- Enterprise: $2,499/mo, custom everything

**Integrations:** 119 total across frameworks (55), model providers (28), gateways (8), no-code (10), dev tools (9), analytics (4), other (5)

**Key feature areas (from docs):**
- Observability: tracing, agent graphs, comments, sessions, multi-modality, cost tracking, distributed tracing
- Prompt Management: versioning, A/B testing, playground, GitHub integration, variables, composability
- Evaluation: LLM-as-judge, code evaluators, annotation queues, experiments, datasets
- Metrics: custom dashboards, metrics API, monitors
- Administration: SSO, RBAC, SCIM, audit logs, data retention

**Gaps vs Neatlogs:**
- Has comments feature (like us)
- Has agent graphs (we don't explicitly have this)
- No AI-powered investigation/search (we have AI Search)
- No triage/fix suggestions (we have Triage)
- No automated detections with rules (we have Detections)
- More integrations (119 vs ours)
- Self-hostable (we're cloud-only?)
- Open-source (we're not fully open-source — SDK is MIT but platform isn't)

---

## Helicone

**Positioning:** "Build Reliable AI Apps" — "open-source LLM observability and monitoring platform for developers"

**Key features:** Dashboard, Requests, Segments, Sessions, Users, HQL (query language), Prompts, Datasets, Playground, Rate Limits, Alerts

**Social proof:** Y Combinator, 5.8K GitHub stars, Product of the Day

**Pricing:** Need to scrape separately

**Differentiator:** AI Gateway (routes requests) + observability. More of a proxy/gateway tool than a debugging workspace.

**Gaps vs Neatlogs:**
- Gateway/proxy functionality (we don't have this)
- Rate limiting built-in (we don't)
- HQL query language (we have AI Search instead)
- No collaboration features visible
- No triage/fix suggestions
- No detections with semantic classifiers

---

## Braintrust

**Positioning:** "Ship quality AI at scale" — surface patterns, turn into evals, improve quality

**Key features:** Observability, Evals (prompt engineering, datasets, scoring), Automation (Topics, online scoring, quality gates)

**Social proof:** Vercel, Notion, Dropbox, Coursera, Graphite

**Pricing:**
- Starter (Free): $0, $10 credits, 1GB data, 10k scores, 14-day retention, unlimited users
- Pro: $249/mo, $249 credits, 5GB, 50k scores, 30-day retention
- Enterprise: Custom, on-prem available

**Differentiator:** Eval-first platform. "Brainstore" database optimized for AI traces. "Loop agent" for automated optimization. Strong enterprise customer base.

**Gaps vs Neatlogs:**
- "Loop agent" automated optimization (we don't have this)
- "Topics" pattern discovery (we don't)
- "Quality gates" in CI/CD (we don't)
- Enterprise deployment options (on-prem)
- No collaboration/comments visible
- No AI Search equivalent
- No Triage/fix suggestions
- Eval-focused vs our debugging-focused positioning

---

## Next Steps

1. [ ] Scrape remaining 9 competitors (landing + pricing + features)
2. [ ] Test G2 scraping via Apify
3. [ ] Test Reddit/HN sentiment searches per competitor
4. [ ] Build the actual multi-agent system
5. [ ] First full run: all 12 competitors → feature matrix → product gaps → recommendations
