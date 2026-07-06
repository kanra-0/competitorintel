"""Run the Blog Content Agent.

Usage:
    python run.py                    # 5 posts, company voice
    python run.py --posts 3          # 3 posts
    python run.py --voice founder    # founder voice
    python run.py --voice both       # runs twice: company + founder
"""

import sys
import os
import argparse

os.environ.setdefault("PYTHONIOENCODING", "utf-8")
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from graph import app


def run(max_posts: int = 5, voice: str = "company"):
    """Run the blog agent."""
    print(f"\n{'#'*70}")
    print(f"  BLOG CONTENT AGENT")
    print(f"  Posts to produce: {max_posts}")
    print(f"  Voice: {voice}")
    print(f"  Output: ./output/")
    print(f"{'#'*70}\n")

    initial_state = {
        "topics": [],
        "current_topic": {},
        "research_brief": "",
        "draft": "",
        "quality_feedback": "",
        "revision_count": 0,
        "completed_posts": [],
        "max_posts": max_posts,
        "voice": voice,
    }

    result = app.invoke(initial_state)

    completed = result.get("completed_posts", [])
    print(f"\n{'#'*70}")
    print(f"  COMPLETE — {len(completed)} posts generated")
    print(f"{'#'*70}")
    for post in completed:
        print(f"  • {post.get('title', '?')} ({post.get('post_type', '?')}, {post.get('word_count', 0)} words)")
        print(f"    File: {post.get('file_path', '?')}")
    print(f"\n{'#'*70}\n")

    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Blog Content Agent")
    parser.add_argument("--posts", type=int, default=5, help="Number of posts to produce")
    parser.add_argument("--voice", type=str, default="company", choices=["company", "founder", "both"], help="Writing voice")
    args = parser.parse_args()

    if args.voice == "both":
        print("\n>>> Running with COMPANY voice...\n")
        run(args.posts, "company")
        print("\n>>> Running with FOUNDER voice...\n")
        run(args.posts, "founder")
    else:
        run(args.posts, args.voice)
