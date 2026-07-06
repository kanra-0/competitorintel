"""Generate Blog Briefs — actionable outlines for human writers.

Outputs structured briefs with:
- Topic + metadata
- Proposed structure (H1, H2s, FAQ)
- Key points per section
- Competitor coverage analysis
- Neatlogs angle
- Real examples needed (human supplies)
- Stats/citations to find (human verifies)
- Product claims to verify
- SEO requirements

Usage:
    python run_briefs.py              # Generate briefs for all topics
    python run_briefs.py --topics 3   # Limit to 3 briefs
"""

import sys
import os
import json
import time
import argparse
from pathlib import Path
from datetime import datetime, timezone

os.environ.setdefault("PYTHONIOENCODING", "utf-8")
os.environ.setdefault("OTEL_EXPORTER_OTLP_TIMEOUT", "30000")
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from dotenv import load_dotenv
load_dotenv()

import neatlogs
neatlogs.init(
    api_key=os.getenv("NEATLOGS_API_KEY"),
    workflow_name="blog-brief-generator",
    instrumentations=["langchain"],
    tags=["content", "blog", "briefs", "seo"],
    debug=False,
)

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage
from tools import scrape_competitor_blog, scrape_post_content, search_topic_landscape
from config import NEATLOGS_PRODUCT_FACTS, NEATLOGS_DIFFERENTIATORS, COMPETITOR_BLOGS

_handler = neatlogs.langchain_handler()

llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    google_api_key=os.getenv("GEMINI_API_KEY"),
    temperature=0.3,
)

ALL_TOOLS = [scrape_competitor_blog, scrape_post_content, search_topic_landscape]
llm_with_tools = llm.bind_tools(ALL_TOOLS)

OUTPUT_DIR = Path(__file__).parent / "output" / "briefs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# --- Prompts ---

DISCOVERY_SYSTEM = f"""You are a content strategist for Neatlogs, an AI agent observability platform.

Analyze competitor blogs to find the TOP topics Neatlogs should write about. Neatlogs has NO blog yet — everything is a gap.

COMPETITORS: {', '.join(COMPETITOR_BLOGS.keys())}

Use scrape_competitor_blog to pull post titles from at least 4-5 competitors.

Prioritize topics by:
1. CATEGORY-DEFINING (definitions, "what is X") — wins LLM citation layer
2. COMPARISON ("X vs Y", "alternatives") — highest conversion
3. TUTORIAL ("how to debug X") — long-tail traffic
4. EDUCATIONAL ("complete guide to X") — authority building

NEATLOGS' UNIQUE ANGLES:
{chr(10).join(f'- {d}' for d in NEATLOGS_DIFFERENTIATORS)}

For each topic return JSON with: title, type, target_keywords, angle, priority (1-5), competitor_coverage (who wrote what on this topic)."""

RESEARCH_SYSTEM = """You are a research agent preparing a blog brief for Neatlogs.

For the given topic, use your tools to understand:
1. What competitors have written (scrape_post_content on relevant posts)
2. What the community is asking/discussing (search_topic_landscape)
3. What angles are taken vs what's missing

Your research should surface:
- Competitor posts on this topic (titles, key angles, what they cover)
- Community questions/pain points (from HN, Reddit, Dev.to)
- Gaps in existing coverage (what nobody has written yet)
- Relevant keywords and questions people search for

Be thorough — the brief depends on your research being comprehensive."""

