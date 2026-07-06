"""Tools for the Competitive Intelligence System.

Scraping tools for: websites, GitHub issues/discussions, HN, Reddit, Product Hunt.
"""

import json
import time
import re
import os
import requests
from bs4 import BeautifulSoup
from langchain_core.tools import tool
from config import COMPETITOR_URLS, GITHUB_REPOS


def _fetch_page(url: str, timeout: int = 15) -> str:
    """Fetch a URL and return cleaned text content."""
    try:
        resp = requests.get(
            url,
            timeout=timeout,
            headers={"User-Agent": "Mozilla/5.0 (compatible; neatlogs-intel/1.0)"},
        )
        if resp.status_code != 200:
            return json.dumps({"error": f"HTTP {resp.status_code}", "url": url})

        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
            tag.decompose()

        article = soup.find("article") or soup.find("main") or soup.find("div", class_=re.compile(r"content|post|article"))
        text = (article or soup).get_text(separator="\n", strip=True)

        # Extract headings
        headings = [h.get_text(strip=True) for h in soup.find_all(["h1", "h2", "h3"])[:20]]

        return json.dumps({
            "url": url,
            "text": text[:8000],
            "headings": headings,
            "word_count": len(text.split()),
        })
    except Exception as e:
        return json.dumps({"error": str(e)[:200], "url": url})


@tool
def scrape_landing_page(competitor: str) -> str:
    """Scrape a competitor's landing page for positioning, hero copy, features, and social proof.

    Args:
        competitor: Competitor name (langfuse, helicone, arize, braintrust, etc.)
    """
    urls = COMPETITOR_URLS.get(competitor, {})
    landing_url = urls.get("landing")
    if not landing_url:
        return json.dumps({"error": f"No landing URL for {competitor}"})

    return _fetch_page(landing_url)


@tool
def scrape_pricing_page(competitor: str) -> str:
    """Scrape a competitor's pricing page for tier details, limits, and free tier info.

    Args:
        competitor: Competitor name
    """
    urls = COMPETITOR_URLS.get(competitor, {})
    pricing_url = urls.get("pricing")
    if not pricing_url:
        return json.dumps({"error": f"No pricing URL for {competitor}", "available_urls": list(urls.keys())})

    return _fetch_page(pricing_url)


@tool
def scrape_features_page(competitor: str) -> str:
    """Scrape a competitor's features/docs page for capability details.

    Args:
        competitor: Competitor name
    """
    urls = COMPETITOR_URLS.get(competitor, {})
    # Try multiple feature-related URLs
    for key in ["features", "products", "docs", "solutions_observability", "llms_txt"]:
        if key in urls and urls[key]:
            result = _fetch_page(urls[key])
            parsed = json.loads(result)
            if "error" not in parsed:
                return result

    return json.dumps({"error": f"No accessible features page for {competitor}", "tried": list(urls.keys())})


@tool
def scrape_changelog(competitor: str) -> str:
    """Scrape a competitor's changelog for recent product updates.

    Args:
        competitor: Competitor name
    """
    urls = COMPETITOR_URLS.get(competitor, {})
    changelog_url = urls.get("changelog")
    if not changelog_url:
        return json.dumps({"error": f"No changelog URL for {competitor}"})

    return _fetch_page(changelog_url)


