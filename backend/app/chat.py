import os
from .router.llm_router import OLLAMA_BASE_URL, OLLAMA_MODEL, ollama_status
from .secrets import get_gemini_key, get_provider_secret
from .provider_config import get_config, get_all_configs
from .providers.gemini import GeminiAdapter
from .providers.openai_compatible import OpenAICompatibleAdapter
from .providers.ollama import OllamaAdapter

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


class ProviderError(RuntimeError):
    pass


_ADAPTERS = {
    "gemini": GeminiAdapter(),
    "openai": OpenAICompatibleAdapter(),
    "ollama": OllamaAdapter(),
}


def _secret(provider_id: str) -> str | None:
    try:
        value = get_provider_secret(provider_id)
    except Exception as exc:
        raise ProviderError(str(exc)) from exc
    if provider_id == "gemini" and not value:
        value = get_gemini_key() or os.getenv("GEMINI_API_KEY", "").strip()
    return value or None


async def list_provider_models(provider_id: str):
    try:
        config = get_config(provider_id)
        secret = _secret(provider_id)
        if config.type != "ollama" and not secret:
            raise ProviderError(f"Add the {config.name} API key in AI Settings.")
        return await _ADAPTERS[config.type].list_models(config, secret)
    except (ValueError, RuntimeError) as exc:
        raise ProviderError(str(exc)) from exc


async def test_provider(provider_id: str):
    try:
        config = get_config(provider_id)
        secret = _secret(provider_id)
        if config.type != "ollama" and not secret:
            raise ProviderError(f"Add the {config.name} API key in AI Settings.")
        await _ADAPTERS[config.type].test_connection(config, secret)
        return {"ok": True, "provider": provider_id, "model": config.model, "message": "Connection verified."}
    except (ValueError, RuntimeError) as exc:
        raise ProviderError(str(exc)) from exc


async def generate_reply(prompt: str, provider: str, model: str | None = None) -> tuple[str, str, str]:
    selected = provider.lower()
    if selected == "auto":
        candidates = ["gemini", "openrouter", "ollama"]
        last_error = None
        for provider_id in candidates:
            try:
                config = get_config(provider_id)
                if not config.enabled:
                    continue
                if model:
                    config.model = model
                if config.type != "ollama" and not _secret(provider_id):
                    continue
                if config.type == "ollama":
                    status = await ollama_status()
                    chosen = config.model or status.get("configured_model") or OLLAMA_MODEL
                    if not status["ollama_available"] or chosen not in status["models"]:
                        continue
                    config.model = chosen
                reply = await _ADAPTERS[config.type].generate(config, [{"role": "user", "content": prompt}], _secret(provider_id))
                return reply, provider_id, config.model or ""
            except (ProviderError, RuntimeError, ValueError) as exc:
                last_error = exc
        raise ProviderError(str(last_error) if last_error else "No AI provider is ready. Configure Gemini or OpenRouter, or start Ollama and install a model.")

    aliases = {"gemini": "gemini", "ollama": "ollama", "openrouter": "openrouter"}
    provider_id = aliases.get(selected, selected)
    try:
        config = get_config(provider_id)
        if not config.enabled:
            raise ProviderError("This provider is disabled. Enable it in AI Settings.")
        if model:
            config.model = model
        if config.type == "ollama" and not config.model:
            config.model = OLLAMA_MODEL
        secret = _secret(provider_id)
        if config.type != "ollama" and not secret:
            raise ProviderError(f"{config.name} is not configured. Add its API key in AI Settings.")
        reply = await _ADAPTERS[config.type].generate(config, [{"role": "user", "content": prompt}], secret)
        return reply, provider_id, config.model or ""
    except (ValueError, RuntimeError) as exc:
        raise ProviderError(str(exc)) from exc


async def test_gemini_key(api_key: str) -> None:
    config = get_config("gemini")
    config.model = GEMINI_MODEL
    await GeminiAdapter().test_connection(config, api_key)
