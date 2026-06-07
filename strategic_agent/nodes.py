"""
Nodes for the Strategic Agent LangGraph.
Independent, granular execution of each strategic framework.
"""

import json
import logging
import re
import os
from datetime import datetime
from typing import Any, Dict, List

from langchain_core.messages import HumanMessage, AIMessage

from strategic_agent.config import (
    invoke_groq_with_retry, 
    invoke_ollama_with_retry,
    GROQ_REASONING_MODEL, 
    GROQ_GENERATIVE_MODEL,
    OLLAMA_MODEL
)
from strategic_agent.state import StrategyState
from strategic_agent.prompts import (
    EXTERNAL_AUDIT_PESTEL_PROMPT,
    EXTERNAL_AUDIT_PORTERS_PROMPT,
    EXTERNAL_AUDIT_EFE_PROMPT,
    INTERNAL_AUDIT_VRIO_PROMPT,
    INTERNAL_AUDIT_VALUE_CHAIN_PROMPT,
    INTERNAL_AUDIT_IFE_PROMPT,
    SWOT_SUMMARY_PROMPT,
    TOWS_MATCHING_PROMPT,
    STRATEGIC_OBJECTIVES_PROMPT,
    IMPLEMENTATION_PROMPT,
)

logger = logging.getLogger(__name__)

