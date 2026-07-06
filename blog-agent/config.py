"""Configuration for the Blog Agent."""

COMPETITOR_BLOGS = {
    "langfuse": "https://langfuse.com/blog",
    "langchain": "https://www.langchain.com/blog",
    "arize": "https://arize.com/blog/",
    "maxim": "https://www.getmaxim.ai/blog/",
    "helicone": "https://www.helicone.ai/blog",
    "braintrust": "https://www.braintrust.dev/blog",
    "raindrop": "https://www.raindrop.ai/blog/",
    "galileo": "https://galileo.ai/blog",
    "mlflow": "https://mlflow.org/blog/",
    "posthog": "https://posthog.com/blog/all",
}

# Topics/angles that are uniquely Neatlogs (from the SEO research)
NEATLOGS_DIFFERENTIATORS = [
    "Collaborative agent debugging (engineers + domain experts together)",
    "Shared trace views for non-technical stakeholders",
    "AI Search for root-cause analysis (Fast/Pro modes)",
    "Triage: AI-generated fix suggestions → PR creation",
    "Comments on spans: @mention teammates, discuss in context",
    "Detections: automated rules flagging traces",
    "2-line SDK setup for any framework",
    "The 'intelligence layer for AI agents' category",
    "Silent agent failures — agents that succeed but produce wrong outputs",
    "Dual audience: engineers AND domain experts/PMs/support",
]

# Post types in priority order (from the SEO research)
POST_TYPES = [
    "conceptual",   # Category-defining, definitional (highest priority for new brand)
    "comparison",   # X vs Y, alternatives (highest conversion)
    "tutorial",     # How-to, quickstart (long-tail traffic)
    "educational",  # Complete guides, glossaries (authority building)
]

# What Neatlogs actually does (for accuracy guardrails)
NEATLOGS_PRODUCT_FACTS = """
WHAT NEATLOGS IS:
Neatlogs is a collaborative debugging workspace for AI agent teams. It captures traces of agent runs and lets the whole team (engineers + non-engineers) debug together.

SETUP: 2 lines of Python. Works with OpenAI, Anthropic, Google, LangChain, CrewAI, LangGraph, LlamaIndex, Pydantic AI, AutoGen, OpenAI Agents SDK.

FEATURES:
- Traces: hierarchical span tree showing every LLM call, tool invocation, retrieval step with inputs/outputs/timing
- Comments: @mention teammates on any span, highlight specific parts, discuss in context
- AI Search: natural language queries against traces — Fast mode (quick lookup) or Pro mode (deep root-cause analysis)
- Detections: automated rules that flag traces (4 types: regex, condition, PII, classifier)
- Triage: AI generates fix suggestions from failing traces — problem statement, root cause, code location, improvements. Can dispatch to coding agent for PR creation.
- Experiments: prompt versioning + Playground for testing + label-based production rollback
- Human Evals: custom review forms, assign traces to evaluators, structured quality measurement
- Analytics: 7 configurable dashboard widgets (KPI strip, cost breakdown, time breakdown, error analysis, tool performance, detection trends, arc patterns)
- Alerts: 5 rule types (threshold, per-event, compound, metric threshold, ingestion health) → Slack, email, webhook
- Integrations: GitHub, Slack, Linear, Jira, Notion, Asana, Basecamp
- Data Import: migrate from Langfuse, LangSmith, Braintrust, Raindrop

WHAT NEATLOGS DOES NOT DO:
- Does NOT auto-fix or auto-resolve anything
- Does NOT do "one-click" anything
- Does NOT require repo access (SDK is 2 lines)
- Does NOT do real-time prevention/blocking
- Is NOT just for engineers — the whole team uses it

PRICING: Free tier (50k events/month, 30 days data, 10 users, 10 projects). Enterprise: custom.

KEY DIFFERENTIATOR: LangSmith and Langfuse tell engineers what happened. Neatlogs tells the whole team — and then tells everyone what to do about it.
"""
