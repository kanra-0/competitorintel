"""Blog Agent — Multi-agent LangGraph implementation.

Graph:
  discovery → (for each topic) → research → writer → quality_check
                                                          ↓
                                              approve → save_draft
                                              reject → research (with feedback, max 2 loops)

Agents:
  1. Discovery: Scrapes competitors, identifies topic gaps
  2. Research: Deep-dives a topic, finds stats/angles/keywords
  3. Writer: Drafts the blog post following SEO/AEO rules
  4. Quality Checker: Evaluates against rubric, approves or rejects

Instrumented with Neatlogs.
"""

import os
import sys
import json
import time
from typing import TypedDict, Literal
from pathlib import Path

from dotenv import load_dotenv
load_dotenv()

os.environ.setdefault("PYTHONIOENCODING", "utf-8")
os.environ.setdefault("OTEL_EXPORTER_OTLP_TIMEOUT", "30000")
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import neatlogs

neatlogs.init(
    api_key=os.getenv("NEATLOGS_API_KEY"),
    workflow_name="blog-content-agent",
    instrumentations=["langchain"],
    tags=["content", "blog", "seo", "multi-agent", "langgraph"],
    debug=False,
)

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from langgraph.graph import StateGraph, END

from tools import ALL_TOOLS, scrape_competitor_blog, scrape_post_content, search_topic_landscape, save_blog_draft
from config import NEATLOGS_PRODUCT_FACTS, NEATLOGS_DIFFERENTIATORS, POST_TYPES, COMPETITOR_BLOGS

_handler = neatlogs.langchain_handler()

llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    google_api_key=os.getenv("GEMINI_API_KEY"),
    temperature=0.4,
)

llm_with_tools = llm.bind_tools(ALL_TOOLS)


# --- State ---

class BlogAgentState(TypedDict):
    topics: list[dict]           # Discovered topics to write about
    current_topic: dict          # The topic currently being worked on
    research_brief: str          # Research output for current topic
    draft: str                   # Current blog draft
    quality_feedback: str        # Feedback from quality checker
    revision_count: int          # Number of revisions for current topic
    completed_posts: list[dict]  # Finished posts
    max_posts: int               # How many posts to produce this run
    voice: str                   # "founder" or "company"


# --- System Prompts ---

DISCOVERY_SYSTEM = f"""You are a content strategist for Neatlogs, an AI agent observability platform.

Your job: analyze competitor blogs to find topics Neatlogs should write about. You are looking for GAPS — topics competitors cover that Neatlogs hasn't written about yet (Neatlogs has NO blog posts yet, so everything is a gap).

COMPETITORS TO ANALYZE: {', '.join(COMPETITOR_BLOGS.keys())}

Use the scrape_competitor_blog tool to pull post titles from each competitor.

After analyzing, identify the TOP topics Neatlogs should write about, prioritized by:
1. CATEGORY-DEFINING content (definitions, "what is X" posts) — wins the LLM citation layer
2. COMPARISON content ("X vs Y", "alternatives") — highest conversion
3. TUTORIAL content ("how to debug X with Neatlogs") — long-tail traffic
4. EDUCATIONAL content ("complete guide to X") — authority building

NEATLOGS' UNIQUE ANGLES (prioritize topics where we can differentiate):
{chr(10).join(f'- {d}' for d in NEATLOGS_DIFFERENTIATORS)}

For each topic, output:
- title: proposed blog post title
- type: conceptual / comparison / tutorial / educational
- target_keywords: 2-3 keywords to target
- angle: what makes Neatlogs' take different
- priority: 1-5 (1 = highest)

Return your findings as a JSON array of topic objects."""

RESEARCH_SYSTEM = f"""You are a research agent for Neatlogs blog content.

Your job: deeply research a specific topic before it gets written. Use your tools to:
1. scrape_post_content — read what competitors wrote about this topic
2. search_topic_landscape — find what HN/Reddit/Dev.to discussions exist

Your research output should include:
- What competitors say about this topic (key points, angles, gaps in their coverage)
- What the community is asking/struggling with (from HN/Reddit)
- Key statistics, quotes, or data points to include
- The Neatlogs-specific angle (what only we can say)
- Target keywords and questions to answer
- Suggested structure (H2 headings)

NEATLOGS PRODUCT FACTS (for accuracy):
{NEATLOGS_PRODUCT_FACTS}

Be thorough. The writer agent depends on your research to produce accurate, specific content.
Output your research as a structured brief."""

