"""Competitive Intelligence System — Multi-agent LangGraph implementation.

Foundation layer: deep profiling of each competitor producing three-layer output:
  1. Raw data (features, pricing, integrations, sentiment, changelog)
  2. Narrative (positioning, enemy, core difference, "is this you?", honest concession)
  3. Comparison (feature-by-feature vs Neatlogs, where they win, where we win)

Architecture:
  SUPERVISOR orchestrates per-competitor:
    SCRAPER AGENT → thorough data gathering (landing, pricing, features, docs, integrations, llms.txt)
    SENTIMENT AGENT → user opinions (GitHub issues/discussions, HN)
    PROFILER AGENT → produces the full three-layer deep profile

  After all competitors:
    RECONCILIATION AGENT → standardizes the matrix, catches inconsistencies
    STRATEGIST AGENT → recommendations + content gaps + narrative material

Instrumented with Neatlogs.
"""

import os
import sys
import json
import time
from typing import TypedDict
from pathlib import Path
from datetime import datetime, timezone

from dotenv import load_dotenv
load_dotenv()

os.environ.setdefault("PYTHONIOENCODING", "utf-8")
os.environ.setdefault("OTEL_EXPORTER_OTLP_TIMEOUT", "30000")
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import neatlogs

neatlogs.init(
    api_key=os.getenv("NEATLOGS_API_KEY"),
    workflow_name="competitive-intelligence",
    instrumentations=["langchain"],
    tags=["competitive-intel", "multi-agent", "deep-profile"],
    debug=False,
)

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage
from langgraph.graph import StateGraph, END

from tools import (
    ALL_TOOLS, scrape_landing_page, scrape_pricing_page, scrape_features_page,
    scrape_changelog, scrape_github_issues, scrape_github_discussions,
    search_hn_sentiment, search_reddit_sentiment, save_competitor_report,
    save_feature_matrix,
)
from config import COMPETITORS, FEATURE_TAXONOMY, NEATLOGS_FEATURES, GITHUB_REPOS

_handler = neatlogs.langchain_handler()

llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    google_api_key=os.getenv("GEMINI_API_KEY"),
    temperature=0.2,
)

llm_with_tools = llm.bind_tools(ALL_TOOLS)

OUTPUT_DIR = Path(__file__).parent / "output"


# --- State ---

class IntelState(TypedDict):
    competitors_to_process: list[str]
    current_competitor: str
    scraper_data: dict
    sentiment_data: dict
    profiles: dict              # Full three-layer profiles per competitor
    reconciled_matrix: dict
    recommendations: list[dict]
    content_gaps: list[dict]
    completed: list[str]
    errors: list[str]


# --- Agent Prompts ---

SCRAPER_SYSTEM = """You are a thorough research agent. For the given competitor, scrape ALL available pages:

1. Landing page — positioning, hero copy, tagline, who they say it's for, social proof, CTA copy
2. Pricing page — every tier, every limit, every add-on, free tier details
3. Features/docs — full capability list, not categories but specifics
4. Changelog — what they shipped recently (last 3 months if available)

Use ALL relevant scraping tools. If one URL fails, try alternatives.

CRITICAL OUTPUT FORMAT — After gathering raw data, you MUST synthesize it into a STRUCTURED summary under 3000 words:
- Positioning: [their one-liner, enemy, buyer — 3-5 sentences]
- Features: [bullet list of every capability with specifics — what it does, not marketing copy]
- Pricing: [each tier with price, limits, what's included]
- Integrations: [complete list]
- Infrastructure: [self-host? open-source? compliance?]
- Recent activity: [what they shipped recently]

Do NOT dump raw HTML or raw page text. SYNTHESIZE into structured bullets. If a page returns garbage HTML, extract the useful information and discard the rest."""

SENTIMENT_SYSTEM = """You are a user sentiment analyst. For the given competitor, gather what REAL USERS say:

1. GitHub Issues — bugs, feature requests, most upvoted pain points (these show what's broken/missing)
2. GitHub Discussions — community questions, ideas, support needs
3. Hacker News — developer discourse, opinions, praise, criticism

For each source, extract:
- WHAT USERS LOVE — specific features/aspects praised, with evidence
- WHAT USERS HATE — specific complaints, bugs, limitations, with evidence
- WHAT USERS WANT — feature requests with upvote counts (demand signal)
- WHY USERS SWITCH — reasons people leave or consider leaving
- NOTABLE QUOTES — specific user statements that capture sentiment

Be factual. Cite the source (GitHub issue #, HN comment). Don't interpret — report what users actually said."""

