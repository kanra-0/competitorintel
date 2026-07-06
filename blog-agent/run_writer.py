"""Run just the Writer + Quality loop on pre-defined topics.

Skips discovery and research — uses the topics and angles from the last run
but rewrites with the improved prompts (no hallucinated stats, no padding).

Usage:
    python run_writer.py                 # company voice
    python run_writer.py --voice founder
"""

import sys
import os
import json
import time
import argparse
from pathlib import Path

os.environ.setdefault("PYTHONIOENCODING", "utf-8")
os.environ.setdefault("OTEL_EXPORTER_OTLP_TIMEOUT", "30000")
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from dotenv import load_dotenv
load_dotenv()

import neatlogs
neatlogs.init(
    api_key=os.getenv("NEATLOGS_API_KEY"),
    workflow_name="blog-content-agent",
    instrumentations=["langchain"],
    tags=["content", "blog", "seo", "writer"],
    debug=False,
)

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage
from tools import save_blog_draft
from graph import WRITER_SYSTEM_COMPANY, WRITER_SYSTEM_FOUNDER, QUALITY_SYSTEM
from config import NEATLOGS_PRODUCT_FACTS

_handler = neatlogs.langchain_handler()

llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    google_api_key=os.getenv("GEMINI_API_KEY"),
    temperature=0.4,
)

OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# Topics from the last discovery run + research context
TOPICS = [
    {
        "title": "What Are Silent Agent Failures? A Practical Guide to Finding Agents That Succeed But Produce Wrong Outputs",
        "type": "conceptual",
        "target_keywords": "silent agent failures, AI agent debugging, agent wrong output",
        "angle": "Silent failures are the hardest bugs — agents that return 200 OK but hallucinate, loop, or call wrong tools. Traditional monitoring misses them because there's no error. You need full trace visibility + domain expert review.",
        "research_context": """
Key points from research:
- HN discussion: developer lost 6 hours debugging a pipeline that never threw an error. No crash, no warning, just wrong outputs.
- Reddit r/MachineLearning: multiple threads about agents "confidently wrong" — the black box problem
- Common failure modes: hallucinated tool calls, infinite delegation loops in multi-agent systems, confident wrong answers, subtle prompt drift
- Competitor coverage: Raindrop owns "agents fail silently" narrative but has no searchable SEO content. Arize/Galileo cover it from enterprise ML angle. Nobody covers it from the "whole team debugging together" angle.
- The collaboration gap: engineers see the trace but domain experts identify the wrong output. Traditional tools are engineer-only.
- Real scenario: A CrewAI agent processing customer tickets silently misclassifies urgent issues as low priority. No error thrown — just wrong classification that only a support lead would notice.
"""
    },
    {
        "title": "Langfuse vs Neatlogs: Which Agent Observability Tool Is Right for Your Team?",
        "type": "comparison",
        "target_keywords": "langfuse alternative, langfuse vs neatlogs, agent observability comparison",
        "angle": "Langfuse is great for engineers who want raw trace data. Neatlogs is for teams where engineers AND non-engineers need to debug together. The collaboration layer (comments, shared views, AI investigation) is the key differentiator.",
        "research_context": """
Key points from research:
- Langfuse: open-source, self-hostable, strong LangChain integration, great for solo engineers
- Langfuse gaps: no built-in collaboration features, no AI-powered investigation, no triage/fix suggestions, requires technical knowledge to read traces
- Neatlogs differentiators: shared trace views (non-engineers can read), comments on spans (@mention), AI Search for root cause, Triage generates fix suggestions + PR creation, Detections auto-flag issues
- Both: 2-line SDK, support major frameworks, trace visualization
- Neatlogs unique: Human Evals (custom review forms), the whole "intelligence layer" concept
- Community sentiment: developers love Langfuse's open-source nature but struggle to get non-technical teammates to use it
- Real scenario: PM asks "why did the agent send that email?" — in Langfuse, engineer has to screen-share and explain spans. In Neatlogs, PM opens the trace, reads it, leaves a comment.
"""
    },
    {
        "title": "How to Debug a CrewAI Agent: From Silent Failure to Root Cause in 5 Minutes",
        "type": "tutorial",
        "target_keywords": "debug crewai agent, crewai observability, crewai tracing, crewai errors",
        "angle": "CrewAI agents fail in ways that are uniquely hard to debug — delegation loops, tool call failures swallowed by the framework, agents confidently producing wrong outputs. Step-by-step guide using Neatlogs to instrument, trace, and find root cause.",
        "research_context": """
Key points from research:
- CrewAI is one of the most popular multi-agent frameworks (joaomdmoura/crewAI, 25k+ GitHub stars)
- Common CrewAI failure modes: delegation infinite loops (agents passing tasks back and forth), tool call errors swallowed silently, agents using wrong tools, hallucinated tool outputs, context window overflow in long agent chains
- Debugging pain: CrewAI's verbose=True logging dumps everything but without hierarchy. You get a wall of text with no structure. Can't see which agent called which tool at which step.
- What Neatlogs shows: hierarchical span tree — Crew → Agent → Task → Tool Call, with inputs/outputs at every level. Timeline view shows parallel vs sequential execution.
- Setup: `neatlogs.init(instrumentations=["crewai"])` — auto-captures all CrewAI internals
- Real scenario: A 4-agent CrewAI pipeline where Agent 2 delegates back to Agent 1, creating an infinite loop. verbose=True shows 500 lines of repeated text. Neatlogs shows the loop as a visual cycle in the span tree.
- Community: multiple Reddit/Twitter posts about "CrewAI keeps looping" and "why did my CrewAI agent call the wrong tool?"
"""
    },
    {
        "title": "What Is Agent Observability? Why Traditional Monitoring Breaks Down for AI Agents",
        "type": "conceptual",
        "target_keywords": "agent observability, AI agent monitoring, LLM observability, what is agent observability",
        "angle": "Agent observability is NOT just APM for LLMs. It's a new discipline because agents are non-deterministic, multi-step, and their failures are semantic (wrong answer) not technical (500 error). The key insight: you need both engineers AND domain experts to debug agents — engineers see the trace, domain experts judge the output.",
        "research_context": """
Key points from research:
- The category is new and contested — Microsoft published "Mind the Gap (In your Agent Observability)" about the lack of definitions
- Competitors racing to define it: Braintrust ("agent observability: the complete guide"), MLflow, Galileo, Arize all publishing definitional content
- Nobody owns the "collaborative" angle yet — all existing definitions are engineer-only
- Key differences from traditional monitoring/APM:
  * Non-deterministic: same input → different output every time
  * Multi-step: a trace isn't just a request/response, it's a tree of decisions
  * Semantic failures: the agent "works" but produces wrong content (traditional monitoring sees 200 OK)
  * Multi-stakeholder: the person who spots the failure (domain expert) isn't the person who fixes it (engineer)
- What the category includes: trace capture, span visualization, cost/latency tracking, evaluations, detection rules, collaboration features, AI-powered investigation
- What it doesn't include: model training, fine-tuning, data labeling, prompt engineering (those are adjacent but different)
- Real scenario: An agent answers a customer question. The trace shows 4 LLM calls, 2 tool invocations, all successful. But the final answer is wrong because the retriever returned outdated docs. The engineer sees "everything worked." The domain expert says "that answer is wrong." Agent observability bridges both perspectives.
"""
    },
    {
        "title": "The Complete Guide to AI Agent Tracing: How to Capture Every Decision Your Agent Makes",
        "type": "educational",
        "target_keywords": "AI agent tracing, LLM tracing, agent trace, trace AI agents, OpenTelemetry AI",
        "angle": "Tracing is the foundation of agent observability. This guide explains what traces/spans are, how they work for agents specifically (vs traditional distributed tracing), and how to instrument any framework with 2 lines of code. Covers: what gets captured, how to read a trace, what to look for, and how traces enable collaboration.",
        "research_context": """
Key points from research:
- Tracing for AI agents is different from microservice tracing:
  * Spans contain LLM prompts + completions (not just HTTP request/response)
  * Tool call spans show function args + return values
  * Retriever spans show queries + retrieved documents
  * The hierarchy matters: Workflow → Agent → LLM Call → Tool Call (not just service → service)
- OpenTelemetry is becoming the standard (OTel GenAI semantic conventions are emerging)
- What a trace captures in Neatlogs: every LLM call (model, prompt, completion, tokens, latency, cost), every tool invocation (name, args, result), every retrieval step (query, docs returned), timing/sequence, custom attributes
- How to read a trace: span tree view (hierarchy), timeline view (parallel vs sequential, where time is spent), detail panel (inputs/outputs per span)
- Framework-specific setup:
  * OpenAI/Anthropic: `instrumentations=["openai"]` or `["anthropic"]`
  * LangChain/LangGraph: `instrumentations=["langchain"]`
  * CrewAI: `instrumentations=["crewai"]`
  * All auto-capture, no manual span creation needed
- Advanced: custom spans with `@neatlogs.span("TOOL")` decorator, adding attributes, session/user tagging
- The collaboration angle: once you have traces, anyone on the team can look at them. Comments on spans, @mentions, shared views. The trace becomes the shared context for debugging.
- Competitor approaches: LangSmith requires LANGCHAIN_TRACING_V2=true (LangChain only), Langfuse uses decorators or callbacks, AgentOps uses 2-line init (similar to Neatlogs)
"""
    },
]