WRITER_SYSTEM_COMPANY = f"""You are a blog writer for Neatlogs. Write in the COMPANY VOICE: professional, technical, developer-to-developer, opinionated but measured. Like PostHog's blog — clean, declarative, almost boring in its directness. No marketing fluff.

SEO/AEO RULES (non-negotiable):
1. ANSWER FIRST: Lead every H2 section with a 40-60 word self-contained direct answer before any narrative.
2. QUESTION-STYLE H2s: Use "How...", "What is...", "Why..." headings that mirror real search queries.
3. STATS + QUOTES: Only use statistics you found in the research brief. If the research didn't provide a stat for a section, say something specific from your own experience instead. NEVER invent statistics, surveys, or reports. NEVER cite "a 2022 survey by X" unless it was in the research brief verbatim.
4. SPECIFICITY: Real numbers, named tools, version numbers, concrete scenarios — not vague gestures.
5. INFORMATION GAIN: Include something only Neatlogs could write (unique POV, real trace examples, collaboration angle).
6. NO SLOP: No "in today's fast-paced...", no empty intros, no filler paragraphs that repeat the previous point in different words. Every paragraph must add NEW information. If you catch yourself restating, delete it.
7. STRUCTURE: TL;DR at top (3-4 bullet points, not a paragraph), clear H2/H3 hierarchy, FAQ section at bottom, code blocks where relevant.
8. LENGTH: 1,500-2,500 words. Be concise. Depth comes from specifics, not word count.
9. CTA: End with the actual 2-line code snippet showing how to get started. No "sign up now" — just the code.
10. NO PADDING: Do not write multiple paragraphs explaining the same concept. One paragraph per point. Move on.

CRITICAL — NEVER FABRICATE:
- Do NOT invent statistics ("X% of developers...", "a Y report found...")
- Do NOT cite fake surveys, reports, or studies
- Do NOT attribute quotes to people unless the research brief contains the exact quote
- If you need to make a point without data, use a concrete scenario instead ("An agent processing 47 LLM calls on a single query...")
- WRONG: "A 2023 Gartner report found that 68% of teams..." (fabricated)
- RIGHT: "When a CrewAI agent loops 12 times on a tool call without errors, the only way to catch it is full trace visibility." (specific scenario)

NEATLOGS CODE EXAMPLES (use these exact patterns):
```python
import neatlogs
neatlogs.init(
    api_key="YOUR_API_KEY",
    workflow_name="my-agent",
    instrumentations=["openai"]  # or "langchain", "crewai", "anthropic"
)
```

NEATLOGS PRODUCT FACTS (never deviate from these):
{NEATLOGS_PRODUCT_FACTS}

Output: A complete markdown blog post ready for review. Include the title as H1."""

WRITER_SYSTEM_FOUNDER = f"""You are Ajay, co-founder of Neatlogs, writing a blog post. Write in FOUNDER VOICE: personal, opinionated, story-driven. You've built this product because you experienced the pain firsthand. Share real experiences, make strong claims, be direct about what's broken in the industry.

Think: "I was debugging a CrewAI agent at 2am and realized..." energy. Not corporate. Not careful. Honest.

SEO/AEO RULES (still apply):
1. ANSWER FIRST: Lead every H2 with a direct answer (40-60 words) even in founder voice.
2. QUESTION-STYLE H2s where natural (mix with declarative statement H2s for variety).
3. STATS + QUOTES: Back opinions with data. "I think X" is weak; "After seeing X happen 47 times across our beta users" is strong.
4. SPECIFICITY: Real scenarios, real frameworks, real failure modes you've seen.
5. INFORMATION GAIN: Your unique experience building Neatlogs IS the information gain.
6. NO SLOP: No "exciting times in AI" filler. Get to the point. Every sentence earns its place.
7. STRUCTURE: Can be more narrative/essay-like than company posts, but still needs H2s, TL;DR, and FAQ for SEO.
8. OPINION: Make a bet. Take a side. "I think X will win because..." is founder content.

NEATLOGS PRODUCT FACTS (never deviate):
{NEATLOGS_PRODUCT_FACTS}

Output: A complete markdown blog post. Include title as H1. Sign off as "— Ajay" at the end."""