PROFILER_SYSTEM = f"""You are a competitive intelligence analyst producing a deep profile for a competitor. You've been given scraped data and sentiment data. Produce a THREE-LAYER profile:

## LAYER 1: RAW DATA (for product team)
Enumerate everything factual:
- Every feature with specifics (not "has tracing" but "traces show hierarchical span tree with X, Y, Z")
- Complete pricing breakdown
- Full integration list
- Infrastructure details (self-host? open-source? compliance?)
- Recent shipping activity (what they launched recently)
- User demand signals (most upvoted GitHub issues = what users want them to build)

## LAYER 2: NARRATIVE (for marketing/comparison pages)
- Their positioning: how they describe themselves (exact language)
- Their enemy: what problem they name as the villain
- Their hero promise: what they claim to solve
- Their buyer: who they say they're for
- "Is this you?" scenario: the specific frustration that makes someone outgrow them (from sentiment data — real user pain)
- Core difference from Neatlogs: what makes us fundamentally different (not just features — worldview)
- Honest concession: what they genuinely do better than us (be specific and honest)
- When they're the better choice: specific buyer scenarios where they win

## LAYER 3: COMPARISON (feature-by-feature vs Neatlogs)
For each feature taxonomy category, state:
- What THEY have (specific)
- What NEATLOGS has (specific)
- Who wins and why
- Timestamp this comparison

FEATURE TAXONOMY:
{json.dumps(FEATURE_TAXONOMY, indent=2)}

NEATLOGS FEATURES (our baseline — compare against this):
{json.dumps(NEATLOGS_FEATURES, indent=2)}

CRITICAL RULES:
- Be SPECIFIC. "They have good tracing" is useless. "Their tracing captures LLM calls, tool invocations, and retriever steps as a hierarchical span tree with cost/latency per span" is useful.
- Be HONEST. If they're better at something, say it clearly. Dishonest comparisons destroy credibility.
- CITE EVIDENCE. When you say "users complain about X" — reference the GitHub issue or HN thread.
- Don't fabricate. If you don't have data for something, say "insufficient data" not a guess.

Output as a complete markdown document with all three layers clearly sectioned."""

RECONCILIATION_SYSTEM = f"""You are a quality analyst. You've received deep profiles for multiple competitors. Your job:

1. BUILD A CONSISTENT FEATURE MATRIX — for each taxonomy category, list what each competitor has. Use the same standard across all.

2. CHECK FOR INCONSISTENCIES — same feature described differently across competitors? Same terminology meaning different things? Flag and fix.

3. IDENTIFY PATTERNS — what do MOST competitors have that we don't? What do we have that NOBODY else does?

4. PROPOSE NEW CATEGORIES — if multiple competitors have something that doesn't fit the taxonomy, propose a new category.

FEATURE TAXONOMY:
{json.dumps(FEATURE_TAXONOMY, indent=2)}

Output JSON:
{{
  "matrix": {{
    "category_name": {{
      "competitor_name": {{
        "has": true/false/"partial",
        "specifics": "what exactly they offer",
        "vs_neatlogs": "they_win/we_win/equal/they_lack/we_lack"
      }}
    }}
  }},
  "patterns": {{
    "most_competitors_have_we_dont": ["list with counts"],
    "we_have_nobody_else_does": ["list"],
    "emerging_trends": ["things 2-3 competitors just shipped"]
  }},
  "inconsistencies_fixed": ["what you corrected"],
  "new_categories": ["proposed additions with reasoning"]
}}"""

