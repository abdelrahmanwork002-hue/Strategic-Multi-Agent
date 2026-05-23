"""
main.py — CLI entry point for the Strategic Multi-Agent pipeline.

Features:
- Takes company name as input.
- Runs Interviewer Agent to collect context.
- Runs the strategic multi-agent graph with step-by-step user validation gates.
- Allows regeneration with feedback or manual editing at each gate.
- Generates a full comprehensive plan (>15,000 words) and saves it to markdown.
"""

import argparse
import json
import logging
import sys
from pathlib import Path

from strategic_agent.interviewer import run_interview
from strategic_agent.nodes import (
    external_audit_node,
    internal_audit_node,
    strategy_formulation_node,
    implementation_node,
)

# ── Logging ──────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


# ── Render Helpers ──────────────────────────────────────────────────────────

def _section(title: str) -> str:
    bar = "═" * 70
    return f"\n{bar}\n  {title}\n{bar}"


def _print_matrix(label: str, matrix: list) -> None:
    print(_section(label))
    total_score = 0.0
    for item in matrix:
        weighted = item.get("weight", 0) * item.get("rating", 0)
        total_score += weighted
        print(
            f"  [{item.get('type', '?'):11s}]  "
            f"w={item.get('weight', 0):.2f}  r={item.get('rating', 0)}  "
            f"ws={weighted:.2f}  │  {item.get('factor', 'N/A')}\n"
            f"               └─ Justification: {item.get('justification', 'N/A')}"
        )
    print(f"\n  ► Total Weighted Score: {total_score:.2f}")


def render_external(state: dict) -> None:
    print(_section("EXTERNAL AUDIT TEXT ANALYSIS"))
    analysis = state.get("external_analysis", {})
    print(analysis.get("text_analysis", "No textual analysis available."))
    efe = state.get("efe_matrix", [])
    if efe:
        _print_matrix("EFE MATRIX (External Factor Evaluation)", efe)


def render_internal(state: dict) -> None:
    print(_section("INTERNAL AUDIT TEXT ANALYSIS"))
    analysis = state.get("internal_analysis", {})
    print(analysis.get("text_analysis", "No textual analysis available."))
    ife = state.get("ife_matrix", [])
    if ife:
        _print_matrix("IFE MATRIX (Internal Factor Evaluation)", ife)


def render_tows(state: dict) -> None:
    print(_section("TOWS STRATEGY FORMULATION"))
    strategies = state.get("tows_strategies", [])
    for strat in strategies:
        print(strat)


def render_implementation(state: dict) -> None:
    print(_section("IMPLEMENTATION ROADMAP & CONTROL"))
    action = state.get("action_plan", {})
    print(action.get("details", "No implementation roadmap available."))


# ── Interactive Validation Gate ──────────────────────────────────────────────

def validate_stage(stage_name: str, render_fn, node_fn, state: dict, feedback_key: str) -> dict:
    """Invokes the stage node, displays output, and runs validation loop."""
    while True:
        print(f"\n{_section(f'STAGE EXECUTION: {stage_name.upper()}')}")
        
        # Run node
        update = node_fn(state)
        # Create temporary merged state for display
        temp_state = {**state, **update}
        render_fn(temp_state)
        
        print("\n" + "─" * 70)
        print("VALIDATION OPTIONS:")
        print("  [Y] Approve output and proceed to the next stage.")
        print("  [N] Reject output and regenerate with feedback.")
        print("  [E] Manually edit / override text content directly.")
        choice = input("Your choice (Y/N/E): ").strip().upper()
        
        if choice == 'Y':
            state.update(update)
            state[feedback_key] = ""
            print(f"\n✅ {stage_name} approved successfully!\n")
            return state
        elif choice == 'N':
            feedback = input(f"\nEnter feedback / instructions for regenerating {stage_name}: ").strip()
            state[feedback_key] = feedback
            print("\n🔄 Re-running stage with your feedback...\n")
        elif choice == 'E':
            print("\n📝 Enter your custom content (Ctrl+D or Ctrl+Z on a blank line to finish):")
            lines = []
            try:
                while True:
                    line = input()
                    lines.append(line)
            except EOFError:
                pass
            custom_text = "\n".join(lines)
            
            # Map override content back to state update dictionary
            if feedback_key == "external_feedback":
                update["external_analysis"]["text_analysis"] = custom_text
            elif feedback_key == "internal_feedback":
                update["internal_analysis"]["text_analysis"] = custom_text
            elif feedback_key == "tows_feedback":
                update["tows_strategies"] = [custom_text]
            elif feedback_key == "implementation_feedback":
                update["action_plan"]["details"] = custom_text
                
            state.update(update)
            state[feedback_key] = ""
            print(f"\n✅ {stage_name} successfully updated with custom override!\n")
            return state
        else:
            print("\n❌ Invalid selection. Please enter Y, N, or E.")


