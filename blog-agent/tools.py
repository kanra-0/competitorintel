"""Tools for the Blog Agent — scraping, research, writing utilities."""

import json
import time
import re
import requests
from bs4 import BeautifulSoup
from langchain_core.tools import tool
from config import COMPETITOR_BLOGS


@tool
def scrape_competitor_blog(competitor: str, max_posts: int = 20) -> str:
    """Scrape a competitor's blog to extract post titles and topics.

    Args:
        competitor: Name of the competitor (langfuse, langchain, arize, maxim, helicone, braintrust, raindrop, galileo, mlflow, posthog)
        max_posts: Maximum number of posts to extract (default 20)
    """
    url = COMPETITOR_BLOGS.get(competitor.lower())
    if not url:
        return json.dumps({"error": f"Unknown competitor: {competitor}. Valid: {list(COMPETITOR_BLOGS.keys())}"})

    try:
        resp = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0 (compatible; neatlogs-blog-agent/1.0)"})
        if resp.status_code != 200:
            return json.dumps({"error": f"HTTP {resp.status_code} from {url}"})

        soup = BeautifulSoup(resp.text, "html.parser")

        posts = []

        # Extract links that look like blog posts
        for a in soup.find_all("a", href=True):
            href = a.get("href", "")
            text = a.get_text(strip=True)

            # Filter for blog post links (has text, reasonable length, looks like a post)
            if not text or len(text) < 15 or len(text) > 200:
                continue

            # Must be a blog-like path
            if "/blog/" in href or "/blog-" in href:
                full_url = href if href.startswith("http") else f"{url.rstrip('/')}/{href.lstrip('/')}"
                posts.append({"title": text, "url": full_url})

        # Deduplicate by title
        seen_titles = set()
        unique_posts = []
        for p in posts:
            title_key = p["title"].lower().strip()
            if title_key not in seen_titles:
                seen_titles.add(title_key)
                unique_posts.append(p)

        return json.dumps({
            "competitor": competitor,
            "blog_url": url,
            "total_posts_found": len(unique_posts),
            "posts": unique_posts[:max_posts],
        })

    except Exception as e:
        return json.dumps({"error": str(e)[:200], "competitor": competitor})


@tool
def scrape_post_content(url: str) -> str:
    """Scrape the full content of a specific blog post for deep research.

    Args:
        url: The full URL of the blog post to scrape
    """
    try:
        resp = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0 (compatible; neatlogs-blog-agent/1.0)"})
        if resp.status_code != 200:
            return json.dumps({"error": f"HTTP {resp.status_code} from {url}"})

        soup = BeautifulSoup(resp.text, "html.parser")

        # Remove script, style, nav, footer
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        # Try to find the article content
        article = soup.find("article") or soup.find("main") or soup.find("div", class_=re.compile(r"content|post|article|blog"))

        if article:
            text = article.get_text(separator="\n", strip=True)
        else:
            text = soup.get_text(separator="\n", strip=True)

        # Extract headings for structure analysis
        headings = []
        for h in soup.find_all(["h1", "h2", "h3"]):
            headings.append({"level": h.name, "text": h.get_text(strip=True)})

        # Truncate to avoid token explosion
        text = text[:5000]

        return json.dumps({
            "url": url,
            "content_preview": text,
            "headings": headings[:20],
            "word_count": len(text.split()),
        })

    except Exception as e:
        return json.dumps({"error": str(e)[:200], "url": url})


@tool
def search_topic_landscape(topic: str) -> str:
    """Research what already exists on a topic across the web (HN, Reddit, Dev.to).

    Helps understand what angles are taken, what questions people ask,
    and where gaps exist.

    Args:
        topic: The topic to research (e.g., "agent observability", "CrewAI debugging")
    """
    results = []

    # HN search
    try:
        resp = requests.get(
            "https://hn.algolia.com/api/v1/search",
            params={"query": topic, "tags": "story", "hitsPerPage": 10},
            timeout=10,
        )
        if resp.status_code == 200:
            for hit in resp.json().get("hits", [])[:10]:
                results.append({
                    "source": "hackernews",
                    "title": hit.get("title", ""),
                    "url": hit.get("url", ""),
                    "points": hit.get("points", 0),
                    "comments": hit.get("num_comments", 0),
                })
    except Exception:
        pass

    time.sleep(0.5)

    # Reddit search
    try:
        resp = requests.get(
            "https://www.reddit.com/search.json",
            params={"q": topic, "sort": "relevance", "limit": 10, "t": "year"},
            headers={"User-Agent": "neatlogs-blog-agent/1.0"},
            timeout=10,
        )
        if resp.status_code == 200:
            for post in resp.json().get("data", {}).get("children", []):
                d = post.get("data", {})
                results.append({
                    "source": "reddit",
                    "title": d.get("title", ""),
                    "subreddit": d.get("subreddit", ""),
                    "url": f"https://reddit.com{d.get('permalink', '')}",
                    "score": d.get("score", 0),
                    "comments": d.get("num_comments", 0),
                })
    except Exception:
        pass

    time.sleep(0.5)

    # Dev.to search
    try:
        resp = requests.get(
            "https://dev.to/api/articles",
            params={"tag": topic.replace(" ", "").lower()[:20], "per_page": 10},
            timeout=10,
        )
        if resp.status_code == 200:
            for a in resp.json()[:10]:
                results.append({
                    "source": "devto",
                    "title": a.get("title", ""),
                    "url": a.get("url", ""),
                    "reactions": a.get("positive_reactions_count", 0),
                    "comments": a.get("comments_count", 0),
                })
    except Exception:
        pass

    return json.dumps({
        "topic": topic,
        "total_results": len(results),
        "landscape": results,
    })


@tool
def save_blog_draft(slug: str, title: str, content: str, post_type: str, target_keywords: str, voice: str = "company") -> str:
    """Save a finalized blog post draft as a markdown file.

    Args:
        slug: URL-friendly slug for the file (e.g., "what-is-agent-observability")
        title: The blog post title
        content: The full markdown content of the blog post
        post_type: Type of post (conceptual, comparison, tutorial, educational)
        target_keywords: Comma-separated target keywords
        voice: Writing voice used (founder, company)
    """
    from pathlib import Path
    from datetime import datetime, timezone

    output_dir = Path(__file__).parent / "output"
    output_dir.mkdir(exist_ok=True)

    file_path = output_dir / f"{slug}.md"

    # Add frontmatter
    frontmatter = f"""---
title: "{title}"
slug: "{slug}"
type: {post_type}
voice: {voice}
keywords: "{target_keywords}"
status: draft
generated_at: "{datetime.now(timezone.utc).isoformat()}"
---

"""

    file_path.write_text(frontmatter + content, encoding="utf-8")

    return json.dumps({
        "status": "saved",
        "file_path": str(file_path),
        "slug": slug,
        "title": title,
        "word_count": len(content.split()),
        "post_type": post_type,
        "voice": voice,
    })


ALL_TOOLS = [scrape_competitor_blog, scrape_post_content, search_topic_landscape, save_blog_draft]
