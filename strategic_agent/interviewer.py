"""
Interviewer Agent — the conversational front-door of the pipeline.

Takes a company name and conducts a multi-turn interview with the user to
gather all the context the downstream strategic agents need.  Once the LLM
judges it has sufficient information, it compiles a comprehensive
company_context brief and exits the loop.
"""

import json
import logging
from typing import List, Dict

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage

from strategic_agent.config import MODEL_NAME, MODEL_TEMPERATURE, API_KEY, BASE_URL, invoke_llm_with_retry
from strategic_agent.prompts import INTERVIEWER_SYSTEM_PROMPT, INTERVIEWER_COMPILE_PROMPT

logger = logging.getLogger(__name__)

# ── Shared LLM instance ─────────────────────────────────────────────────────
llm = ChatOpenAI(
    model=MODEL_NAME,
    temperature=MODEL_TEMPERATURE,
    api_key=API_KEY,
    base_url=BASE_URL,
)


def _check_ready(conversation: List[Dict[str, str]]) -> bool:
    """Ask the LLM whether it has enough information to proceed."""
    check_prompt = (
        "Based on the conversation so far, do you have ENOUGH information to "
        "produce a comprehensive strategic analysis?  You need at minimum:\n"
        "- Industry / sector\n"
        "- Company size or scale indicators\n"
        "- Key products or services\n"
        "- Target market / geography\n"
        "- At least one strategic concern or objective\n\n"
        "Reply with EXACTLY one word: YES or NO."
    )
    messages = [
        SystemMessage(content="You are a readiness checker. Answer only YES or NO."),
    ]
    for turn in conversation:
        if turn["role"] == "assistant":
            messages.append(AIMessage(content=turn["content"]))
        else:
            messages.append(HumanMessage(content=turn["content"]))
    messages.append(HumanMessage(content=check_prompt))

    response = invoke_llm_with_retry(llm, messages)
    return "YES" in response.content.upper()


def _compile_context(company_name: str, conversation: List[Dict[str, str]]) -> str:
    """Distil the full conversation into a structured company_context brief."""
    transcript = "\n".join(
        f"{'Interviewer' if t['role'] == 'assistant' else 'User'}: {t['content']}"
        for t in conversation
    )
    prompt = INTERVIEWER_COMPILE_PROMPT.format(
        company_name=company_name,
        transcript=transcript,
    )
    response = invoke_llm_with_retry(llm, [HumanMessage(content=prompt)])
    return response.content


def run_interview(company_name: str, max_rounds: int = 8) -> str:
    """Conduct a multi-turn interview and return the compiled company_context.

    Parameters
    ----------
    company_name : str
        The name the user typed in (e.g. "Tesla", "A local bakery").
    max_rounds : int
        Safety cap on the number of question rounds (default 8).

    Returns
    -------
    str
        A rich, structured company context brief ready for the analysis agents.
    """
    conversation: List[Dict[str, str]] = []

    system_msg = SystemMessage(
        content=INTERVIEWER_SYSTEM_PROMPT.format(company_name=company_name),
    )

    print("\n╔══════════════════════════════════════════════════════════════╗")
    print("║        STRATEGIC PLANNING — INTAKE INTERVIEW               ║")
    print("╠══════════════════════════════════════════════════════════════╣")
    print(f"║  Company: {company_name:<49s}║")
    print("║  Answer the questions below so the AI can build a full     ║")
    print("║  strategic plan.  Type 'done' at any time to proceed.      ║")
    print("╚══════════════════════════════════════════════════════════════╝\n")

    for round_num in range(1, max_rounds + 1):
        # Build message list for the interviewer
        messages = [system_msg]
        for turn in conversation:
            if turn["role"] == "assistant":
                messages.append(AIMessage(content=turn["content"]))
            else:
                messages.append(HumanMessage(content=turn["content"]))

        # Generate the next question(s)
        response = invoke_llm_with_retry(llm, messages)
        interviewer_text = response.content

        conversation.append({"role": "assistant", "content": interviewer_text})
        print(f"🤖  Interviewer (round {round_num}/{max_rounds}):")
        print(f"    {interviewer_text}\n")

        # Get user answer
        user_input = input("📝  Your answer: ").strip()

        if user_input.lower() in ("done", "skip", "proceed", "enough"):
            logger.info("User requested early exit from interview.")
            break

        conversation.append({"role": "user", "content": user_input})
        print()

        # After at least 2 rounds, check if we have enough
        if round_num >= 2 and _check_ready(conversation):
            logger.info("Interviewer judged sufficient information gathered.")
            print("✅  Enough information gathered — compiling context …\n")
            break
    else:
        logger.info("Maximum interview rounds reached.")
        print("✅  Maximum rounds reached — compiling context …\n")

    # Compile everything into a structured brief
    company_context = _compile_context(company_name, conversation)

    print("╔══════════════════════════════════════════════════════════════╗")
    print("║                 COMPILED COMPANY CONTEXT                   ║")
    print("╚══════════════════════════════════════════════════════════════╝")
    print(company_context)
    print()

    return company_context
