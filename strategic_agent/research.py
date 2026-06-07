"""
Live Research Node — gathers verifiable data from the web.
"""

import logging
from typing import Any, Dict, List
from duckduckgo_search import DDGS
from langchain_core.messages import SystemMessage, HumanMessage

from strategic_agent.state import StrategyState
from strategic_agent.config import invoke_groq_with_retry, GROQ_REASONING_MODEL

logger = logging.getLogger(__name__)

def generate_search_queries(context: str, num_queries: int = 3) -> List[str]:
    """Uses Groq to extract optimal search queries from the company context."""
    prompt = f"""
    You are an expert strategic research assistant. Based on the following company context, generate {num_queries} highly specific DuckDuckGo search queries.
    The queries should aim to uncover recent news, market trends, competitive intelligence, and external PESTEL factors.
    Output ONLY the queries, one per line, with no bullet points or numbering.
    
    Company Context:
    {context}
    """
    try:
        response = invoke_groq_with_retry([HumanMessage(content=prompt)], model_name=GROQ_REASONING_MODEL)
        queries = [q.strip() for q in response.content.splitlines() if q.strip()]
        # Strip any accidental numbering like "1. ", "2. "
        queries = [q.split(". ", 1)[-1] if ". " in q else q for q in queries]
        return queries[:3]
    except Exception as e:
        logger.error(f"Failed to generate queries: {e}")
        return [f"{company_name} market trends 2024", f"{company_name} competitors", f"{company_name} industry outlook"]

def research_node(state: StrategyState) -> Dict[str, Any]:
    company_name = state.get("company_name", "Unknown Company")
    context = state.get("company_context", "")
    
    logger.info(f"🔍 Research agent generating queries for {company_name}")
    queries = generate_search_queries(context, num_queries=3)
    
    all_results = []
    with DDGS() as ddgs:
        for query in queries:
            logger.info(f"   Executing search: '{query}'")
            try:
                # Get top 3 results per query
                results = list(ddgs.text(query, max_results=3))
                if results:
                    all_results.append(f"### Search Results for: {query}")
                    for r in results:
                        title = r.get("title", "")
                        body = r.get("body", "")
                        href = r.get("href", "")
                        all_results.append(f"- **{title}** ({href})\n  {body}\n")
            except Exception as e:
                logger.error(f"Search failed for query '{query}': {e}")

    verified_research = "\n".join(all_results)
    if not verified_research.strip():
        verified_research = "No verified research data could be retrieved. The LLM must rely on provided context and explicitly state when data is assumed."

    logger.info("✅ Live research gathering complete.")
    return {"verified_research": verified_research}