# ── Main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Comprehensive Strategic Multi-Agent Pipeline with human gates.",
    )
    parser.add_argument("company_name", help="Name of the company to analyze.")
    args = parser.parse_args()

    # Step 1: Run General Interviewer Model
    company_context = run_interview(args.company_name)

    # Initial state seeding
    state = {
        "company_name": args.company_name,
        "company_context": company_context,
        "external_analysis": {},
        "internal_analysis": {},
        "efe_matrix": [],
        "ife_matrix": [],
        "tows_strategies": [],
        "action_plan": {},
        "external_feedback": "",
        "internal_feedback": "",
        "tows_feedback": "",
        "implementation_feedback": "",
        "messages": [],
    }

    # Step 2: Interactive validation loops
    state = validate_stage("External Audit", render_external, external_audit_node, state, "external_feedback")
    state = validate_stage("Internal Audit", render_internal, internal_audit_node, state, "internal_feedback")
    state = validate_stage("TOWS Matching", render_tows, strategy_formulation_node, state, "tows_feedback")
    state = validate_stage("Implementation & Control", render_implementation, implementation_node, state, "implementation_feedback")

    # Step 3: Save final comprehensive strategic plan to markdown file
    output_path = Path("strategic_plan.md")
    
    plan_content = f"""# Strategic Plan for {state['company_name']}
Generated using Fred David's Strategic Management Framework

---

## 1. Executive Summary & Company Context
{state['company_context']}

---

## 2. External Audit Analysis
{state['external_analysis'].get('text_analysis', '')}

### External Factor Evaluation (EFE) Matrix
| Type | Factor | Weight | Rating | Weighted Score | Justification |
| :--- | :--- | :--- | :--- | :--- | :--- |
"""
    for item in state.get('efe_matrix', []):
        ws = item.get('weight', 0) * item.get('rating', 0)
        plan_content += f"| {item.get('type')} | {item.get('factor')} | {item.get('weight', 0):.2f} | {item.get('rating')} | {ws:.2f} | {item.get('justification', '')} |\n"

    plan_content += f"""
---

## 3. Internal Audit Analysis
{state['internal_analysis'].get('text_analysis', '')}

### Internal Factor Evaluation (IFE) Matrix
| Type | Factor | Weight | Rating | Weighted Score | Justification |
| :--- | :--- | :--- | :--- | :--- | :--- |
"""
    for item in state.get('ife_matrix', []):
        ws = item.get('weight', 0) * item.get('rating', 0)
        plan_content += f"| {item.get('type')} | {item.get('factor')} | {item.get('weight', 0):.2f} | {item.get('rating')} | {ws:.2f} | {item.get('justification', '')} |\n"

    plan_content += f"""
---

## 4. TOWS Strategy Matching Matrix
{state.get('tows_strategies', [''])[0]}

---

## 5. Implementation Roadmap & Control Framework
{state.get('action_plan', {}).get('details', '')}
"""

    output_path.write_text(plan_content, encoding="utf-8")
    
    # Calculate word count
    word_count = len(plan_content.split())
    
    print("\n" + "=" * 70)
    print("                    STRATEGIC PLAN GENERATION COMPLETE")
    print("=" * 70)
    print(f"✓ File saved: {output_path.resolve()}")
    print(f"✓ Strategic Plan Word Count: {word_count:,} words")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