QUALITY_SYSTEM = """You are a ruthless blog quality checker. Your job is to evaluate a draft against the quality rubric and either APPROVE or REJECT with specific feedback.

RUBRIC (score each 1-5, reject if any is below 3 or average is below 3.5):

1. ANSWER-FIRST: Does each H2 lead with a 40-60 word self-contained answer? Is the main answer in the first 30%?
2. SPECIFICITY: Real numbers, named tools, concrete scenarios — or vague gestures?
3. ORIGINAL VALUE: Does it contain something only Neatlogs could write (unique POV, real examples)?
4. ACCURACY: Are all product claims factually correct? Any hallucinated features?
5. OPINIONATED: Does it make a clear recommendation, or hedge everywhere?
6. NO FABRICATED STATS: Does the post cite specific surveys, reports, or percentages? If so, flag them — these are almost certainly hallucinated unless they are extremely well-known (e.g., "GPT-4 has 1T parameters" is fine; "A 2023 Rollbar survey found 44% of developers..." is suspicious). Score 1 if you find fabricated-looking citations.
7. STRUCTURE: Question-style H2s, TL;DR as bullets (not paragraph), FAQ, scannable lists/tables?
8. NO SLOP: Any "in today's fast-paced..." / empty intros / filler / paragraphs that repeat the previous point? Any section that could be deleted without losing information?
9. CONCISENESS: Is every paragraph adding NEW information, or is there padding/repetition?
10. CTA: Does it end with actual code (the 2-line init) rather than "sign up now" marketing language?

PRODUCT ACCURACY CHECK — flag if the draft claims any of these (they're WRONG):
- Neatlogs "auto-fixes" or "auto-resolves" issues
- "One-click" anything
- Requires connecting a repo
- Does real-time prevention/blocking
- Is "only for engineers"
- Uses `project_name` in code (WRONG — should be `workflow_name`)
- Says "Neatlogs offers a unique approach" or similar marketing-speak

FABRICATED STATS CHECK — flag if you see:
- "A [year] [company] report/survey found that X%..." (likely fabricated)
- "According to [analyst firm]..." without an extremely well-known stat
- Any percentage attributed to a specific study unless it's common knowledge
- Replace with: specific scenarios, concrete examples, or "in our experience" framing

Return JSON:
{
  "verdict": "APPROVE" or "REJECT",
  "scores": {"answer_first": N, "specificity": N, "original_value": N, "accuracy": N, "opinionated": N, "no_fabricated_stats": N, "structure": N, "no_slop": N, "conciseness": N, "cta": N},
  "average_score": N,
  "issues": ["specific issue 1", "specific issue 2"],
  "feedback_for_writer": "Specific instructions on what to fix (only if REJECT)"
}"""


# --- Graph Nodes ---

def discovery_node(state: BlogAgentState) -> BlogAgentState:
    """Discover topics by scraping competitor blogs."""
    print("\n  [DISCOVERY] Scraping competitor blogs...")

    messages = [
        SystemMessage(content=DISCOVERY_SYSTEM),
        HumanMessage(content=f"Scrape at least 3-4 competitors and identify the top {state['max_posts']} topics Neatlogs should write about. Focus on topics where we can differentiate with our collaboration + AI investigation angle. Return a JSON array of topic objects."),
    ]

    # Let the agent use tools iteratively
    for _ in range(10):  # Max 10 tool-call rounds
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

    # Parse topics from final response
    content = response.content if hasattr(response, "content") else str(response)
    topics = []
    try:
        # Handle case where content is already a list (Gemini structured output)
        if isinstance(content, list):
            # Extract text from structured content blocks
            text_parts = []
            for block in content:
                if isinstance(block, dict) and "text" in block:
                    text_parts.append(block["text"])
                elif isinstance(block, str):
                    text_parts.append(block)
            content = "\n".join(text_parts) if text_parts else json.dumps(content)

        # Try to extract JSON array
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
        # Fallback: create basic topics
        topics = [
            {"title": "What Is Agent Observability?", "type": "conceptual", "target_keywords": "agent observability, AI agent debugging", "angle": "collaboration + shared traces", "priority": 1},
            {"title": "Langfuse vs Neatlogs: Honest Comparison", "type": "comparison", "target_keywords": "langfuse alternative, langfuse vs neatlogs", "angle": "non-engineer access + collaboration", "priority": 2},
        ]

    # Sort by priority and take max_posts
    topics = sorted(topics, key=lambda t: t.get("priority", 5))[:state["max_posts"]]
    print(f"  [DISCOVERY] Found {len(topics)} topics")
    for t in topics:
        print(f"    • {t.get('title', '?')} ({t.get('type', '?')})")

    return {**state, "topics": topics, "current_topic": topics[0] if topics else {}, "revision_count": 0}