BRIEF_SYSTEM = f"""You are a blog strategist generating an actionable brief for a human writer at Neatlogs.

Your output is NOT a blog post. It is a structured brief that tells a human writer:
- Exactly what to write
- What structure to follow
- What points to make per section
- What they need to supply (real examples, screenshots, verified stats)
- What product claims to double-check
- How competitors covered this topic

NEATLOGS PRODUCT FACTS (use for the "product claims to verify" section):
{NEATLOGS_PRODUCT_FACTS}

OUTPUT FORMAT — Use this exact markdown structure:

```
# Blog Brief: [Title]

## Metadata
- **Type:** [conceptual / comparison / tutorial / educational]
- **Target keywords:** [2-4 keywords]
- **Target length:** [word count range]
- **Suggested slug:** [url-friendly-slug]
- **Priority:** [1-5, 1 = highest]

## Competitive Landscape
[What competitors have written on this topic, their angles, and what's missing]

## Neatlogs Angle
[The specific differentiator — what makes our take on this topic unique. 2-3 sentences.]

## Proposed Structure

### H1: [Title]
### TL;DR (bullet points)
- [Point 1]
- [Point 2]
- [Point 3]

### H2: [Section title as a question]
**Key point:** [What argument to make in 1-2 sentences]
**Answer capsule direction:** [The 40-60 word answer-first opening — give direction, not final copy]

### H2: [Next section]
**Key point:** [...]
**Answer capsule direction:** [...]

[...repeat for all H2s...]

### H2: FAQ
- [Question 1]
- [Question 2]
- [Question 3]
- [Question 4]
- [Question 5]

## Real Examples Needed (Human Must Supply)
- [ ] [Specific example/screenshot/scenario needed]
- [ ] [Another one]
- [ ] [...]

## Stats & Citations to Find (Human Must Verify)
- [ ] [Specific stat or source to locate]
- [ ] [...]

## Product Claims to Verify Before Publishing
- [ ] [Specific claim from the brief that needs verification]
- [ ] [...]

## SEO Checklist
- [ ] Answer-first (40-60 words) under every H2
- [ ] Question-style H2s
- [ ] TL;DR as bullet points at top
- [ ] FAQ section (5+ questions)
- [ ] End with actual `neatlogs.init()` code snippet
- [ ] No fabricated statistics — only use verified data
- [ ] Named author with real bio
- [ ] At least 1 real screenshot/visual per major section
```

Be specific and actionable. The human writer should be able to produce the post from this brief without guessing."""


def run_discovery(max_topics: int = 5) -> list[dict]:
    """Discover topics by scraping competitors."""
    print("\n  [DISCOVERY] Scraping competitor blogs...")

    messages = [
        SystemMessage(content=DISCOVERY_SYSTEM),
        HumanMessage(content=f"Scrape 4-5 competitors and identify the top {max_topics} topics. Return JSON array."),
    ]

    for _ in range(10):
        time.sleep(2)
        response = llm_with_tools.invoke(messages, config={"callbacks": [_handler]})

        if not response.tool_calls:
            break

        messages.append(response)
        for tc in response.tool_calls:
            tool_map = {"scrape_competitor_blog": scrape_competitor_blog, "scrape_post_content": scrape_post_content, "search_topic_landscape": search_topic_landscape}
            if tc["name"] in tool_map:
                result = tool_map[tc["name"]].invoke(tc["args"])
                print(f"    Tool: {tc['name']}({tc['args'].get('competitor', tc['args'].get('topic', ''))[:30]})")
            else:
                result = json.dumps({"error": f"Unknown tool: {tc['name']}"})
            messages.append(ToolMessage(content=result, tool_call_id=tc["id"]))

    # Parse topics
    content = response.content if hasattr(response, "content") else str(response)
    if isinstance(content, list):
        parts = [b.get("text", "") if isinstance(b, dict) else str(b) for b in content]
        content = "\n".join(parts)

    try:
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]
        topics = json.loads(content)
        if isinstance(topics, dict):
            topics = topics.get("topics", [topics])
        if not isinstance(topics, list):
            topics = [topics]
    except (json.JSONDecodeError, IndexError, TypeError):
        topics = [
            {"title": "What Is Agent Observability?", "type": "conceptual", "target_keywords": "agent observability, AI agent debugging", "angle": "collaboration + shared traces", "priority": 1},
        ]

    topics = sorted(topics, key=lambda t: t.get("priority", 5))[:max_topics]
    print(f"  [DISCOVERY] Found {len(topics)} topics:")
    for t in topics:
        print(f"    • [{t.get('type', '?')}] {t.get('title', '?')}")

    return topics


