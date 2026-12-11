from __future__ import annotations

from urllib.parse import urlparse
from .providers.base import ProviderConfig
from .storage import list_provider_configs, get_provider_config, save_provider_config, delete_provider_config

DEFAULTS = {
    "gemini": {"type": "gemini", "name": "Google Gemini", "base_url": None, "model": "gemini-2.5-flash"},
    "openrouter": {"type": "openai", "name": "OpenRouter", "base_url": "https://openrouter.ai/api/v1", "model": None},
    "ollama": {"type": "ollama", "name": "Ollama Local", "base_url": __import__("os").getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"), "model": None},
    "custom": {"type": "openai", "name": "Custom OpenAI-compatible", "base_url": None, "model": None},
}


def validate_provider_url(provider_type: str, value: str | None) -> str | None:
    if provider_type == "gemini":
        return None
    if not value:
        raise ValueError("Enter the provider API base URL.")
    parsed = urlparse(value.strip())
    if parsed.scheme not in {"https", "http"} or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Enter a valid provider URL without embedded credentials.")
    if parsed.scheme == "http" and parsed.hostname.lower() not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("HTTP is allowed only for localhost providers. Use HTTPS for remote providers.")
    return value.strip().rstrip("/")


def get_all_configs():
    saved = {item["id"]: item for item in list_provider_configs()}
    result = []
    for provider_id, defaults in DEFAULTS.items():
        item = saved.get(provider_id)
        config = item or {"id": provider_id, **defaults, "enabled": 1}
        result.append({**config, "configured": bool(config.get("model"))})
    result.extend(item for key, item in saved.items() if key not in DEFAULTS)
    return result


def get_config(provider_id: str) -> ProviderConfig:
    row = get_provider_config(provider_id)
    if not row and provider_id in DEFAULTS:
        row = {"id": provider_id, **DEFAULTS[provider_id], "enabled": 1}
    if not row:
        raise ValueError("Unknown provider. Add it in AI Settings first.")
    return ProviderConfig(id=row["id"], type=row["type"], name=row["name"], enabled=bool(row["enabled"]),
                          base_url=row.get("base_url"), model=row.get("model"))


def save_config(provider_id: str, provider_type: str, name: str, base_url: str | None, model: str | None, enabled: bool = True):
    if provider_type not in {"gemini", "openai", "ollama"}:
        raise ValueError("Choose Gemini, OpenAI-compatible, or Ollama as the provider type.")
    base_url = validate_provider_url(provider_type, base_url)
    if provider_id == "gemini":
        provider_type = "gemini"
    if not provider_id or len(provider_id) > 64 or not provider_id.replace("-", "").replace("_", "").isalnum():
        raise ValueError("Provider ID must contain only letters, numbers, hyphens, or underscores.")
    if not name.strip() or len(name) > 100:
        raise ValueError("Enter a provider name under 100 characters.")
    if model is not None and len(model) > 200:
        raise ValueError("Model ID is too long.")
    save_provider_config({"id": provider_id, "type": provider_type, "name": name.strip(),
                          "enabled": 1 if enabled else 0, "base_url": base_url, "model": model})
    return get_config(provider_id)


def remove_config(provider_id: str):
    delete_provider_config(provider_id)
