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

from strategic_agent.config import MODEL_NAME, MODEL_TEMPERATURE, API_KEY, BASE_URL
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
    api_key=API_KEY,
    base_url=BASE_URL,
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
    company_context, external_feedback

    Writes
    ------
    external_analysis, efe_matrix, messages
    """
    context = state["company_context"]
    feedback = state.get("external_feedback") or "None"
    prompt = EXTERNAL_AUDIT_PROMPT.format(company_context=context, feedback=feedback)

    logger.info("🌍  External Audit agent invoked")
    response = llm.invoke([HumanMessage(content=prompt)])

    efe_data = _parse_json_from_response(response.content)

    if isinstance(efe_data, dict):
        text_analysis = efe_data.get("text_analysis", "")
        efe_matrix = efe_data.get("efe_matrix", [])
    else:
        text_analysis = str(efe_data)
        efe_matrix = []

    return {
        "external_analysis": {
            "raw_response": response.content,
            "text_analysis": text_analysis,
        },
        "efe_matrix": efe_matrix,
        "messages": [AIMessage(content=f"[External Audit] Identified {len(efe_matrix)} external factors.")],
    }


# ── Node 2: Internal Audit ──────────────────────────────────────────────────

def internal_audit_node(state: StrategyState) -> Dict[str, Any]:
    """Runs RBV + Value Chain analysis → produces structured IFE matrix.

    Reads
    -----
    company_context, internal_feedback

    Writes
    ------
    internal_analysis, ife_matrix, messages
    """
    context = state["company_context"]
    feedback = state.get("internal_feedback") or "None"
    prompt = INTERNAL_AUDIT_PROMPT.format(company_context=context, feedback=feedback)

    logger.info("🏢  Internal Audit agent invoked")
    response = llm.invoke([HumanMessage(content=prompt)])

    ife_data = _parse_json_from_response(response.content)

    if isinstance(ife_data, dict):
        text_analysis = ife_data.get("text_analysis", "")
        ife_matrix = ife_data.get("ife_matrix", [])
    else:
        text_analysis = str(ife_data)
        ife_matrix = []

    return {
        "internal_analysis": {
            "raw_response": response.content,
            "text_analysis": text_analysis,
        },
        "ife_matrix": ife_matrix,
        "messages": [AIMessage(content=f"[Internal Audit] Identified {len(ife_matrix)} internal factors.")],
    }


# ── Node 3: Strategy Formulation (TOWS Matching) ────────────────────────────

def strategy_formulation_node(state: StrategyState) -> Dict[str, Any]:
    """Combines EFE & IFE via a TOWS matrix → generates matched strategies.

    Reads
    -----
    efe_matrix, ife_matrix, tows_feedback

    Writes
    ------
    tows_strategies, messages
    """
    efe = state.get("efe_matrix", [])
    ife = state.get("ife_matrix", [])
    feedback = state.get("tows_feedback") or "None"

    prompt = TOWS_MATCHING_PROMPT.format(
        ife_matrix=json.dumps(ife, indent=2),
        efe_matrix=json.dumps(efe, indent=2),
        feedback=feedback,
    )

    logger.info("🔀  Strategy Formulation (TOWS) agent invoked")
    response = llm.invoke([HumanMessage(content=prompt)])

    tows_data = _parse_json_from_response(response.content)

    if isinstance(tows_data, dict):
        tows_analysis = tows_data.get("tows_analysis", "")
    else:
        tows_analysis = str(tows_data)

    return {
        "tows_strategies": [tows_analysis],
        "messages": [AIMessage(content="[TOWS Matching] Strategies formulated.")],
    }


# ── Node 4: Implementation & Control ────────────────────────────────────────

def implementation_node(state: StrategyState) -> Dict[str, Any]:
    """Translates strategies into projects, budgets, milestones, and KPIs.

    Reads
    -----
    tows_strategies, implementation_feedback

    Writes
    ------
    action_plan, messages
    """
    strategies = state.get("tows_strategies", [])
    feedback = state.get("implementation_feedback") or "None"

    prompt = IMPLEMENTATION_PROMPT.format(
        tows_strategies="\n\n".join(strategies),
        feedback=feedback,
    )

    logger.info("🚀  Implementation & Control agent invoked")
    response = llm.invoke([HumanMessage(content=prompt)])

    impl_data = _parse_json_from_response(response.content)

    if isinstance(impl_data, dict):
        action_plan = impl_data.get("action_plan", "")
    else:
        action_plan = str(impl_data)

    return {
        "action_plan": {"details": action_plan},
        "messages": [AIMessage(content="[Implementation] Action plan generated.")],
    }
