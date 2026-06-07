"""
Configuration — loads environment variables and exposes typed settings for Dual-LLM architecture.
"""

import os
import time
import logging
import httpx
from pathlib import Path
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage

# Ensure we search for dotenv in workspace root if run from other dirs
dotenv_path = Path("c:/Users/arahm/Downloads/Strategic AI Agent/.env")
if dotenv_path.exists():
    load_dotenv(dotenv_path=dotenv_path)
else:
    load_dotenv()

# --- GROQ (Cloud) Configuration ---
GROQ_API_KEY: str = os.environ.get("GROQ_API_KEY", "")
GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"
GROQ_REASONING_MODEL = "llama-3.3-70b-versatile" # Llama 3.3 70B is currently Groq's best reasoning model
GROQ_GENERATIVE_MODEL = "llama-3.1-8b-instant"

# --- OLLAMA (Local) Configuration ---
OLLAMA_API_KEY: str = "ollama"
OLLAMA_BASE_URL: str = "http://localhost:11434/v1"
OLLAMA_MODEL = "llama3.1:latest"

MODEL_TEMPERATURE: float = 0.2

logger = logging.getLogger(__name__)

def _format_messages_for_openai(messages):
    """Format LangChain messages to OpenAI JSON payload format."""
    if messages and hasattr(messages[-1], "content"):
        messages = list(messages)
        orig_msg = messages[-1]
        if isinstance(orig_msg, HumanMessage):
            messages[-1] = HumanMessage(content=orig_msg.content + f"\n\n<!-- cache_buster: {time.time()} -->")
        elif isinstance(orig_msg, AIMessage):
            messages[-1] = AIMessage(content=orig_msg.content + f"\n\n<!-- cache_buster: {time.time()} -->")
        elif isinstance(orig_msg, SystemMessage):
            messages[-1] = SystemMessage(content=orig_msg.content + f"\n\n<!-- cache_buster: {time.time()} -->")
            
    formatted_messages = []
    for msg in messages:
        if hasattr(msg, "type"):
            role = "user" if msg.type == "human" else "system" if msg.type == "system" else "assistant"
        else:
            role = "user"
        formatted_messages.append({"role": role, "content": msg.content})
    return formatted_messages

def invoke_groq_with_retry(messages, model_name=GROQ_REASONING_MODEL, max_retries=15, delay=5):
    """Invokes the Groq API for generation tasks, handling strict rate limits."""
    formatted_messages = _format_messages_for_openai(messages)
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {GROQ_API_KEY}"}
    payload = {"model": model_name, "messages": formatted_messages, "temperature": MODEL_TEMPERATURE}
    url = f"{GROQ_BASE_URL}/chat/completions"

    for attempt in range(1, max_retries + 1):
        try:
            with httpx.Client() as client:
                res_raw = client.post(url, json=payload, headers=headers, timeout=120.0)
            
            if res_raw.status_code == 429:
                # Groq Rate Limit handling
                retry_after = res_raw.headers.get("retry-after", delay)
                try: retry_after = float(retry_after)
                except ValueError: retry_after = delay
                
                logger.warning(f"[Groq] Rate limit hit. Retrying in {retry_after} seconds...")
                time.sleep(retry_after)
                continue

            if res_raw.status_code != 200:
                raise ValueError(f"HTTP {res_raw.status_code}: {res_raw.text}")
                
            data = res_raw.json()
            if "choices" not in data or not data["choices"]:
                raise ValueError(f"Invalid API response structure: {data}")
                
            content = data["choices"][0]["message"].get("content", "")
            return AIMessage(content=content)
            
        except Exception as e:
            err_msg = str(e)
            is_transient = any(x in err_msg.lower() for x in ["429", "rate limit", "503", "502", "timeout", "connection"])
            if is_transient and attempt < max_retries:
                logger.warning(f"Transient Groq error: '{err_msg}'. Retrying attempt {attempt}/{max_retries} in {delay}s...")
                time.sleep(delay)
                delay = min(delay * 1.5, 30)
            else:
                logger.error(f"Groq invocation failed permanently: {err_msg}")
                raise e

def invoke_ollama_with_retry(messages, model_name=OLLAMA_MODEL, max_retries=12, delay=5):
    """Invokes the local Ollama API for validation tasks."""
    formatted_messages = _format_messages_for_openai(messages)
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {OLLAMA_API_KEY}"}
    payload = {"model": model_name, "messages": formatted_messages, "temperature": MODEL_TEMPERATURE}
    url = f"{OLLAMA_BASE_URL}/chat/completions"

    for attempt in range(1, max_retries + 1):
        try:
            with httpx.Client() as client:
                # 900s timeout because local models are extremely slow
                res_raw = client.post(url, json=payload, headers=headers, timeout=900.0)
            
            if res_raw.status_code != 200:
                raise ValueError(f"HTTP {res_raw.status_code}: {res_raw.text}")
                
            data = res_raw.json()
            if "choices" not in data or not data["choices"]:
                raise ValueError(f"Invalid API response structure: {data}")
                
            content = data["choices"][0]["message"].get("content", "")
            if not content or not content.strip():
                raise ValueError("Empty completion content from Ollama.")
                
            return AIMessage(content=content)
            
        except Exception as e:
            err_msg = str(e)
            
            # Catch WinError 10061 which means Ollama is down/crashed. Fail fast!
            if "winerror 10061" in err_msg.lower() or "connection refused" in err_msg.lower():
                logger.error(f"Ollama server is completely offline (Connection Refused). Failing immediately without retries.")
                raise e
                
            is_transient = any(x in err_msg.lower() for x in ["timeout", "connection"])
            if is_transient and attempt < max_retries:
                logger.warning(f"Transient Ollama error: '{err_msg}'. Retrying attempt {attempt}/{max_retries} in {delay}s...")
                time.sleep(delay)
                delay = min(delay * 1.5, 30)
            else:
                logger.error(f"Ollama invocation failed permanently: {err_msg}")
                raise e
