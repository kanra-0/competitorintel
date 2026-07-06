# Competitor Intelligence Systems

Two LangGraph multi-agent systems for competitive intelligence at Neatlogs.

## 1. Competitive Intel (`competitive-intel/`)

Multi-agent system that deep-profiles 16 competitors with a 3-layer output pipeline:
- **Scraper Agent** — scrapes landing pages, pricing, features, changelogs, GitHub issues/discussions, HN/Reddit sentiment
- **Sentiment Agent** — analyzes community sentiment per competitor
- **Profiler Agent** — generates structured competitor profiles
- **Reconciliation Agent** — deduplicates and merges findings
- **Strategist Agent** — produces battlecards, recommendations, content gaps

Includes a Next.js dashboard (`competitive-intel/dashboard/`) for visualizing the output.

### Run
```bash
cd competitive-intel
pip install -r requirements.txt
cp .env.example .env  # add GEMINI_API_KEY
python run.py
```

## 2. Blog Content Agent (`blog-agent/`)

Multi-agent system that identifies content gaps and generates structured briefs:
- **Discovery Agent** — scrapes competitor blogs, identifies missing topics
- **Research Agent** — gathers context and data for each topic
- **Brief Generator** — produces structured briefs with SEO/AEO checklists

### Run
```bash
cd blog-agent
pip install -r requirements.txt
cp .env.example .env  # add GEMINI_API_KEY
python run_briefs.py
```

## Stack
- LangGraph (StateGraph, conditional edges, loops)
- Gemini 2.5 Flash (via langchain-google-genai)
- Playwright / BeautifulSoup for scraping
- Next.js 16 for dashboard
