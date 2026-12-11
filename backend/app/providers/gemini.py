from __future__ import annotations

import httpx
from .base import ProviderConfig, provider_error


class GeminiAdapter:
    async def list_models(self, config: ProviderConfig, secret: str | None = None) -> list[dict]:
        if not secret:
            raise RuntimeError("Add a Gemini API key in AI Settings.")
        try:
            async with httpx.AsyncClient(timeout=20, follow_redirects=False) as client:
                response = await client.get("https://generativelanguage.googleapis.com/v1beta/models",
                                            headers={"x-goog-api-key": secret})
                response.raise_for_status()
                data = response.json()
            return [{"id": item["name"].removeprefix("models/"),
                     "name": item.get("displayName") or item["name"].removeprefix("models/")}
                    for item in data.get("models", []) if "generateContent" in item.get("supportedGenerationMethods", [])]
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(provider_error(exc.response.status_code)) from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise RuntimeError("Could not reach Gemini. Check the API key and network connection.") from exc

    async def test_connection(self, config: ProviderConfig, secret: str | None = None) -> None:
        if not secret:
            raise RuntimeError("Add a Gemini API key in AI Settings.")
        if not config.model:
            raise RuntimeError("Select a Gemini model before testing this provider.")
        await self.generate(config, [{"role": "user", "content": "Reply with OK."}], secret)

    async def generate(self, config: ProviderConfig, messages: list[dict[str, str]], secret: str | None = None) -> str:
        if not secret:
            raise RuntimeError("Add a Gemini API key in AI Settings.")
        model = config.model or "gemini-2.5-flash"
        contents = []
        for message in messages:
            role = "model" if message["role"] == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": message["content"]}]})
        try:
            async with httpx.AsyncClient(timeout=120, follow_redirects=False) as client:
                response = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    headers={"x-goog-api-key": secret},
                    json={"contents": contents, "generationConfig": {"temperature": 0.2, "maxOutputTokens": 2048}})
                response.raise_for_status()
                data = response.json()
            candidates = data.get("candidates", [])
            parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
            result = "\n".join(part.get("text", "") for part in parts).strip()
            if not result:
                raise RuntimeError("Gemini returned no text. Check the selected model and API key.")
            return result
        except httpx.HTTPStatusError as exc:
            raise RuntimeError(provider_error(exc.response.status_code)) from exc
        except httpx.TimeoutException as exc:
            raise RuntimeError("Gemini request timed out. Try again or select another model.") from exc
        except httpx.HTTPError as exc:
            raise RuntimeError("Could not connect to Gemini. Check your network connection.") from exc
