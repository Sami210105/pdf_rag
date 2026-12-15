"""Backend settings. Environment variables take precedence over backend/.env."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

PROVIDER_ORDER = ("openrouter", "gemini", "groq")

KEY_NAMES = {
    "gemini": "GOOGLE_API_KEY",
    "groq": "GROQ_API_KEY",
    "openrouter": "OPENROUTER_API_KEY",
}
MODELS = {
    "gemini": "gemini-3.6-flash",
    "groq": "openai/gpt-oss-120b",
    "openrouter": "openrouter/free",
}


def api_key(provider: str) -> str:
    key = os.getenv(KEY_NAMES[provider], "").strip()
    if provider == "gemini" and not key:
        return os.getenv("GEMINI_API_KEY", "").strip()
    return key