STRATEGIST_SYSTEM = f"""You are a product and content strategist. Given the full competitive landscape (feature matrix + sentiment across all competitors), produce THREE outputs:

## OUTPUT 1: PRODUCT RECOMMENDATIONS
For each significant gap or advantage, recommend:
- **BUILD** — X/12 competitors have it + users demand it + fits our positioning
- **SKIP** — few have it / users don't ask / contradicts our positioning
- **DOUBLE DOWN** — it's our moat, invest more
- **MONITOR** — emerging, too early to commit

Include: competitor count, user demand evidence, strategic fit reasoning, effort estimate.

## OUTPUT 2: CONTENT GAPS
Topics we should write about based on what competitors cover that we don't. For each:
- Topic title
- Which competitors cover it
- Our unique angle
- Priority (1-5)
- Type (conceptual/comparison/tutorial/educational)

## OUTPUT 3: NARRATIVE MATERIAL (for comparison pages)
For each competitor, provide:
- The one-sentence core difference ("Langfuse is X, Neatlogs is Y")
- The "is this you?" frustration scenario (from sentiment)
- The honest concession (where they genuinely win)
- When they're the better choice (specific buyer scenario)

NEATLOGS POSITIONING: Collaborative debugging workspace for AI agent teams. The single shared record of what your agent actually did, where RCA/fixes/evidence are autogenerated + the team agrees on what happened and what to change. Engineers + domain experts + PMs see the same trace. Not engineer-only, not automate-out — human understanding that becomes the fix.

Output as JSON with three top-level keys: "product_recommendations", "content_gaps", "narrative_material"."""


# --- Agent Functions ---

def run_scraper(competitor: str) -> str:
    """Run thorough scraping for one competitor."""
    print(f"    [SCRAPER] Gathering all data for {competitor}...")

    messages = [
        SystemMessage(content=SCRAPER_SYSTEM),
        HumanMessage(content=f"Thoroughly scrape competitor: {competitor}. Use scrape_landing_page, scrape_pricing_page, scrape_features_page, and scrape_changelog. Get everything."),
    ]

    for _ in range(10):
        time.sleep(2)
        response = llm_with_tools.invoke(messages, config={"callbacks": [_handler]})
        if not response.tool_calls:
            break
        messages.append(response)
        for tc in response.tool_calls:
            tool_map = {
                "scrape_landing_page": scrape_landing_page,
                "scrape_pricing_page": scrape_pricing_page,
                "scrape_features_page": scrape_features_page,
                "scrape_changelog": scrape_changelog,
            }
            if tc["name"] in tool_map:
                result = tool_map[tc["name"]].invoke(tc["args"])
                print(f"      {tc['name']}({tc['args'].get('competitor', '')})")
            else:
                result = json.dumps({"error": f"Tool not available: {tc['name']}"})
            messages.append(ToolMessage(content=result, tool_call_id=tc["id"]))

    content = response.content if hasattr(response, "content") else str(response)
    if isinstance(content, list):
        content = "\n".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)
    print(f"      Scraper done ({len(content.split())} words)")
    return content


def run_sentiment(competitor: str) -> str:
    """Run sentiment gathering for one competitor."""
    print(f"    [SENTIMENT] Gathering user opinions for {competitor}...")

    has_github = competitor in GITHUB_REPOS
    tools_hint = "Use scrape_github_issues and search_hn_sentiment."
    if has_github:
        tools_hint = "Use scrape_github_issues, scrape_github_discussions, and search_hn_sentiment."

    messages = [
        SystemMessage(content=SENTIMENT_SYSTEM),
        HumanMessage(content=f"Gather user sentiment for: {competitor}. {tools_hint}"),
    ]

    for _ in range(8):
        time.sleep(2)
        response = llm_with_tools.invoke(messages, config={"callbacks": [_handler]})
        if not response.tool_calls:
            break
        messages.append(response)
        for tc in response.tool_calls:
            tool_map = {
                "scrape_github_issues": scrape_github_issues,
                "scrape_github_discussions": scrape_github_discussions,
                "search_hn_sentiment": search_hn_sentiment,
                "search_reddit_sentiment": search_reddit_sentiment,
            }
            if tc["name"] in tool_map:
                result = tool_map[tc["name"]].invoke(tc["args"])
                print(f"      {tc['name']}({tc['args'].get('competitor', '')})")
            else:
                result = json.dumps({"error": f"Tool not available"})
            messages.append(ToolMessage(content=result, tool_call_id=tc["id"]))

    content = response.content if hasattr(response, "content") else str(response)
    if isinstance(content, list):
        content = "\n".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)
    print(f"      Sentiment done ({len(content.split())} words)")
    return content


