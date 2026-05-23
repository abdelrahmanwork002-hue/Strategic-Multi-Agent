"""
Configuration — loads environment variables and exposes typed settings.
"""

import os
from dotenv import load_dotenv

load_dotenv()

API_KEY: str = os.getenv("API_KEY", os.getenv("OPENAI_API_KEY", ""))
BASE_URL: str = os.getenv("BASE_URL", None)

default_model = "deepseek-chat" if BASE_URL and "deepseek" in BASE_URL else "gpt-4o"
MODEL_NAME: str = os.getenv("MODEL_NAME", default_model)
MODEL_TEMPERATURE: float = float(os.getenv("MODEL_TEMPERATURE", "0.2"))