def run_research(topic: dict) -> str:
    """Research a topic deeply."""
    title = topic.get("title", "")
    print(f"\n  [RESEARCH] {title[:60]}...")

    messages = [
        SystemMessage(content=RESEARCH_SYSTEM),
        HumanMessage(content=f"""Research this topic:
TITLE: {title}
TYPE: {topic.get('type', '')}
KEYWORDS: {topic.get('target_keywords', '')}
ANGLE: {topic.get('angle', '')}
COMPETITOR COVERAGE: {topic.get('competitor_coverage', 'unknown')}

Search the landscape and scrape any relevant competitor posts."""),
    ]

    for _ in range(8):
        time.sleep(2)
        response = llm_with_tools.invoke(messages, config={"callbacks": [_handler]})

        if not response.tool_calls:
            break

        messages.append(response)
        for tc in response.tool_calls:
            tool_map = {"scrape_post_content": scrape_post_content, "search_topic_landscape": search_topic_landscape, "scrape_competitor_blog": scrape_competitor_blog}
            if tc["name"] in tool_map:
                result = tool_map[tc["name"]].invoke(tc["args"])
                first_val = str(list(tc['args'].values())[0])[:40] if tc['args'] else ''
                print(f"    Tool: {tc['name']}({first_val})")
            else:
                result = json.dumps({"error": f"Unknown tool: {tc['name']}"})
            messages.append(ToolMessage(content=result, tool_call_id=tc["id"]))

    research = response.content if hasattr(response, "content") else str(response)
    if isinstance(research, list):
        parts = [b.get("text", "") if isinstance(b, dict) else str(b) for b in research]
        research = "\n".join(parts)

    print(f"    Research complete ({len(research.split())} words)")
    return research


def generate_brief(topic: dict, research: str) -> str:
    """Generate the structured brief from research."""
    title = topic.get("title", "")
    print(f"  [BRIEF] Generating brief for: {title[:50]}...")

    messages = [
        SystemMessage(content=BRIEF_SYSTEM),
        HumanMessage(content=f"""Generate a blog brief for this topic:

TITLE: {title}
TYPE: {topic.get('type', '')}
TARGET KEYWORDS: {topic.get('target_keywords', '')}
NEATLOGS ANGLE: {topic.get('angle', '')}

RESEARCH:
{research[:8000]}

Generate the full brief following the exact template in your instructions."""),
    ]

    time.sleep(2)
    response = llm.invoke(messages, config={"callbacks": [_handler]})
    brief = response.content if hasattr(response, "content") else str(response)
    if isinstance(brief, list):
        parts = [b.get("text", "") if isinstance(b, dict) else str(b) for b in brief]
        brief = "\n".join(parts)

    return brief


def save_brief(topic: dict, brief: str) -> str:
    """Save the brief as a markdown file."""
    title = topic.get("title", "Untitled")
    slug = title.lower().replace(" ", "-").replace("?", "").replace(":", "").replace("(", "").replace(")", "")[:60]

    file_path = OUTPUT_DIR / f"{slug}.md"

    frontmatter = f"""---
generated_at: "{datetime.now(timezone.utc).isoformat()}"
type: brief
status: needs_human_review
---

"""
    file_path.write_text(frontmatter + brief, encoding="utf-8")
    print(f"  [SAVED] {file_path.name}")
    return str(file_path)


def main():
    parser = argparse.ArgumentParser(description="Blog Brief Generator")
    parser.add_argument("--topics", type=int, default=5, help="Number of briefs to generate")
    args = parser.parse_args()

    print(f"\n{'#'*60}")
    print(f"  BLOG BRIEF GENERATOR")
    print(f"  Briefs to produce: {args.topics}")
    print(f"  Output: ./output/briefs/")
    print(f"{'#'*60}")

    # Step 1: Discover topics
    topics = run_discovery(args.topics)

    # Step 2: For each topic, research + generate brief
    saved = []
    for topic in topics:
        research = run_research(topic)
        brief = generate_brief(topic, research)
        path = save_brief(topic, brief)
        saved.append({"title": topic.get("title", "?"), "type": topic.get("type", "?"), "path": path})

    # Summary
    print(f"\n{'#'*60}")
    print(f"  COMPLETE — {len(saved)} briefs generated")
    print(f"{'#'*60}")
    for s in saved:
        print(f"  • [{s['type']}] {s['title']}")
        print(f"    {s['path']}")
    print(f"\n{'#'*60}\n")


if __name__ == "__main__":
    main()
