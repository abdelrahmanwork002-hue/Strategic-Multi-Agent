"""
Agent Nodes — each function is a single processing unit in the LangGraph pipeline.

Every node receives the full StrategyState, reads what it needs, calls the LLM,
and returns *only* the keys it is responsible for updating.
"""

import json
import logging
from typing import Any, Dict, List

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage

from strategic_agent.config import MODEL_NAME, MODEL_TEMPERATURE, OPENAI_API_KEY
from strategic_agent.state import StrategyState
from strategic_agent.prompts import (
    EXTERNAL_AUDIT_PROMPT,
    INTERNAL_AUDIT_PROMPT,
    TOWS_MATCHING_PROMPT,
    IMPLEMENTATION_PROMPT,
)

logger = logging.getLogger(__name__)

# ── Shared LLM instance ─────────────────────────────────────────────────────
llm = ChatOpenAI(
    model=MODEL_NAME,
    temperature=MODEL_TEMPERATURE,
    api_key=OPENAI_API_KEY,
)


# ── Helpers ──────────────────────────────────────────────────────────────────

def _parse_json_from_response(text: str) -> Any:
    """Best-effort extraction of a JSON block from an LLM response."""
    # Try to find a fenced JSON block first
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]

    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        logger.warning("Could not parse JSON from LLM response; returning raw text.")
        return text


# ── Node 1: External Audit ──────────────────────────────────────────────────

def external_audit_node(state: StrategyState) -> Dict[str, Any]:
    """Runs PESTEL + Porter's Five Forces → produces structured EFE matrix.

    Reads
    -----
    company_context

    Writes
    ------
    external_analysis, efe_matrix, messages
    """
    context = state["company_context"]
    prompt = EXTERNAL_AUDIT_PROMPT.format(company_context=context)

    logger.info("🌍  External Audit agent invoked")
    response = llm.invoke([HumanMessage(content=prompt)])

    efe_data = _parse_json_from_response(response.content)

    # Normalise: ensure it's always a list of dicts
    if isinstance(efe_data, list):
        efe_matrix = efe_data
    else:
        efe_matrix = [{"factor": str(efe_data), "type": "Unknown", "weight": 0.0, "rating": 0}]

    return {
        "external_analysis": {"raw_response": response.content},
        "efe_matrix": efe_matrix,
        "messages": [AIMessage(content=f"[External Audit] Identified {len(efe_matrix)} external factors.")],
    }


# ── Node 2: Internal Audit ──────────────────────────────────────────────────

def internal_audit_node(state: StrategyState) -> Dict[str, Any]:
    """Runs RBV + Value Chain analysis → produces structured IFE matrix.

    Reads
    -----
    company_context

    Writes
    ------
    internal_analysis, ife_matrix, messages
    """
    context = state["company_context"]
    prompt = INTERNAL_AUDIT_PROMPT.format(company_context=context)

    logger.info("🏢  Internal Audit agent invoked")
    response = llm.invoke([HumanMessage(content=prompt)])

    ife_data = _parse_json_from_response(response.content)

    if isinstance(ife_data, list):
        ife_matrix = ife_data
    else:
        ife_matrix = [{"factor": str(ife_data), "type": "Unknown", "weight": 0.0, "rating": 0}]

    return {
        "internal_analysis": {"raw_response": response.content},
        "ife_matrix": ife_matrix,
        "messages": [AIMessage(content=f"[Internal Audit] Identified {len(ife_matrix)} internal factors.")],
    }


# ── Node 3: Strategy Formulation (TOWS Matching) ────────────────────────────

def strategy_formulation_node(state: StrategyState) -> Dict[str, Any]:
    """Combines EFE & IFE via a TOWS matrix → generates matched strategies.

    Reads
    -----
    efe_matrix, ife_matrix

    Writes
    ------
    tows_strategies, messages
    """
    efe = state.get("efe_matrix", [])
    ife = state.get("ife_matrix", [])

    prompt = TOWS_MATCHING_PROMPT.format(
        ife_matrix=json.dumps(ife, indent=2),
        efe_matrix=json.dumps(efe, indent=2),
    )

    logger.info("🔀  Strategy Formulation (TOWS) agent invoked")
    response = llm.invoke([HumanMessage(content=prompt)])

    return {
        "tows_strategies": [response.content],
        "messages": [AIMessage(content="[TOWS Matching] Strategies formulated.")],
    }


# ── Node 4: Implementation & Control ────────────────────────────────────────

def implementation_node(state: StrategyState) -> Dict[str, Any]:
    """Translates strategies into projects, budgets, milestones, and KPIs.

    Reads
    -----
    tows_strategies

    Writes
    ------
    action_plan, messages
    """
    strategies = state.get("tows_strategies", [])

    prompt = IMPLEMENTATION_PROMPT.format(
        tows_strategies="\n\n".join(strategies),
    )

    logger.info("🚀  Implementation & Control agent invoked")
    response = llm.invoke([HumanMessage(content=prompt)])

    return {
        "action_plan": {"details": response.content},
        "messages": [AIMessage(content="[Implementation] Action plan generated.")],
    }