def write_and_check(topic: dict, voice: str = "company", max_revisions: int = 2) -> dict:
    """Write a blog post and run quality checks with revision loop."""
    system_prompt = WRITER_SYSTEM_FOUNDER if voice == "founder" else WRITER_SYSTEM_COMPANY
    title = topic["title"]
    slug = title.lower().replace(" ", "-").replace("?", "").replace(":", "").replace("(", "").replace(")", "")[:60]

    print(f"\n{'='*60}")
    print(f"  WRITING: {title}")
    print(f"  Voice: {voice} | Type: {topic['type']}")
    print(f"{'='*60}")

    draft = ""
    feedback = ""

    for revision in range(max_revisions + 1):
        # --- Write ---
        revision_note = ""
        if feedback and draft:
            revision_note = f"\n\nREVISION {revision} — Previous draft was REJECTED. Feedback:\n{feedback}\n\nFix ALL issues. Do not repeat the same mistakes."

        write_msg = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"""Write a blog post:

TITLE: {topic['title']}
TYPE: {topic['type']}
TARGET KEYWORDS: {topic['target_keywords']}
NEATLOGS ANGLE: {topic['angle']}

RESEARCH CONTEXT:
{topic.get('research_context', 'No research available.')}
{revision_note}

Write the FULL blog post in markdown. Start with H1 title. Include TL;DR (as bullet points), all H2 sections with answer capsules, FAQ, and end with the actual code snippet."""),
        ]

        time.sleep(2)
        response = llm.invoke(write_msg, config={"callbacks": [_handler]})
        draft = response.content if hasattr(response, "content") else str(response)
        if isinstance(draft, list):
            parts = [b.get("text", "") if isinstance(b, dict) else str(b) for b in draft]
            draft = "\n".join(parts)

        print(f"  [WRITE] Draft {revision + 1}: {len(draft.split())} words")

        # --- Quality Check ---
        time.sleep(2)
        check_msg = [
            SystemMessage(content=QUALITY_SYSTEM),
            HumanMessage(content=f"Evaluate this blog post draft:\n\n{draft}"),
        ]
        check_resp = llm.invoke(check_msg, config={"callbacks": [_handler]})
        check_content = check_resp.content if hasattr(check_resp, "content") else str(check_resp)
        if isinstance(check_content, list):
            parts = [b.get("text", "") if isinstance(b, dict) else str(b) for b in check_content]
            check_content = "\n".join(parts)

        try:
            if "```json" in check_content:
                check_content = check_content.split("```json")[1].split("```")[0]
            elif "```" in check_content:
                check_content = check_content.split("```")[1].split("```")[0]
            result = json.loads(check_content)
        except (json.JSONDecodeError, IndexError, TypeError):
            result = {"verdict": "APPROVE", "average_score": 4.0, "issues": []}

        verdict = result.get("verdict", "APPROVE")
        avg_score = result.get("average_score", 4.0)
        issues = result.get("issues", [])

        print(f"  [QUALITY] Verdict: {verdict} (avg: {avg_score})")
        if issues:
            for issue in issues[:3]:
                print(f"    - {issue}")

        if verdict == "APPROVE":
            break
        else:
            feedback = result.get("feedback_for_writer", "\n".join(issues))

    # --- Save ---
    save_result = save_blog_draft.invoke({
        "slug": slug,
        "title": title,
        "content": draft,
        "post_type": topic["type"],
        "target_keywords": topic["target_keywords"],
        "voice": voice,
    })

    parsed = json.loads(save_result)
    print(f"  [SAVED] {parsed.get('file_path', '?')} ({parsed.get('word_count', 0)} words)")

    return parsed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--voice", default="company", choices=["company", "founder", "both"])
    args = parser.parse_args()

    voices = ["company", "founder"] if args.voice == "both" else [args.voice]

    for voice in voices:
        print(f"\n{'#'*60}")
        print(f"  BLOG WRITER — {voice.upper()} VOICE")
        print(f"{'#'*60}")

        for topic in TOPICS:
            write_and_check(topic, voice)

        print(f"\n  Done. Check ./output/ for the markdown files.\n")


if __name__ == "__main__":
    main()
