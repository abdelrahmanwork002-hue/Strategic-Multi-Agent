"""
main.py — CLI entry point for the Strategic Multi-Agent pipeline.

Usage:
    python -m strategic_agent.main "Your company context here..."
    python -m strategic_agent.main --file context.txt
"""

import argparse
import json
import logging
import sys
from pathlib import Path

from strategic_agent.graph import app


# ── Logging ──────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


# ── Pretty-print helpers ────────────────────────────────────────────────────

def _section(title: str) -> str:
    bar = "═" * 60
    return f"\n{bar}\n  {title}\n{bar}"


def _print_matrix(label: str, matrix: list) -> None:
    print(_section(label))
    total_score = 0.0
    for item in matrix:
        weighted = item.get("weight", 0) * item.get("rating", 0)
        total_score += weighted
        print(
            f"  [{item.get('type', '?'):10s}]  "
            f"w={item.get('weight', 0):.2f}  r={item.get('rating', 0)}  "
            f"ws={weighted:.2f}  │  {item.get('factor', 'N/A')}"
        )
    print(f"\n  ► Total Weighted Score: {total_score:.2f}")


def _print_result(result: dict) -> None:
    """Render the final StrategyState in a human-readable format."""

    # EFE Matrix
    efe = result.get("efe_matrix", [])
    if efe and isinstance(efe[0], dict):
        _print_matrix("EFE MATRIX  (External Factor Evaluation)", efe)
    else:
        print(_section("EFE MATRIX"))
        print(json.dumps(efe, indent=2))

    # IFE Matrix
    ife = result.get("ife_matrix", [])
    if ife and isinstance(ife[0], dict):
        _print_matrix("IFE MATRIX  (Internal Factor Evaluation)", ife)
    else:
        print(_section("IFE MATRIX"))
        print(json.dumps(ife, indent=2))

    # TOWS Strategies
    print(_section("TOWS STRATEGIES"))
    for i, strat in enumerate(result.get("tows_strategies", []), 1):
        print(f"\n--- Strategy Block {i} ---")
        print(strat)

    # Action Plan
    print(_section("IMPLEMENTATION & CONTROL"))
    action = result.get("action_plan", {})
    print(action.get("details", json.dumps(action, indent=2)))


# ── Main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the Strategic Multi-Agent planning pipeline.",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("context", nargs="?", help="Company context as a string.")
    group.add_argument("--file", "-f", type=Path, help="Path to a .txt file with company context.")
    args = parser.parse_args()

    if args.file:
        company_context = args.file.read_text(encoding="utf-8").strip()
    else:
        company_context = args.context

    if not company_context:
        print("Error: empty company context.", file=sys.stderr)
        sys.exit(1)

    logger.info("Starting strategic analysis pipeline …")

    # Seed the initial state
    initial_state = {
        "company_context": company_context,
        "external_analysis": {},
        "internal_analysis": {},
        "efe_matrix": [],
        "ife_matrix": [],
        "tows_strategies": [],
        "action_plan": {},
        "messages": [],
    }

    # Run the graph end-to-end
    result = app.invoke(initial_state)

    _print_result(result)
    logger.info("Pipeline complete ✓")


if __name__ == "__main__":
    main()