def run_profiler(competitor: str, scraper_data: str, sentiment_data: str) -> str:
    """Produce the full three-layer deep profile + structured JSON for the dashboard."""
    print(f"    [PROFILER] Building deep profile for {competitor}...")

    # Cap inputs to prevent bloat
    scraper_input = scraper_data[:6000] if len(scraper_data) > 6000 else scraper_data
    sentiment_input = sentiment_data[:4000] if len(sentiment_data) > 4000 else sentiment_data

    messages = [
        SystemMessage(content=PROFILER_SYSTEM),
        HumanMessage(content=f"""Produce a complete three-layer deep profile for: {competitor}

SCRAPED DATA:
{scraper_input}

USER SENTIMENT:
{sentiment_input}

Generate the full profile with all three layers (Raw Data, Narrative, Comparison). Be thorough and specific. Keep total output under 4000 words — be dense, not verbose."""),
    ]

    time.sleep(2)
    response = llm.invoke(messages, config={"callbacks": [_handler]})
    content = response.content if hasattr(response, "content") else str(response)
    if isinstance(content, list):
        content = "\n".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)

    # Save markdown profile
    competitor_dir = OUTPUT_DIR / "competitors"
    competitor_dir.mkdir(parents=True, exist_ok=True)

    header = f"""---
competitor: {competitor}
generated_at: {datetime.now(timezone.utc).isoformat()}
status: foundation_layer
---

"""
    (competitor_dir / f"{competitor}.md").write_text(header + content, encoding="utf-8")

    # Generate structured JSON for the dashboard
    print(f"    [PROFILER] Generating dashboard JSON for {competitor}...")
    time.sleep(2)

    json_messages = [
        SystemMessage(content=f"""Convert this competitor profile into structured JSON for a dashboard. Output ONLY valid JSON, no markdown.

Structure:
{{
  "name": "{competitor}",
  "display_name": "Display Name",
  "one_liner": "Their positioning in one sentence",
  "positioning": {{
    "hero": "Their hero headline",
    "enemy": "What they say the problem is",
    "buyer": "Who they say they're for",
    "worldview": "engineer_instruments / self_improvement_loop / ai_native_infra"
  }},
  "pricing": {{
    "free_tier": {{"price": "$0", "limits": "summary of limits"}},
    "paid_tiers": [{{"name": "tier name", "price": "$X/mo", "limits": "summary"}}],
    "enterprise": true/false
  }},
  "features": {{
    "tracing": {{"has": true/false/"partial", "vs_neatlogs": "they_win/we_win/equal/they_lack/we_lack", "detail": "1 sentence"}},
    "prompt_management": {{"has": true/false/"partial", "vs_neatlogs": "...", "detail": "..."}},
    "evaluations": {{"has": true/false/"partial", "vs_neatlogs": "...", "detail": "..."}},
    "collaboration": {{"has": true/false/"partial", "vs_neatlogs": "...", "detail": "..."}},
    "detections_alerts": {{"has": true/false/"partial", "vs_neatlogs": "...", "detail": "..."}},
    "ai_analysis": {{"has": true/false/"partial", "vs_neatlogs": "...", "detail": "..."}},
    "fix_generation": {{"has": true/false/"partial", "vs_neatlogs": "...", "detail": "..."}},
    "integrations": {{"has": true/false/"partial", "vs_neatlogs": "...", "detail": "..."}},
    "self_hosting": {{"has": true/false/"partial", "vs_neatlogs": "...", "detail": "..."}},
    "cost_tracking": {{"has": true/false/"partial", "vs_neatlogs": "...", "detail": "..."}},
    "gateway_proxy": {{"has": true/false/"partial", "vs_neatlogs": "...", "detail": "..."}}
  }},
  "sentiment": {{
    "praise": ["top 3 things users love"],
    "complaints": ["top 3 things users hate"],
    "requests": ["top 3 feature requests with demand signal"]
  }},
  "narrative": {{
    "is_this_you": "The frustration scenario that makes someone outgrow them",
    "honest_concession": "What they genuinely do better than Neatlogs",
    "when_they_win": "Specific buyer scenario where they're the better choice",
    "core_difference": "One sentence: They are X, Neatlogs is Y"
  }},
  "metadata": {{
    "last_updated": "{datetime.now(timezone.utc).isoformat()}",
    "github_stars": null,
    "funding": "amount or status if known",
    "founded": "year if known",
    "threat_level": "high/medium/low"
  }}
}}"""),
        HumanMessage(content=f"Convert this profile to JSON:\n\n{content[:5000]}"),
    ]

    json_response = llm.invoke(json_messages, config={"callbacks": [_handler]})
    json_content = json_response.content if hasattr(json_response, "content") else str(json_response)
    if isinstance(json_content, list):
        json_content = "\n".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in json_content)

    # Parse and save JSON
    try:
        if "```json" in json_content:
            json_content = json_content.split("```json")[1].split("```")[0]
        elif "```" in json_content:
            json_content = json_content.split("```")[1].split("```")[0]
        competitor_json = json.loads(json_content)
    except (json.JSONDecodeError, IndexError):
        competitor_json = {"name": competitor, "parse_error": True, "raw": json_content[:500]}

    json_dir = OUTPUT_DIR / "dashboard"
    json_dir.mkdir(parents=True, exist_ok=True)
    (json_dir / f"{competitor}.json").write_text(json.dumps(competitor_json, indent=2), encoding="utf-8")

    print(f"      Profile saved ({len(content.split())} words) + dashboard JSON")
    return content