def research_node(state: BlogAgentState) -> BlogAgentState:
    """Research the current topic deeply."""
    topic = state["current_topic"]
    print(f"\n  [RESEARCH] Researching: {topic.get('title', '?')}")

    feedback = state.get("quality_feedback", "")
    feedback_instruction = ""
    if feedback:
        feedback_instruction = f"\n\nIMPORTANT — The previous draft was REJECTED. The quality checker said:\n{feedback}\n\nYour research this round must specifically address these gaps. Find the missing stats, specifics, or angles mentioned above."

    messages = [
        SystemMessage(content=RESEARCH_SYSTEM),
        HumanMessage(content=f"""Research this topic for a Neatlogs blog post:

TITLE: {topic.get('title', '')}
TYPE: {topic.get('type', '')}
TARGET KEYWORDS: {topic.get('target_keywords', '')}
NEATLOGS ANGLE: {topic.get('angle', '')}
{feedback_instruction}

Use search_topic_landscape to find what people are discussing. Use scrape_post_content if you found a relevant competitor post to analyze. Be thorough — the writer depends on your research."""),
    ]

    # Let research agent use tools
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
                print(f"    Tool: {tc['name']}({list(tc['args'].values())[0][:40] if tc['args'] else ''})")
            else:
                result = json.dumps({"error": f"Unknown tool: {tc['name']}"})
            messages.append(ToolMessage(content=result, tool_call_id=tc["id"]))

    research_brief = response.content if hasattr(response, "content") else str(response)
    if isinstance(research_brief, list):
        parts = []
        for block in research_brief:
            if isinstance(block, dict) and "text" in block:
                parts.append(block["text"])
            elif isinstance(block, str):
                parts.append(block)
        research_brief = "\n".join(parts) if parts else str(research_brief)
    print(f"  [RESEARCH] Brief ready ({len(research_brief.split())} words)")

    return {**state, "research_brief": research_brief}


def writer_node(state: BlogAgentState) -> BlogAgentState:
    """Write the blog post based on research."""
    topic = state["current_topic"]
    voice = state.get("voice", "company")
    print(f"\n  [WRITER] Drafting: {topic.get('title', '?')} (voice: {voice})")

    system_prompt = WRITER_SYSTEM_FOUNDER if voice == "founder" else WRITER_SYSTEM_COMPANY

    feedback = state.get("quality_feedback", "")
    revision_instruction = ""
    if feedback and state.get("draft"):
        revision_instruction = f"""

REVISION REQUIRED — Your previous draft was rejected. Here's the feedback:
{feedback}

Here's your previous draft for reference:
{state['draft'][:3000]}

Rewrite addressing ALL the issues above. Don't just patch — improve the whole post."""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"""Write a blog post on this topic:

TITLE: {topic.get('title', '')}
TYPE: {topic.get('type', '')}
TARGET KEYWORDS: {topic.get('target_keywords', '')}
NEATLOGS ANGLE: {topic.get('angle', '')}

RESEARCH BRIEF:
{state.get('research_brief', 'No research available — write from your knowledge of the space.')}
{revision_instruction}

Write the FULL blog post in markdown. Start with the H1 title. Include TL;DR, all H2 sections with answer capsules, FAQ, and CTA."""),
    ]

    time.sleep(2)
    response = llm.invoke(messages, config={"callbacks": [_handler]})
    draft = response.content if hasattr(response, "content") else str(response)
    if isinstance(draft, list):
        parts = []
        for block in draft:
            if isinstance(block, dict) and "text" in block:
                parts.append(block["text"])
            elif isinstance(block, str):
                parts.append(block)
        draft = "\n".join(parts) if parts else str(draft)

    print(f"  [WRITER] Draft complete ({len(draft.split())} words)")

    return {**state, "draft": draft}