def _save_output(company_name: str, filename: str, content: str) -> str:
    """Helper to save output files directly to disk."""
    safe_name = re.sub(r'[^a-zA-Z0-9_-]', '_', company_name).lower()
    date_str = datetime.now().strftime("%Y-%m-%d")
    out_dir = os.path.join("outputs", safe_name, date_str)
    os.makedirs(out_dir, exist_ok=True)
    
    filepath = os.path.join(out_dir, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
        
    return filepath

def _parse_factors_from_markdown(text: str, is_external: bool = True) -> List[Dict[str, Any]]:
    """Extracts factors from a bracketed markdown format."""
    factors = []
    pattern = re.compile(
        r"\[\s*(Opportunity|Threat|Strength|Weakness)(?:es|s)?\s*\]\s*\[\s*Weight:\s*([\d.]+)\s*\]\s*\[\s*Rating:\s*([\d.]+)\s*\]\s*\[\s*Factor:\s*([^\]]+)\]\s*\[\s*Justification:\s*([^\]]+)\](?:.*?\[\s*Source:\s*([^\]]+)\])?",
        re.IGNORECASE
    )
    
    total_weight = 0.0
    for line in text.splitlines():
        match = pattern.search(line)
        if match:
            f_type = match.group(1).strip().capitalize()
            if is_external and f_type not in ["Opportunity", "Threat"]: continue
            if not is_external and f_type not in ["Strength", "Weakness"]: continue
                
            try: weight = float(match.group(2).strip())
            except ValueError: weight = 0.05
                
            try: rating = float(match.group(3).strip()) # Parse as float in case LLM outputs 3.0 instead of 3
            except ValueError: rating = 3.0
                
            factor = match.group(4).strip()
            justification = match.group(5).strip()
            source = match.group(6).strip() if match.group(6) else ""
            
            factors.append({
                "factor": factor, "type": f_type, "weight": weight,
                "rating": rating, "justification": justification, "source": source
            })
            total_weight += weight
            
    if factors:
        if total_weight <= 0.0:
            for f in factors: f["weight"] = round(1.0 / len(factors), 4)
        else:
            for f in factors: f["weight"] = round(f["weight"] / total_weight, 4)
            sum_w = sum(f["weight"] for f in factors)
            if sum_w != 1.0:
                diff = round(1.0 - sum_w, 4)
                factors[-1]["weight"] = round(factors[-1]["weight"] + diff, 4)
                
    return factors

def _validate_with_llm(content: str, criteria: str) -> bool:
    """Uses local Ollama to self-reflect and validate the Groq output."""
    prompt = f"Evaluate this content strictly against the following criteria. If it fully meets the criteria, respond ONLY with 'VALID'. If it fails, respond with 'INVALID' and state why.\n\nCriteria: {criteria}\n\nContent:\n{content}"
    try:
        response = invoke_ollama_with_retry([HumanMessage(content=prompt)], model_name=OLLAMA_MODEL)
        return "VALID" in response.content.upper()
    except Exception as e:
        logger.error(f"Validation step failed: {e}")
        return True # Fail open so we don't break the pipeline

def _generate_with_validation(prompt: str, criteria: str, state: StrategyState, node_name: str, model=GROQ_REASONING_MODEL) -> str:
    """Helper to run the Groq generation loop up to 2 extra times if Ollama validation is enabled."""
    max_attempts = 3 if state.get("enable_validation", False) else 1
    
    for attempt in range(max_attempts):
        logger.info(f"[{node_name}] Generating attempt {attempt + 1}/{max_attempts} using Groq...")
        response = invoke_groq_with_retry([HumanMessage(content=prompt)], model_name=model)
        
        if not state.get("enable_validation", False):
            return response.content
            
        logger.info(f"[{node_name}] Validating output using local Ollama...")
        is_valid = _validate_with_llm(response.content, criteria)
        if is_valid:
            logger.info(f"[{node_name}] Validation PASSED.")
            return response.content
        else:
            logger.warning(f"[{node_name}] Validation FAILED. Retrying...")
            
    logger.warning(f"[{node_name}] Exhausted validation retries. Proceeding with last output.")
    return response.content

# ── 1. EXTERNAL AUDIT ─────────────────────────────────────────────────────────

def pestel_node(state: StrategyState) -> Dict[str, Any]:
    context = state["company_context"]
    research = state.get("verified_research", "No verified research available.")
    
    prompt = EXTERNAL_AUDIT_PESTEL_PROMPT.format(company_context=context, verified_research=research)
    content = _generate_with_validation(
        prompt, 
        "Must contain all 6 PESTEL factors with objective analysis, properly formatted in markdown.", 
        state, "PESTEL"
    )
    
    filepath = _save_output(state["company_name"], "02_pestel_analysis.md", content)
    out_dict = state.get("output_files", {})
    out_dict["pestel_analysis"] = filepath
    
    return {
        "pestel_analysis": content,
        "output_files": out_dict,
        "messages": [AIMessage(content="[PESTEL] Analysis complete.")]
    }

def porters_node(state: StrategyState) -> Dict[str, Any]:
    context = state["company_context"]
    research = state.get("verified_research", "No verified research available.")
    
    prompt = EXTERNAL_AUDIT_PORTERS_PROMPT.format(company_context=context, verified_research=research)
    content = _generate_with_validation(
        prompt, 
        "Must contain all Five Forces with 2-3 sub-factors each, plus a Competitive Profile Matrix (CPM) narrative.", 
        state, "Porter's"
    )
    
    filepath = _save_output(state["company_name"], "03_porters_analysis.md", content)
    out_dict = state.get("output_files", {})
    out_dict["porters_analysis"] = filepath
    
    return {
        "porters_analysis": content,
        "output_files": out_dict,
        "messages": [AIMessage(content="[Porter's] Analysis complete.")]
    }

def efe_matrix_node(state: StrategyState) -> Dict[str, Any]:
    pestel = state.get("pestel_analysis", "")
    porters = state.get("porters_analysis", "")
    
    prompt = EXTERNAL_AUDIT_EFE_PROMPT.format(pestel_text=pestel, porters_text=porters)
    
    max_attempts = 3 if state.get("enable_validation", False) else 1
    matrix = []
    
    for attempt in range(max_attempts):
        logger.info(f"[EFE Matrix] Generating attempt {attempt + 1}/{max_attempts} using Groq...")
        response = invoke_groq_with_retry([HumanMessage(content=prompt)], model_name=GROQ_REASONING_MODEL)
        matrix = _parse_factors_from_markdown(response.content, is_external=True)
        
        if not state.get("enable_validation", False) or len(matrix) >= 5:
            break
        logger.warning(f"[EFE Matrix] Validation FAILED (found {len(matrix)} factors). Retrying...")
    
    md_content = "# EFE Matrix\n\n| Type | Factor | Weight | Rating | Weighted Score | Source |\n|---|---|---|---|---|---|\n"
    for r in matrix:
        ws = r["weight"] * r["rating"]
        md_content += f"| {r['type']} | {r['factor']} | {r['weight']} | {r['rating']} | {ws:.2f} | {r['source']} |\n"
    
    filepath = _save_output(state["company_name"], "04_efe_matrix.md", md_content)
    out_dict = state.get("output_files", {})
    out_dict["efe_matrix"] = filepath
    
    return {
        "efe_matrix": matrix,
        "output_files": out_dict,
        "messages": [AIMessage(content=f"[EFE] Generated {len(matrix)} factors.")]
    }

# ── 2. INTERNAL AUDIT ─────────────────────────────────────────────────────────

def vrio_node(state: StrategyState) -> Dict[str, Any]:
    context = state["company_context"]
    research = state.get("verified_research", "No verified research available.")
    
    prompt = INTERNAL_AUDIT_VRIO_PROMPT.format(company_context=context, verified_research=research)
    content = _generate_with_validation(
        prompt, 
        "Must evaluate 5-8 resources against all 4 dimensions (Valuable, Rare, Inimitable, Organized) with competitive implications.", 
        state, "VRIO"
    )
    
    filepath = _save_output(state["company_name"], "05_vrio_analysis.md", content)
    out_dict = state.get("output_files", {})
    out_dict["vrio_analysis"] = filepath
    
    return {
        "vrio_analysis": content,
        "output_files": out_dict,
        "messages": [AIMessage(content="[VRIO] Analysis complete.")]
    }

def value_chain_node(state: StrategyState) -> Dict[str, Any]:
    context = state["company_context"]
    research = state.get("verified_research", "No verified research available.")
    
    prompt = INTERNAL_AUDIT_VALUE_CHAIN_PROMPT.format(company_context=context, verified_research=research)
    content = _generate_with_validation(
        prompt, 
        "Must evaluate both Primary Activities (logistics, ops, marketing) and Support Activities honestly.", 
        state, "Value Chain"
    )
    
    filepath = _save_output(state["company_name"], "06_value_chain.md", content)
    out_dict = state.get("output_files", {})
    out_dict["value_chain_analysis"] = filepath
    
    return {
        "value_chain_analysis": content,
        "output_files": out_dict,
        "messages": [AIMessage(content="[Value Chain] Analysis complete.")]
    }

def ife_matrix_node(state: StrategyState) -> Dict[str, Any]:
    vrio = state.get("vrio_analysis", "")
    vc = state.get("value_chain_analysis", "")
    
    prompt = INTERNAL_AUDIT_IFE_PROMPT.format(vrio_text=vrio, value_chain_text=vc)
    
    max_attempts = 3 if state.get("enable_validation", False) else 1
    matrix = []
    
    for attempt in range(max_attempts):
        logger.info(f"[IFE Matrix] Generating attempt {attempt + 1}/{max_attempts} using Groq...")
        response = invoke_groq_with_retry([HumanMessage(content=prompt)], model_name=GROQ_REASONING_MODEL)
        matrix = _parse_factors_from_markdown(response.content, is_external=False)
        
        if not state.get("enable_validation", False) or len(matrix) >= 5:
            break
        logger.warning(f"[IFE Matrix] Validation FAILED (found {len(matrix)} factors). Retrying...")
    
    md_content = "# IFE Matrix\n\n| Type | Factor | Weight | Rating | Weighted Score | Source |\n|---|---|---|---|---|---|\n"
    for r in matrix:
        ws = r["weight"] * r["rating"]
        md_content += f"| {r['type']} | {r['factor']} | {r['weight']} | {r['rating']} | {ws:.2f} | {r['source']} |\n"
    
    filepath = _save_output(state["company_name"], "07_ife_matrix.md", md_content)
    out_dict = state.get("output_files", {})
    out_dict["ife_matrix"] = filepath
    
    return {
        "ife_matrix": matrix,
        "output_files": out_dict,
        "messages": [AIMessage(content=f"[IFE] Generated {len(matrix)} factors.")]
    }

# ── 3. SWOT & SUMMARY ─────────────────────────────────────────────────────────

def swot_builder_node(state: StrategyState) -> Dict[str, Any]:
    logger.info("🔀 SWOT Builder Node invoked")
    efe = state.get("efe_matrix", [])
    ife = state.get("ife_matrix", [])
    
    for f in efe + ife:
        f["ws"] = f["weight"] * f["rating"]
        
    opps = sorted([f for f in efe if f["type"] == "Opportunity"], key=lambda x: x["ws"], reverse=True)[:3]
    threats = sorted([f for f in efe if f["type"] == "Threat"], key=lambda x: x["ws"], reverse=True)[:3]
    strengths = sorted([f for f in ife if f["type"] == "Strength"], key=lambda x: x["ws"], reverse=True)[:3]
    weaknesses = sorted([f for f in ife if f["type"] == "Weakness"], key=lambda x: x["ws"], reverse=True)[:3]
    
    swot = {
        "Opportunities": opps,
        "Threats": threats,
        "Strengths": strengths,
        "Weaknesses": weaknesses
    }
    
    md_content = "# Top SWOT Factors\n\n"
    for category, items in swot.items():
        md_content += f"### {category}\n"
        for i in items:
            md_content += f"- **{i['factor']}** (Score: {i['ws']:.2f}) - {i['justification']}\n"
        md_content += "\n"
        
    filepath = _save_output(state["company_name"], "08_swot_matrix.md", md_content)
    out_dict = state.get("output_files", {})
    out_dict["swot_matrix"] = filepath
    
    return {
        "swot_matrix": swot,
        "output_files": out_dict,
        "messages": [AIMessage(content="[SWOT] Top factors extracted.")]
    }

def summary_node(state: StrategyState) -> Dict[str, Any]:
    swot = state.get("swot_matrix", {})
    
    prompt = SWOT_SUMMARY_PROMPT.format(swot_factors=json.dumps(swot, indent=2))
    content = _generate_with_validation(
        prompt, 
        "Must be a cohesive executive narrative (not bullet points) distilling the SWOT factors.", 
        state, "Summary"
    )
    
    filepath = _save_output(state["company_name"], "09_strategic_summary.md", content)
    out_dict = state.get("output_files", {})
    out_dict["strategic_summary"] = filepath
    
    return {
        "strategic_summary": content,
        "output_files": out_dict,
        "messages": [AIMessage(content="[Summary] Strategic summary compiled.")]
    }

# ── 4. FORMULATION & OBJECTIVES ───────────────────────────────────────────────

def tows_node(state: StrategyState) -> Dict[str, Any]:
    summary = state.get("strategic_summary", "")
    
    prompt = TOWS_MATCHING_PROMPT.format(strategic_summary=summary)
    content = _generate_with_validation(
        prompt, 
        "Must provide exactly 1-2 actionable strategies for each quadrant (SO, WO, ST, WT).", 
        state, "TOWS", model=GROQ_GENERATIVE_MODEL
    )
    
    filepath = _save_output(state["company_name"], "10_tows_strategies.md", content)
    out_dict = state.get("output_files", {})
    out_dict["tows_strategies"] = filepath
    
    return {
        "tows_strategies": [content],
        "output_files": out_dict,
        "messages": [AIMessage(content="[TOWS] Strategies matched.")]
    }

def objectives_node(state: StrategyState) -> Dict[str, Any]:
    summary = state.get("strategic_summary", "")
    
    prompt = STRATEGIC_OBJECTIVES_PROMPT.format(strategic_summary=summary)
    content = _generate_with_validation(
        prompt, 
        "Must provide 3-5 clearly measurable SMART objectives.", 
        state, "Objectives", model=GROQ_GENERATIVE_MODEL
    )
    
    filepath = _save_output(state["company_name"], "11_objectives.md", content)
    out_dict = state.get("output_files", {})
    out_dict["strategic_objectives"] = filepath
    
    return {
        "strategic_objectives": content,
        "output_files": out_dict,
        "messages": [AIMessage(content="[Objectives] 3-5 SMART objectives defined.")]
    }

def implementation_node(state: StrategyState) -> Dict[str, Any]:
    summary = state.get("strategic_summary", "")
    strategies = state.get("tows_strategies", [])
    
    prompt = IMPLEMENTATION_PROMPT.format(
        strategic_summary=summary,
        tows_strategies="\n\n".join(strategies)
    )
    content = _generate_with_validation(
        prompt, 
        "Must provide an implementation blueprint including Milestone Plan, KPIs, and Risk Assessment.", 
        state, "Implementation", model=GROQ_GENERATIVE_MODEL
    )
    
    filepath = _save_output(state["company_name"], "12_implementation_roadmap.md", content)
    out_dict = state.get("output_files", {})
    out_dict["implementation_roadmap"] = filepath
    
    return {
        "action_plan": {"details": content},
        "output_files": out_dict,
        "messages": [AIMessage(content="[Implementation] Action plan generated.")]
    }

def assembler_node(state: StrategyState) -> Dict[str, Any]:
    logger.info("📄 Assembler Node invoked")
    files = state.get("output_files", {})
    
    ordered_keys = [
        "pestel_analysis", "porters_analysis", "efe_matrix",
        "vrio_analysis", "value_chain_analysis", "ife_matrix",
        "swot_matrix", "strategic_summary", "tows_strategies",
        "strategic_objectives", "implementation_roadmap"
    ]
    
    final_content = f"# Master Strategic Plan: {state['company_name']}\n\n"
    for key in ordered_keys:
        filepath = files.get(key)
        if filepath and os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                final_content += f.read() + "\n\n---\n\n"
                
    final_filepath = _save_output(state["company_name"], "13_final_strategic_plan.md", final_content)
    out_dict = files.copy()
    out_dict["final_strategic_plan"] = final_filepath
    
    return {
        "output_files": out_dict,
        "messages": [AIMessage(content="[Assembler] Final document compiled.")]
    }
