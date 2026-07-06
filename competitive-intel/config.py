"""Configuration for the Competitive Intelligence System."""

import json
from pathlib import Path

# Load competitor URLs
URLS_PATH = Path(__file__).parent / "competitor_urls.json"
COMPETITOR_URLS = json.loads(URLS_PATH.read_text(encoding="utf-8"))

# Competitors to analyze
COMPETITORS = [
    "langfuse",
    "langsmith",
    "helicone",
    "arize",
    "maxim",
    "braintrust",
    "raindrop",
    "galileo",
    "latitude",
    "agentops",
    "patronus",
    "pydantic_logfire",
    "laminar",
    "comet_opik",
    "datadog",
    "judgment_labs",
]

# GitHub repos for issue/discussion scraping
GITHUB_REPOS = {
    "langfuse": "langfuse/langfuse",
    "helicone": "helicone/helicone",
    "arize": "Arize-ai/phoenix",
    "agentops": "AgentOps-AI/agentops",
    "braintrust": "braintrustdata/braintrust",
    "pydantic_logfire": "pydantic/logfire",
    "laminar": "lmnr-ai/lmnr",
    "comet_opik": "comet-ml/opik",
    "judgment_labs": "judgment-labs/judgeval",
}

# Feature taxonomy — the standard framework for comparison
FEATURE_TAXONOMY = {
    "tracing": "Trace capture, span visualization, timeline view, span tree, distributed tracing",
    "prompt_management": "Prompt versioning, playground, rollback, labels, A/B testing, variables",
    "evaluations": "Automated evals, human evals, LLM-as-judge, custom scoring, datasets, experiments",
    "collaboration": "Comments on traces/spans, @mentions, shared views, non-engineer access, team workspace",
    "detections_alerts": "Automated rules, regex/condition/classifier matching, notifications, threshold alerts",
    "ai_analysis": "AI-powered root cause analysis, natural language search, investigation agent",
    "fix_generation": "Triage suggestions, PR creation, coding agent dispatch, fix recommendations",
    "integrations": "Framework support count, model providers, no-code platforms, developer tools",
    "pricing": "Free tier limits, per-event pricing, seat-based, enterprise options",
    "self_hosting": "Open-source, on-prem deployment, self-hostable, cloud-only",
    "data_import_export": "Migration from other tools, data portability, export options",
    "guardrails_safety": "Content filtering, PII detection, output validation, safety rules",
    "cost_tracking": "Token usage monitoring, cost attribution, budget alerts, spend analytics",
    "session_user_tracking": "Session grouping, user identification, conversation threading",
    "gateway_proxy": "Request routing, caching, rate limiting, load balancing",
}

# Neatlogs product facts for comparison
NEATLOGS_FEATURES = {
    "tracing": {
        "has": True,
        "details": "Hierarchical span tree, timeline view, every LLM call/tool invocation/retrieval step with inputs/outputs/timing. 2-line SDK setup.",
    },
    "prompt_management": {
        "has": True,
        "details": "Experiments: prompt versioning, Playground for testing, label-based production rollback. neatlogs.get_prompt() API.",
    },
    "evaluations": {
        "has": True,
        "details": "Human Evals with custom forms, assign traces to evaluators, structured quality measurement. Voting (thumbs up/down) on spans.",
    },
    "collaboration": {
        "has": True,
        "details": "Comments on any span with @mentions, highlight specific parts of inputs/outputs, emoji reactions. Shared trace views for non-engineers.",
    },
    "detections_alerts": {
        "has": True,
        "details": "4 detection types (regex, condition, PII, classifier). 5 alert rule types (threshold, per-event, compound, metric threshold, ingestion health). Slack/email/webhook.",
    },
    "ai_analysis": {
        "has": True,
        "details": "AI Search with Fast mode (quick lookup) and Pro mode (deep root-cause analysis). Natural language queries across all traces. Stateful follow-up questions.",
    },
    "fix_generation": {
        "has": True,
        "details": "Triage: AI generates fix suggestions (problem statement, root cause, code location, improvements). Can dispatch to Cursor Cloud Agents for PR creation.",
    },
    "integrations": {
        "has": True,
        "details": "OpenAI, Anthropic, Google, LangChain, CrewAI, LangGraph, LlamaIndex, Pydantic AI, AutoGen, OpenAI Agents SDK. GitHub, Slack, Linear, Jira, Notion, Asana, Basecamp.",
    },
    "pricing": {
        "has": True,
        "details": "Free tier: 50k events/month, 30 days data, 10 users, 10 projects. Enterprise: custom, unlimited + on-prem + SLA.",
    },
    "self_hosting": {
        "has": False,
        "details": "Cloud-only. SDK is MIT open-source but platform is not self-hostable.",
    },
    "data_import_export": {
        "has": True,
        "details": "Import from Langfuse, LangSmith, Braintrust, Raindrop. Imported traces carry source markers.",
    },
    "guardrails_safety": {
        "has": True,
        "details": "PII Detection (built-in, auto-scans spans). Classifier detections for semantic checks.",
    },
    "cost_tracking": {
        "has": True,
        "details": "Analytics dashboard with cost breakdown widget. Token usage per span visible in traces.",
    },
    "session_user_tracking": {
        "has": True,
        "details": "Sessions, user identification, workflow naming. Traces grouped by session.",
    },
    "gateway_proxy": {
        "has": False,
        "details": "Not a proxy/gateway. Observability-only — does not sit in the request path.",
    },
}