@tool
def scrape_github_issues(competitor: str, issue_type: str = "all", max_results: int = 15) -> str:
    """Scrape GitHub issues for a competitor — feature requests, bugs, and user pain.

    Args:
        competitor: Competitor name (must have a GitHub repo in config)
        issue_type: "bugs", "features", "most_upvoted", or "all"
        max_results: Maximum issues to return (default 15)
    """
    repo = GITHUB_REPOS.get(competitor)
    if not repo:
        return json.dumps({"error": f"No GitHub repo configured for {competitor}", "available": list(GITHUB_REPOS.keys())})

    headers = {"Accept": "application/vnd.github.v3+json"}
    github_token = os.getenv("GITHUB_TOKEN")
    if github_token:
        headers["Authorization"] = f"token {github_token}"

    results = []

    if issue_type in ("bugs", "all"):
        time.sleep(1)
        try:
            resp = requests.get(
                f"https://api.github.com/repos/{repo}/issues",
                params={"state": "open", "labels": "bug", "sort": "created", "direction": "desc", "per_page": min(max_results, 10)},
                headers=headers,
                timeout=10,
            )
            if resp.status_code == 200:
                for i in resp.json():
                    if i.get("pull_request"):
                        continue
                    results.append({
                        "type": "bug",
                        "title": i.get("title", ""),
                        "comments": i.get("comments", 0),
                        "reactions": i.get("reactions", {}).get("+1", 0),
                        "created_at": i.get("created_at", ""),
                        "url": i.get("html_url", ""),
                    })
        except Exception:
            pass

    if issue_type in ("features", "all"):
        time.sleep(1)
        try:
            resp = requests.get(
                "https://api.github.com/search/issues",
                params={"q": f"repo:{repo} is:issue is:open label:feature,enhancement,\"feature request\" sort:reactions-+1-desc", "per_page": min(max_results, 10)},
                headers=headers,
                timeout=10,
            )
            if resp.status_code == 200:
                for i in resp.json().get("items", []):
                    results.append({
                        "type": "feature_request",
                        "title": i.get("title", ""),
                        "comments": i.get("comments", 0),
                        "reactions": i.get("reactions", {}).get("+1", 0),
                        "created_at": i.get("created_at", ""),
                        "url": i.get("html_url", ""),
                    })
        except Exception:
            pass

    if issue_type in ("most_upvoted", "all"):
        time.sleep(1)
        try:
            resp = requests.get(
                "https://api.github.com/search/issues",
                params={"q": f"repo:{repo} is:issue is:open sort:reactions-+1-desc", "per_page": min(max_results, 10)},
                headers=headers,
                timeout=10,
            )
            if resp.status_code == 200:
                for i in resp.json().get("items", []):
                    results.append({
                        "type": "most_upvoted",
                        "title": i.get("title", ""),
                        "comments": i.get("comments", 0),
                        "reactions": i.get("reactions", {}).get("+1", 0),
                        "created_at": i.get("created_at", ""),
                        "url": i.get("html_url", ""),
                        "labels": [l["name"] for l in i.get("labels", [])],
                    })
        except Exception:
            pass

    # Deduplicate
    seen = set()
    unique = []
    for r in results:
        if r["title"] not in seen:
            seen.add(r["title"])
            unique.append(r)

    return json.dumps({
        "competitor": competitor,
        "repo": repo,
        "total_issues": len(unique),
        "issues": unique[:max_results],
    })


@tool
def scrape_github_discussions(competitor: str, max_results: int = 10) -> str:
    """Scrape GitHub Discussions for user questions, feature ideas, and community sentiment.

    Args:
        competitor: Competitor name (must have a GitHub repo)
        max_results: Maximum discussions to return
    """
    repo = GITHUB_REPOS.get(competitor)
    if not repo:
        return json.dumps({"error": f"No GitHub repo for {competitor}"})

    headers = {"Accept": "application/vnd.github.v3+json"}
    github_token = os.getenv("GITHUB_TOKEN")
    if github_token:
        headers["Authorization"] = f"token {github_token}"

    try:
        resp = requests.get(
            f"https://api.github.com/repos/{repo}/discussions",
            params={"per_page": max_results},
            headers=headers,
            timeout=10,
        )
        if resp.status_code == 200:
            discussions = resp.json()
            results = []
            for d in discussions[:max_results]:
                results.append({
                    "title": d.get("title", ""),
                    "category": d.get("category", {}).get("name", ""),
                    "comments": d.get("comments", 0),
                    "created_at": d.get("created_at", ""),
                    "url": d.get("html_url", ""),
                })
            return json.dumps({"competitor": competitor, "discussions": results})
        else:
            return json.dumps({"error": f"HTTP {resp.status_code}", "competitor": competitor})
    except Exception as e:
        return json.dumps({"error": str(e)[:200], "competitor": competitor})


