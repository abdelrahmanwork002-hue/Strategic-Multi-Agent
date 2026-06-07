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
    company_name : str
        The raw company name provided by the user (e.g. "Tesla", "Nike").
    company_context : str
        Rich, structured brief compiled by the Interviewer Agent from the
        intake conversation.  This is what downstream agents consume.
    verified_research : str
        Live web search data compiled to ground the analysis in verifiable facts.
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
    source_registry : List[Dict[str, Any]]
        Explicit registry of verifiable data anchors for EFE/IFE factors.
    audit_validation_status : str
        Tracks if the audit phase needs revision.
    tows_validation_status : str
        Tracks if the TOWS matching phase needs revision.
    implementation_validation_status : str
        Tracks if the implementation phase needs revision.
    messages : list
        LangGraph message accumulator for tracing & debugging.
    """

    company_name: str
    company_context: str
    verified_research: str
    pestel_analysis: str
    porters_analysis: str
    efe_matrix: List[Dict[str, Any]]
    vrio_analysis: str
    value_chain_analysis: str
    ife_matrix: List[Dict[str, Any]]
    swot_matrix: Dict[str, List[Dict[str, Any]]]
    strategic_summary: str
    tows_strategies: List[str]
    strategic_objectives: str
    action_plan: Dict[str, Any]
    source_registry: List[Dict[str, Any]]
    output_files: Dict[str, str]
    enable_validation: bool
    audit_validation_status: str
    tows_validation_status: str
    implementation_validation_status: str
    external_feedback: str
    internal_feedback: str
    tows_feedback: str
    implementation_feedback: str
    messages: Annotated[list, add_messages]