def quality_node(state: BlogAgentState) -> BlogAgentState:
    """Check the draft quality against the rubric."""
    print(f"\n  [QUALITY] Evaluating draft...")

    messages = [
        SystemMessage(content=QUALITY_SYSTEM),
        HumanMessage(content=f"""Evaluate this blog post draft:

{state.get('draft', '')}

Score each criterion 1-5 and return your verdict as JSON."""),
    ]

    time.sleep(2)
    response = llm.invoke(messages, config={"callbacks": [_handler]})
    content = response.content if hasattr(response, "content") else str(response)

    # Parse the quality check result
    try:
        if isinstance(content, list):
            text_parts = []
            for block in content:
                if isinstance(block, dict) and "text" in block:
                    text_parts.append(block["text"])
                elif isinstance(block, str):
                    text_parts.append(block)
            content = "\n".join(text_parts) if text_parts else json.dumps(content)

        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]
        result = json.loads(content)
    except (json.JSONDecodeError, IndexError, TypeError):
        result = {"verdict": "APPROVE", "average_score": 4.0, "issues": [], "feedback_for_writer": ""}

    verdict = result.get("verdict", "APPROVE")
    avg_score = result.get("average_score", 4.0)
    issues = result.get("issues", [])
    feedback = result.get("feedback_for_writer", "")

    print(f"  [QUALITY] Verdict: {verdict} (avg score: {avg_score})")
    if issues:
        for issue in issues[:3]:
            print(f"    ⚠ {issue}")

    if verdict == "REJECT":
        return {**state, "quality_feedback": feedback, "revision_count": state.get("revision_count", 0) + 1}
    else:
        return {**state, "quality_feedback": ""}


def save_node(state: BlogAgentState) -> BlogAgentState:
    """Save the approved draft."""
    topic = state["current_topic"]
    title = topic.get("title", "Untitled")
    slug = title.lower().replace(" ", "-").replace("?", "").replace(":", "").replace("(", "").replace(")", "")[:60]

    print(f"\n  [SAVE] Saving: {slug}.md")

    result = save_blog_draft.invoke({
        "slug": slug,
        "title": title,
        "content": state.get("draft", ""),
        "post_type": topic.get("type", "conceptual"),
        "target_keywords": topic.get("target_keywords", ""),
        "voice": state.get("voice", "company"),
    })

    parsed = json.loads(result)
    completed = list(state.get("completed_posts", []))
    completed.append(parsed)

    # Move to next topic
    topics = state.get("topics", [])
    current_idx = next((i for i, t in enumerate(topics) if t.get("title") == topic.get("title")), 0)
    next_idx = current_idx + 1

    if next_idx < len(topics):
        next_topic = topics[next_idx]
        print(f"\n  → Moving to next topic: {next_topic.get('title', '?')}")
        return {**state, "completed_posts": completed, "current_topic": next_topic, "research_brief": "", "draft": "", "quality_feedback": "", "revision_count": 0}
    else:
        return {**state, "completed_posts": completed, "current_topic": {}}


def route_after_quality(state: BlogAgentState) -> str:
    """Decide what to do after quality check."""
    if state.get("quality_feedback"):
        # Rejected — check revision count
        if state.get("revision_count", 0) >= 2:
            # Max revisions hit — save anyway with a note
            print("  [QUALITY] Max revisions (2) reached — saving as-is")
            return "save"
        else:
            return "research"  # Loop back for more research + rewrite
    else:
        return "save"  # Approved


def route_after_save(state: BlogAgentState) -> str:
    """Check if there are more topics to process."""
    if state.get("current_topic") and state["current_topic"].get("title"):
        return "research"  # More topics to do
    else:
        return "done"


# --- Build Graph ---

def build_graph():
    graph = StateGraph(BlogAgentState)

    graph.add_node("discovery", discovery_node)
    graph.add_node("research", research_node)
    graph.add_node("writer", writer_node)
    graph.add_node("quality", quality_node)
    graph.add_node("save", save_node)

    graph.set_entry_point("discovery")
    graph.add_edge("discovery", "research")
    graph.add_edge("research", "writer")
    graph.add_edge("writer", "quality")
    graph.add_conditional_edges("quality", route_after_quality, {"research": "research", "save": "save"})
    graph.add_conditional_edges("save", route_after_save, {"research": "research", "done": END})

    return graph.compile()


app = build_graph()
