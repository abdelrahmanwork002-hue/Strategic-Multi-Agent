"""
Graph Assembly — wires the agent nodes into a LangGraph StateGraph.

Execution topology:

    [START] ──┬──> external_audit ──┐
              └──> internal_audit  ──┼──> formulate_strategy ──> implement_and_control ──> [END]

External and Internal audits run **in parallel**; the TOWS formulation node
waits for both to finish before executing (LangGraph handles the fan-in
automatically when two edges point to the same node).
"""

from langgraph.graph import StateGraph, START, END

from strategic_agent.state import StrategyState
from strategic_agent.nodes import (
    external_audit_node,
    internal_audit_node,
    strategy_formulation_node,
    implementation_node,
)


def build_graph() -> StateGraph:
    """Construct and return the compiled strategic-planning graph."""

    workflow = StateGraph(StrategyState)

    # ── Register nodes ───────────────────────────────────────────────────
    workflow.add_node("external_audit", external_audit_node)
    workflow.add_node("internal_audit", internal_audit_node)
    workflow.add_node("formulate_strategy", strategy_formulation_node)
    workflow.add_node("implement_and_control", implementation_node)

    # ── Parallel fan-out: both audits start simultaneously ───────────────
    workflow.add_edge(START, "external_audit")
    workflow.add_edge(START, "internal_audit")

    # ── Fan-in: TOWS node waits for BOTH audits ─────────────────────────
    workflow.add_edge("external_audit", "formulate_strategy")
    workflow.add_edge("internal_audit", "formulate_strategy")

    # ── Sequential tail ──────────────────────────────────────────────────
    workflow.add_edge("formulate_strategy", "implement_and_control")
    workflow.add_edge("implement_and_control", END)

    return workflow.compile()


# Pre-built application instance for convenience
app = build_graph()
