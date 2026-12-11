from __future__ import annotations

from urllib.parse import urlparse
import httpx
from .base import ProviderConfig, provider_error


def validate_base_url(value: str) -> str:
    parsed = urlparse(value.strip())
    if parsed.scheme not in {"https", "http"} or not parsed.hostname:
        raise ValueError("Enter a valid HTTPS provider URL.")
    if parsed.username or parsed.password:
        raise ValueError("Do not put credentials in the provider URL. Store the API key in the secure credential field.")
    host = parsed.hostname.lower()
    loopback = host in {"127.0.0.1", "localhost", "::1"}
    if parsed.scheme != "https" and not loopback:
        raise ValueError("HTTP is allowed only for localhost providers. Use HTTPS for remote providers.")
    return value.strip().rstrip("/")


class OpenAICompatibleAdapter:
    async def list_models(self, config: ProviderConfig, secret: str | None = None) -> list[dict]:
        base = validate_base_url(config.base_url or "")
        headers = {"Authorization": f"Bearer {secret}"} if secret else {}
        try:
            async with httpx.AsyncClient(timeout=20, follow_redirects=False) as client:
                response = await client.get(f"{base}/models", headers=headers)
                response.raise_for_status()
                data = response.json()
            return [{"id": item.get("id", ""), "name": item.get("name") or item.get("id", "")}
                    for item in data.get("data", []) if item.get("id")]
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(provider_error(exc.response.status_code)) from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise RuntimeError("Could not reach the provider model list. Check the URL and network connection.") from exc

    async def test_connection(self, config: ProviderConfig, secret: str | None = None) -> None:
        if not config.model:
            raise RuntimeError("Select a model before testing this provider.")
        await self.generate(config, [{"role": "user", "content": "Reply with OK."}], secret)

    async def generate(self, config: ProviderConfig, messages: list[dict[str, str]], secret: str | None = None) -> str:
        if not config.model:
            raise RuntimeError("Select a model in AI Settings before sending a message.")
        base = validate_base_url(config.base_url or "")
        headers = {"Authorization": f"Bearer {secret}"} if secret else {}
        try:
            async with httpx.AsyncClient(timeout=120, follow_redirects=False) as client:
                response = await client.post(f"{base}/chat/completions", headers=headers, json={
                    "model": config.model, "messages": messages, "stream": False
                })
                response.raise_for_status()
                data = response.json()
            result = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            if isinstance(result, list):
                result = "".join(part.get("text", "") for part in result if isinstance(part, dict))
            if not isinstance(result, str) or not result.strip():
                raise RuntimeError("The provider returned an empty response.")
            return result.strip()
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(provider_error(exc.response.status_code)) from exc
        except httpx.TimeoutException as exc:
            raise RuntimeError("The provider request timed out. Try again or select another model.") from exc
        except httpx.HTTPError as exc:
            raise RuntimeError("Could not connect to the provider. Check its URL and network connection.") from exc
