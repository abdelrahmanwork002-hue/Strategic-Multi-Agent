"""
main.py — CLI entry point for the Strategic Multi-Agent pipeline using standard LangGraph.
"""

import argparse
import json
import logging
import sys
import io
from pathlib import Path

# Force UTF-8 encoding for stdout to handle LLM unicode characters on Windows cp1252
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from langgraph.graph import StateGraph, END, START
from langgraph.checkpoint.memory import MemorySaver

from strategic_agent.interviewer import run_interview
from strategic_agent.state import StrategyState
from strategic_agent.research import research_node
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
    bar = "=" * 70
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
            f"               └─ Source: {item.get('source', 'UNVERIFIED')}"
        )
    print(f"\n  ► Total Weighted Score: {total_score:.2f}")


def render_phase(state: dict, phase: str) -> None:
    if phase == "external_audit":
        print(_section("EXTERNAL AUDIT DOCUMENT TEMPLATE"))
        analysis = state.get("external_analysis", {})
        print(analysis.get("text_analysis", "No textual analysis available."))
        efe = state.get("efe_matrix", [])
        if efe:
            _print_matrix("EFE MATRIX (External Factor Evaluation)", efe)
            
    elif phase == "internal_audit":
        print(_section("INTERNAL AUDIT DOCUMENT TEMPLATE"))
        analysis = state.get("internal_analysis", {})
        print(analysis.get("text_analysis", "No textual analysis available."))
        ife = state.get("ife_matrix", [])
        if ife:
            _print_matrix("IFE MATRIX (Internal Factor Evaluation)", ife)
            
    elif phase == "strategy_formulation":
        print(_section("TOWS STRATEGY DOCUMENT TEMPLATE"))
        strategies = state.get("tows_strategies", [])
        for strat in strategies:
            print(strat)
            
    elif phase == "implementation":
        print(_section("IMPLEMENTATION ROADMAP DOCUMENT TEMPLATE"))
        action = state.get("action_plan", {})
        print(action.get("details", "No implementation roadmap available."))


# ── Conditional Edges ───────────────────────────────────────────────────────

def check_external(state: StrategyState):
    if state.get("audit_validation_status") == "REVISE":
        return "external_audit"
    return "internal_audit"

def check_internal(state: StrategyState):
    if state.get("audit_validation_status") == "REVISE":
        return "internal_audit"
    return "strategy_formulation"

def check_tows(state: StrategyState):
    if state.get("tows_validation_status") == "REVISE":
        return "strategy_formulation"
    return "implementation"

def check_impl(state: StrategyState):
    if state.get("implementation_validation_status") == "REVISE":
        return "implementation"
    return END

