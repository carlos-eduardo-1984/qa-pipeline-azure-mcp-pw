"""LLM configurável pelo .env: gemini, copilot, claude ou openai."""
import json
import os
import re
from typing import Any

from .config import env

# provedor -> (provider do LangChain, variável da chave, modelo padrão)
PROVIDERS = {
    "gemini": ("google_genai", "GOOGLE_API_KEY", "gemini-helium"),
    "claude": ("anthropic", "ANTHROPIC_API_KEY", "claude-sonnet-5-6"),
    "openai": ("openai", "OPENAI_API_KEY", "gpt-6.2-sol"),
    "copilot": (None, "GITHUB_TOKEN", None),  # sem modelo: o Copilot escolhe
}


def settings() -> tuple[str, str | None]:
    """Valida provedor e chave; devolve (provedor, modelo)."""
    provider = env("LLM_PROVIDER", "copilot").lower()
    if provider not in PROVIDERS:
        raise RuntimeError(f"LLM_PROVIDER inválido: {provider}. Use: {', '.join(PROVIDERS)}")
    _, key, default = PROVIDERS[provider]
    env(key)
    return provider, (os.getenv("LLM_MODEL") or "").strip() or default


async def ask(prompt: str) -> str:
    provider, model = settings()
    if provider == "copilot":
        return await _ask_copilot(prompt, model)
    from langchain.chat_models import init_chat_model

    options = {"max_tokens": 16000} if provider == "claude" else {}
    chat = init_chat_model(model, model_provider=PROVIDERS[provider][0], **options)
    return str((await chat.ainvoke(prompt)).text)


async def _ask_copilot(prompt: str, model: str | None) -> str:
    from copilot import CopilotClient

    client = CopilotClient(github_token=env("GITHUB_TOKEN"), use_logged_in_user=False)
    await client.start()
    try:
        # sem ferramentas: o Copilot só devolve texto
        session = await client.create_session(model=model, available_tools=[])
        event = await session.send_and_wait(prompt, timeout=600)
        if event is None:
            raise RuntimeError("Copilot não respondeu")
        return event.data.content
    finally:
        await client.stop()


def parse_json(text: str) -> Any:
    match = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    return json.loads((match.group(1) if match else text).strip())


def parse_code(text: str) -> str:
    match = re.search(r"```(?:typescript|ts)?\s*\n(.*?)```", text, re.S)
    return (match.group(1) if match else text).strip() + "\n"
