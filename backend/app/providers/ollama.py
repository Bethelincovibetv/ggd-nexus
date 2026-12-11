from __future__ import annotations

import httpx
from .base import ProviderConfig, provider_error


class OllamaAdapter:
    async def list_models(self, config: ProviderConfig, secret: str | None = None) -> list[dict]:
        base = (config.base_url or "http://127.0.0.1:11434").rstrip("/")
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(f"{base}/api/tags")
                response.raise_for_status()
                data = response.json()
            return [{"id": item.get("name", ""), "name": item.get("name", ""),
                     "size": item.get("size"), "digest": item.get("digest")}
                    for item in data.get("models", []) if item.get("name")]
        except (httpx.HTTPError, ValueError) as exc:
            raise RuntimeError("Ollama is offline or its model list could not be read. Start Ollama and refresh.") from exc

    async def test_connection(self, config: ProviderConfig, secret: str | None = None) -> None:
        models = await self.list_models(config)
        if not config.model or config.model not in {item["id"] for item in models}:
            raise RuntimeError("Select an installed Ollama model before testing this provider.")

    async def generate(self, config: ProviderConfig, messages: list[dict[str, str]], secret: str | None = None) -> str:
        if not config.model:
            raise RuntimeError("Select an installed Ollama model in AI Settings.")
        base = (config.base_url or "http://127.0.0.1:11434").rstrip("/")
        try:
            async with httpx.AsyncClient(timeout=120) as client:
                response = await client.post(f"{base}/api/chat", json={
                    "model": config.model, "messages": messages, "stream": False
                })
                response.raise_for_status()
                data = response.json()
            content = data.get("message", {}).get("content", "").strip()
            if not content:
                raise RuntimeError("Ollama returned an empty response.")
            return content
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(provider_error(exc.response.status_code)) from exc
        except httpx.TimeoutException as exc:
            raise RuntimeError("Ollama took too long to respond. Try again or use a smaller model.") from exc
        except httpx.HTTPError as exc:
            raise RuntimeError("Could not connect to Ollama. Confirm that the local service is running.") from exc
