"""Build individual clients or a tool-enabled fallback chain."""
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI

from .config import KEY_NAMES, MODELS, PROVIDER_ORDER, api_key


def get_provider(provider: str):
    key = api_key(provider)
    if not key:
        raise ValueError(f"Missing {KEY_NAMES[provider]} in backend/.env")
    options = dict(model=MODELS[provider], api_key=key, timeout=30, max_retries=0)
    if provider == "gemini":
        return ChatGoogleGenerativeAI(thinking_level="low", **options)
    if provider == "groq":
        return ChatGroq(reasoning_effort="low", **options)
    return ChatOpenAI(base_url="https://openrouter.ai/api/v1", **options)


def get_llm(tools=None):
    """Bind the same tools to each configured client before composing fallbacks."""
    clients = []
    for name in PROVIDER_ORDER:
        if api_key(name):
            client = get_provider(name)
            clients.append(client.bind_tools(tools) if tools else client)
    if not clients:
        raise ValueError("Set at least one provider API key in backend/.env")
    return clients[0].with_fallbacks(clients[1:])