# --- Graph Nodes ---

def process_competitor_node(state: IntelState) -> IntelState:
    """Process one competitor: scrape → sentiment → profile."""
    competitors_left = list(state.get("competitors_to_process", []))
    if not competitors_left:
        return state

    competitor = competitors_left.pop(0)
    total = len(state.get("completed", [])) + len(competitors_left) + 1
    current_num = len(state.get("completed", [])) + 1
    print(f"\n  [{current_num}/{total}] Processing: {competitor}")
    print(f"  {'='*50}")

    errors = list(state.get("errors", []))
    profiles = dict(state.get("profiles", {}))
    scraper_results = dict(state.get("scraper_data", {}))
    sentiment_results = dict(state.get("sentiment_data", {}))
    completed = list(state.get("completed", []))

    try:
        # Step 1: Scrape
        scraper_output = run_scraper(competitor)
        scraper_results[competitor] = scraper_output

        # Step 2: Sentiment
        sentiment_output = run_sentiment(competitor)
        sentiment_results[competitor] = sentiment_output

        # Step 3: Profile (three-layer)
        profile = run_profiler(competitor, scraper_output, sentiment_output)
        profiles[competitor] = profile

        completed.append(competitor)
        print(f"  [{competitor}] ✓ Complete")

    except Exception as e:
        error_msg = f"{competitor}: {str(e)[:200]}"
        errors.append(error_msg)
        print(f"  [{competitor}] ✗ ERROR: {str(e)[:100]}")

    return {
        **state,
        "competitors_to_process": competitors_left,
        "current_competitor": competitor,
        "scraper_data": scraper_results,
        "sentiment_data": sentiment_results,
        "profiles": profiles,
        "completed": completed,
        "errors": errors,
    }


def reconciliation_node(state: IntelState) -> IntelState:
    """Reconcile all profiles into a consistent matrix."""
    print(f"\n  [RECONCILIATION] Building matrix from {len(state.get('completed', []))} competitor profiles...")

    # Collect all profiles (truncated to fit context)
    all_profiles = {}
    for comp, profile in state.get("profiles", {}).items():
        all_profiles[comp] = profile[:3000]  # Truncate per competitor to fit

    messages = [
        SystemMessage(content=RECONCILIATION_SYSTEM),
        HumanMessage(content=f"Build a consistent feature matrix from these profiles:\n\n{json.dumps(all_profiles, indent=2)[:15000]}"),
    ]

    time.sleep(2)
    response = llm.invoke(messages, config={"callbacks": [_handler]})
    content = response.content if hasattr(response, "content") else str(response)
    if isinstance(content, list):
        content = "\n".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)

    try:
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]
        matrix = json.loads(content)
    except (json.JSONDecodeError, IndexError):
        matrix = {"raw": content, "parse_error": True}

    # Save matrix
    save_feature_matrix.invoke({"matrix_content": json.dumps(matrix, indent=2)})
    print(f"  [RECONCILIATION] Matrix saved.")

    return {**state, "reconciled_matrix": matrix}


