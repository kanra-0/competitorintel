"""Run the Competitive Intelligence System.

Usage:
    python run.py                      # All 12 competitors
    python run.py --competitors 3      # First 3 only (for testing)
    python run.py --only langfuse helicone  # Specific competitors
"""

import sys
import os
import json
import argparse
from pathlib import Path

os.environ.setdefault("PYTHONIOENCODING", "utf-8")
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from graph import app
from config import COMPETITORS


def run(competitors: list[str]):
    """Run the competitive intelligence system."""
    print(f"\n{'#'*70}")
    print(f"  COMPETITIVE INTELLIGENCE SYSTEM")
    print(f"  Competitors: {len(competitors)}")
    print(f"  {', '.join(competitors)}")
    print(f"{'#'*70}\n")

    initial_state = {
        "competitors_to_process": competitors,
        "current_competitor": "",
        "scraper_data": {},
        "sentiment_data": {},
        "comparison_reports": {},
        "reconciled_matrix": {},
        "recommendations": [],
        "completed": [],
        "errors": [],
    }

    result = app.invoke(initial_state)

    # Summary
    print(f"\n{'#'*70}")
    print(f"  COMPLETE")
    print(f"{'#'*70}")
    print(f"  Processed: {len(result.get('completed', []))}/{len(competitors)}")
    if result.get("errors"):
        print(f"  Errors: {len(result['errors'])}")
        for e in result["errors"]:
            print(f"    - {e}")

    recommendations = result.get("recommendations", [])
    if recommendations and not isinstance(recommendations[0], dict) or (isinstance(recommendations[0], dict) and "parse_error" not in recommendations[0]):
        print(f"\n  RECOMMENDATIONS ({len(recommendations)}):")
        for r in recommendations:
            if isinstance(r, dict) and "verdict" in r:
                print(f"    [{r.get('verdict')}] {r.get('category', '?')} — {r.get('reasoning', '')[:80]}")

    print(f"\n  Output files:")
    output_dir = Path(__file__).parent / "output"
    print(f"    Matrix: {output_dir / 'matrix.json'}")
    print(f"    Recommendations: {output_dir / 'recommendations.json'}")
    print(f"    Per-competitor: {output_dir / 'competitors/'}")
    print(f"\n{'#'*70}\n")

    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Competitive Intelligence System")
    parser.add_argument("--competitors", type=int, default=None, help="Limit to first N competitors")
    parser.add_argument("--only", nargs="+", default=None, help="Specific competitors to analyze")
    args = parser.parse_args()

    if args.only:
        targets = args.only
    elif args.competitors:
        targets = COMPETITORS[:args.competitors]
    else:
        targets = COMPETITORS

    run(targets)
