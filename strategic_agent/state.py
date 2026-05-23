"""
Shared Strategy State — the single source of truth for the entire pipeline.

Every agent node reads from and writes to this TypedDict.  Fields accumulate
data as the workflow executes, so nothing is lost between stages.
"""

from typing import Annotated, Any, Dict, List
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages


class StrategyState(TypedDict):
    """Accumulated strategic data flowing through the agent graph.

    Attributes
    ----------
    company_context : str
        Free-text description of the company, industry, and strategic question.
    external_analysis : Dict[str, Any]
        Raw PESTEL & Porter's Five Forces analysis results.
    internal_analysis : Dict[str, Any]
        Raw resource-based view & value-chain analysis results.
    efe_matrix : List[Dict[str, Any]]
        Structured External Factor Evaluation — opportunities and threats with
        weights (0.0–1.0) and ratings (1–4).
    ife_matrix : List[Dict[str, Any]]
        Structured Internal Factor Evaluation — strengths and weaknesses with
        weights (0.0–1.0) and ratings (1–4).
    tows_strategies : List[str]
        Matched strategic options produced by the TOWS matrix engine.
    action_plan : Dict[str, Any]
        Implementation roadmap: projects, budgets, timelines, KPIs.
    messages : list
        LangGraph message accumulator for tracing & debugging.
    """

    company_context: str
    external_analysis: Dict[str, Any]
    internal_analysis: Dict[str, Any]
    efe_matrix: List[Dict[str, Any]]
    ife_matrix: List[Dict[str, Any]]
    tows_strategies: List[str]
    action_plan: Dict[str, Any]
    messages: Annotated[list, add_messages]
