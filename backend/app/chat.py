import os
import httpx
from .router.llm_router import OLLAMA_BASE_URL, OLLAMA_MODEL, ollama_status
from .secrets import get_gemini_key

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

class ProviderError(RuntimeError):
    pass

async def generate_reply(prompt: str, provider: str) -> tuple[str, str]:
    selected = provider.lower()
    if selected not in {"auto", "ollama", "gemini"}:
        raise ProviderError("Choose Auto, Ollama, or Gemini.")
    if selected in {"auto", "gemini"}:
        api_key = get_gemini_key() or os.getenv("GEMINI_API_KEY", "").strip()
        if api_key:
            return await _gemini(prompt, api_key), "gemini"
        if selected == "gemini":
            raise ProviderError("Gemini is not configured. Open AI Settings and add your Gemini API key.")
    if selected in {"auto", "ollama"}:
        status = await ollama_status()
        if not status["ollama_available"]:
            if selected == "ollama":
                raise ProviderError("Ollama is offline. Start Ollama and try again.")
            raise ProviderError("No AI provider is ready. Configure Gemini in AI Settings or start Ollama.")
        return await _ollama(prompt), "ollama"
    raise ProviderError("No AI provider is ready. Configure Gemini or start Ollama.")

async def test_gemini_key(api_key: str) -> None:
    await _gemini("Reply with the single word OK.", api_key)

async def _ollama(prompt: str) -> str:
    payload = {"model": OLLAMA_MODEL, "messages": [{"role": "user", "content": prompt}], "stream": False}
    try:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(f"{OLLAMA_BASE_URL}/api/chat", json=payload)
            response.raise_for_status()
            data = response.json()
        content = data.get("message", {}).get("content", "").strip()
        if not content:
            raise ProviderError("Ollama returned an empty response.")
        return content
    except httpx.HTTPError as exc:
        raise ProviderError(f"Ollama request failed: {exc}") from exc

async def _gemini(prompt: str, api_key: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    try:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(url, headers={"x-goog-api-key": api_key}, json={
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 32 if prompt.startswith("Reply with") else 2048}
            })
            response.raise_for_status()
            data = response.json()
        candidates = data.get("candidates", [])
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        content = "\\n".join(part.get("text", "") for part in parts).strip()
        if not content:
            raise ProviderError("Gemini returned no text. Check the model and API key.")
        return content
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in {401, 403}:
            raise ProviderError("Gemini rejected the API key. Check that the key is valid and Gemini API access is enabled.") from exc
        if exc.response.status_code == 404:
            raise ProviderError("The configured Gemini model was not found. Check the model setting.") from exc
        raise ProviderError(f"Gemini request failed with HTTP {exc.response.status_code}.") from exc
    except httpx.HTTPError as exc:
        raise ProviderError(f"Gemini connection failed: {exc}") from exc