@tool
def search_hn_sentiment(competitor: str, max_results: int = 10) -> str:
    """Search Hacker News for discussions and sentiment about a competitor.

    Args:
        competitor: Competitor name or product name to search for
        max_results: Maximum results to return
    """
    try:
        resp = requests.get(
            "https://hn.algolia.com/api/v1/search",
            params={"query": competitor, "tags": "(story,comment)", "hitsPerPage": max_results},
            timeout=10,
        )
        if resp.status_code == 200:
            hits = resp.json().get("hits", [])
            results = []
            for h in hits:
                text = h.get("title") or h.get("comment_text", "")
                text = re.sub(r"<[^>]+>", " ", text).strip()[:300]
                results.append({
                    "type": "story" if h.get("title") else "comment",
                    "text": text,
                    "points": h.get("points", 0) or 0,
                    "num_comments": h.get("num_comments", 0) or 0,
                    "created_at": h.get("created_at", ""),
                    "url": h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID', '')}",
                })
            return json.dumps({"competitor": competitor, "total": len(results), "results": results})
        else:
            return json.dumps({"error": f"HTTP {resp.status_code}", "competitor": competitor})
    except Exception as e:
        return json.dumps({"error": str(e)[:200], "competitor": competitor})


@tool
def search_reddit_sentiment(competitor: str, max_results: int = 10) -> str:
    """Search Reddit for discussions and sentiment about a competitor.

    Args:
        competitor: Competitor name to search for
        max_results: Maximum results
    """
    try:
        resp = requests.get(
            "https://www.reddit.com/search.json",
            params={"q": competitor, "sort": "relevance", "limit": max_results, "t": "year"},
            headers={"User-Agent": f"neatlogs-intel/1.0 (researching {competitor})"},
            timeout=10,
        )
        if resp.status_code == 200:
            posts = resp.json().get("data", {}).get("children", [])
            results = []
            for p in posts:
                d = p.get("data", {})
                results.append({
                    "title": d.get("title", ""),
                    "subreddit": d.get("subreddit", ""),
                    "score": d.get("score", 0),
                    "num_comments": d.get("num_comments", 0),
                    "url": f"https://reddit.com{d.get('permalink', '')}",
                })
            return json.dumps({"competitor": competitor, "total": len(results), "results": results})
        elif resp.status_code == 429:
            return json.dumps({"error": "Reddit rate limited — try again later", "competitor": competitor})
        else:
            return json.dumps({"error": f"HTTP {resp.status_code}", "competitor": competitor})
    except Exception as e:
        return json.dumps({"error": str(e)[:200], "competitor": competitor})


@tool
def save_competitor_report(competitor: str, report_content: str) -> str:
    """Save a completed competitor analysis report as markdown.

    Args:
        competitor: Competitor name (used for filename)
        report_content: Full markdown report content
    """
    from pathlib import Path
    output_dir = Path(__file__).parent / "output" / "competitors"
    output_dir.mkdir(parents=True, exist_ok=True)

    file_path = output_dir / f"{competitor}.md"
    file_path.write_text(report_content, encoding="utf-8")

    return json.dumps({"status": "saved", "path": str(file_path), "competitor": competitor})


@tool
def save_feature_matrix(matrix_content: str) -> str:
    """Save the feature comparison matrix as both markdown and JSON.

    Args:
        matrix_content: JSON string of the feature matrix data
    """
    from pathlib import Path
    from datetime import datetime, timezone

    output_dir = Path(__file__).parent / "output"
    history_dir = output_dir / "history"
    output_dir.mkdir(parents=True, exist_ok=True)
    history_dir.mkdir(parents=True, exist_ok=True)

    # Save current version
    (output_dir / "matrix.json").write_text(matrix_content, encoding="utf-8")

    # Save timestamped version for diff
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    (history_dir / f"matrix_{ts}.json").write_text(matrix_content, encoding="utf-8")

    return json.dumps({"status": "saved", "path": str(output_dir / "matrix.json"), "history": str(history_dir / f"matrix_{ts}.json")})


ALL_TOOLS = [
    scrape_landing_page,
    scrape_pricing_page,
    scrape_features_page,
    scrape_changelog,
    scrape_github_issues,
    scrape_github_discussions,
    search_hn_sentiment,
    search_reddit_sentiment,
    save_competitor_report,
    save_feature_matrix,
]