# ── Main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Comprehensive Strategic Multi-Agent Pipeline with LangGraph Human-in-the-Loop gates.",
    )
    parser.add_argument("company_name", help="Name of the company to analyze.")
    parser.add_argument("--context_file", help="Path to a file containing pre-compiled company context.", default=None)
    args = parser.parse_args()

    # Step 1: Run General Interviewer Model or Load Context from File
    if args.context_file:
        context_path = Path(args.context_file)
        if context_path.exists():
            logger.info(f"Loading company context from {context_path.resolve()}")
            company_context = context_path.read_text(encoding="utf-8")
        else:
            logger.error(f"Context file {args.context_file} not found! Falling back to interview.")
            company_context = run_interview(args.company_name)
    else:
        company_context = run_interview(args.company_name)

    # Compile the LangGraph StateGraph
    workflow = StateGraph(StrategyState)
    
    workflow.add_node("research", research_node)
    workflow.add_node("external_audit", external_audit_node)
    workflow.add_node("internal_audit", internal_audit_node)
    workflow.add_node("strategy_formulation", strategy_formulation_node)
    workflow.add_node("implementation", implementation_node)
    
    workflow.add_edge(START, "research")
    workflow.add_edge("research", "external_audit")
    workflow.add_conditional_edges("external_audit", check_external)
    workflow.add_conditional_edges("internal_audit", check_internal)
    workflow.add_conditional_edges("strategy_formulation", check_tows)
    workflow.add_conditional_edges("implementation", check_impl)
    
    memory = MemorySaver()
    graph = workflow.compile(
        checkpointer=memory,
        interrupt_after=["external_audit", "internal_audit", "strategy_formulation", "implementation"]
    )
    
    # Run the graph
    config = {"configurable": {"thread_id": "strategy_run_1"}}
    
    initial_state = {
        "company_name": args.company_name,
        "company_context": company_context,
        "external_analysis": {},
        "internal_analysis": {},
        "efe_matrix": [],
        "ife_matrix": [],
        "tows_strategies": [],
        "action_plan": {},
        "source_registry": [],
        "external_feedback": "",
        "internal_feedback": "",
        "tows_feedback": "",
        "implementation_feedback": "",
        "audit_validation_status": "PENDING",
        "tows_validation_status": "PENDING",
        "implementation_validation_status": "PENDING",
        "messages": [],
    }

    # Step 2: Interactive validation loops natively supported by LangGraph
    for event in graph.stream(initial_state, config):
        pass # Let graph run until it interrupts

    while True:
        snapshot = graph.get_state(config)
        
        # If there's no next task, the graph is done.
        if not snapshot.next:
            break
            
        state = snapshot.values
        # Determine which node we just interrupted after. 
        # The 'next' field indicates the node it is suspended BEFORE.
        # But we know what just finished by looking at the state messages or the typical sequence.
        # However, a robust way is checking the structure.
        next_node = snapshot.next[0]
        
        # Determine the phase that just completed based on what we are about to do (or based on last completion)
        # Because conditional edges haven't fired yet during `interrupt_after`, the 'next' is actually the conditional edge routing or the next node.
        # Actually `interrupt_after` suspends *before* following the edges.
        # We can just deduce the phase from the messages or we know it by looking at the last node that modified state.
        last_message = state["messages"][-1].content if state.get("messages") else ""
        
        if "External Audit" in last_message:
            current_phase = "external_audit"
            feedback_key = "external_feedback"
            status_key = "audit_validation_status"
        elif "Internal Audit" in last_message:
            current_phase = "internal_audit"
            feedback_key = "internal_feedback"
            status_key = "audit_validation_status"
        elif "TOWS Matching" in last_message:
            current_phase = "strategy_formulation"
            feedback_key = "tows_feedback"
            status_key = "tows_validation_status"
        elif "Implementation" in last_message:
            current_phase = "implementation"
            feedback_key = "implementation_feedback"
            status_key = "implementation_validation_status"
        else:
            current_phase = "unknown"
            
        # Display the frozen state document export
        render_phase(state, current_phase)
        
        # If the state itself demanded revision (auto-reject mechanism)
        if state.get(status_key) == "REVISE":
            logger.warning("Agent auto-rejected extraction due to missing verifiable sources. Rewinding...")
            graph.invoke(None, config)
            continue
            
        print("\n" + "─" * 70)
        print("ASYNC HITL GATE: AWAITING EXPLICIT SIGNAL")
        print("  Type 'APPROVE' to persist and unlock downstream nodes.")
        print("  Type 'REVISE [Feedback]' to loop execution back to the originating agent.")
        choice = input("Signal (APPROVE / REVISE ...): ").strip()
        
        if choice.upper() == "APPROVE":
            print(f"\n✅ {current_phase} signal accepted. Persisting and proceeding.\n")
            # Update state to clear feedback and set status
            graph.update_state(config, {feedback_key: "", status_key: "APPROVED"})
            # Continue graph
            graph.invoke(None, config)
            
        elif choice.upper().startswith("REVISE"):
            feedback = choice[6:].strip()
            print(f"\n🔄 REVISE signal accepted. Injecting context and rewinding {current_phase}...\n")
            graph.update_state(config, {feedback_key: feedback, status_key: "REVISE"})
            graph.invoke(None, config)
            
        else:
            print("\n❌ Invalid signal. Must be APPROVE or REVISE.")
            # Do nothing, loop repeats and fetches snapshot again without invoking graph

    # Step 3: Save final comprehensive strategic plan to markdown file
    state = graph.get_state(config).values
    output_path = Path("strategic_plan.md")
    
    plan_content = f"""# Strategic Plan for {state['company_name']}
Generated using Fred David's Strategic Management Framework

---

## 1. Executive Summary & Company Context
{state['company_context']}

---

## 2. External Audit Analysis
{state.get('external_analysis', {}).get('text_analysis', '')}

### External Factor Evaluation (EFE) Matrix
| Type | Factor | Weight | Rating | Weighted Score | Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
"""
    for item in state.get('efe_matrix', []):
        ws = item.get('weight', 0) * item.get('rating', 0)
        plan_content += f"| {item.get('type')} | {item.get('factor')} | {item.get('weight', 0):.2f} | {item.get('rating')} | {ws:.2f} | {item.get('source', 'UNVERIFIED')} |\n"

    plan_content += f"""
---

## 3. Internal Audit Analysis
{state.get('internal_analysis', {}).get('text_analysis', '')}

### Internal Factor Evaluation (IFE) Matrix
| Type | Factor | Weight | Rating | Weighted Score | Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
"""
    for item in state.get('ife_matrix', []):
        ws = item.get('weight', 0) * item.get('rating', 0)
        plan_content += f"| {item.get('type')} | {item.get('factor')} | {item.get('weight', 0):.2f} | {item.get('rating')} | {ws:.2f} | {item.get('source', 'UNVERIFIED')} |\n"

    plan_content += f"""
---

## 4. TOWS Strategy Matching Matrix
{state.get('tows_strategies', [''])[0] if state.get('tows_strategies') else ''}

---

## 5. Implementation Roadmap & Control Framework
{state.get('action_plan', {}).get('details', '')}

---
## Appendix: Grounding Source Registry
"""
    for idx, src in enumerate(state.get('source_registry', []), start=1):
        plan_content += f"{idx}. **{src['factor']}** - {src['source']}\n"

    output_path.write_text(plan_content, encoding="utf-8")
    
    word_count = len(plan_content.split())
    
    print("\n" + "=" * 70)
    print("                    STRATEGIC PLAN GENERATION COMPLETE")
    print("=" * 70)
    print(f"✓ File saved: {output_path.resolve()}")
    print(f"✓ Strategic Plan Word Count: {word_count:,} words")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