def strategist_node(state: IntelState) -> IntelState:
    """Generate recommendations, content gaps, and narrative material."""
    print(f"\n  [STRATEGIST] Generating strategic output...")

    matrix = json.dumps(state.get("reconciled_matrix", {}), indent=2)
    # Summarize sentiment per competitor
    sentiment_summary = {}
    for comp, sent in state.get("sentiment_data", {}).items():
        sentiment_summary[comp] = sent[:800]

    messages = [
        SystemMessage(content=STRATEGIST_SYSTEM),
        HumanMessage(content=f"""Full competitive landscape:

FEATURE MATRIX:
{matrix[:10000]}

SENTIMENT PER COMPETITOR:
{json.dumps(sentiment_summary, indent=2)[:8000]}

Competitors analyzed: {', '.join(state.get('completed', []))}

Produce all three outputs: product_recommendations, content_gaps, narrative_material."""),
    ]

    time.sleep(2)
    response = llm.invoke(messages, config={"callbacks": [_handler]})
    content = response.content if hasattr(response, "content") else str(response)
    if isinstance(content, list):
        content = "\n".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)

    try:
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]
        strategic_output = json.loads(content)
    except (json.JSONDecodeError, IndexError):
        strategic_output = {"raw": content, "parse_error": True}

    # Save outputs
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUTPUT_DIR / "recommendations.json").write_text(
        json.dumps(strategic_output.get("product_recommendations", []), indent=2), encoding="utf-8"
    )
    (OUTPUT_DIR / "content_gaps.json").write_text(
        json.dumps(strategic_output.get("content_gaps", []), indent=2), encoding="utf-8"
    )
    (OUTPUT_DIR / "narrative_material.json").write_text(
        json.dumps(strategic_output.get("narrative_material", {}), indent=2), encoding="utf-8"
    )

    print(f"  [STRATEGIST] Output saved:")
    print(f"    - recommendations.json")
    print(f"    - content_gaps.json")
    print(f"    - narrative_material.json")

    # Generate dashboard summary
    recs = strategic_output.get("product_recommendations", [])
    gaps = strategic_output.get("content_gaps", [])
    build_count = sum(1 for r in recs if isinstance(r, dict) and r.get("verdict") == "BUILD")
    skip_count = sum(1 for r in recs if isinstance(r, dict) and r.get("verdict") == "SKIP")
    double_down_count = sum(1 for r in recs if isinstance(r, dict) and r.get("verdict") == "DOUBLE DOWN")
    monitor_count = sum(1 for r in recs if isinstance(r, dict) and r.get("verdict") == "MONITOR")

    summary = {
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "competitors_analyzed": len(state.get("completed", [])),
        "competitors_list": state.get("completed", []),
        "errors": state.get("errors", []),
        "recommendations_summary": {
            "total": len(recs),
            "build": build_count,
            "skip": skip_count,
            "double_down": double_down_count,
            "monitor": monitor_count,
        },
        "content_gaps_count": len(gaps),
        "moats": [r.get("category") for r in recs if isinstance(r, dict) and r.get("verdict") == "DOUBLE DOWN"],
        "urgent_gaps": [r.get("category") for r in recs if isinstance(r, dict) and r.get("verdict") == "BUILD"][:5],
    }

    dashboard_dir = OUTPUT_DIR / "dashboard"
    dashboard_dir.mkdir(parents=True, exist_ok=True)
    (dashboard_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"    - dashboard/summary.json")

    return {
        **state,
        "recommendations": recs,
        "content_gaps": gaps,
    }


def should_continue(state: IntelState) -> str:
    """Check if more competitors to process."""
    if state.get("competitors_to_process"):
        return "process"
    return "reconcile"


# --- Build Graph ---

def build_graph():
    graph = StateGraph(IntelState)

    graph.add_node("process", process_competitor_node)
    graph.add_node("reconcile", reconciliation_node)
    graph.add_node("strategist", strategist_node)

    graph.set_entry_point("process")
    graph.add_conditional_edges("process", should_continue, {"process": "process", "reconcile": "reconcile"})
    graph.add_edge("reconcile", "strategist")
    graph.add_edge("strategist", END)

    return graph.compile()


app = build_graph()
