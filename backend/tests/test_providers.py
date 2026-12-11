import asyncio
import unittest
from unittest.mock import patch
import httpx

from app.providers.base import ProviderConfig
from app.providers.openai_compatible import OpenAICompatibleAdapter, validate_base_url
from app.providers.gemini import GeminiAdapter


class ProviderAdapterTests(unittest.TestCase):
    def test_remote_http_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_base_url("http://example.com/v1")

    def test_localhost_http_is_allowed(self):
        self.assertEqual(validate_base_url("http://127.0.0.1:1234/v1"), "http://127.0.0.1:1234/v1")

    def test_url_credentials_are_rejected(self):
        with self.assertRaises(ValueError):
            validate_base_url("https://user:secret@example.com/v1")

    def test_openai_compatible_uses_selected_model_and_bearer_key(self):
        seen = {}
        def handler(request):
            seen["url"] = str(request.url)
            seen["auth"] = request.headers.get("authorization")
            import json
            seen["body"] = json.loads(request.content)
            return httpx.Response(200, json={"choices":[{"message":{"content":"Ready"}}]})
        transport = httpx.MockTransport(handler)
        original = httpx.AsyncClient
        def factory(**kwargs):
            return original(transport=transport, **kwargs)
        async def run():
            adapter = OpenAICompatibleAdapter()
            config = ProviderConfig(id="openrouter", type="openai", name="OpenRouter",
                                    base_url="https://openrouter.ai/api/v1", model="test/model")
            with patch("app.providers.openai_compatible.httpx.AsyncClient", side_effect=factory):
                result = await adapter.generate(config, [{"role":"user","content":"hello"}], "test-key")
            self.assertEqual(result, "Ready")
        asyncio.run(run())
        self.assertEqual(seen["url"], "https://openrouter.ai/api/v1/chat/completions")
        self.assertEqual(seen["auth"], "Bearer test-key")
        self.assertEqual(seen["body"]["model"], "test/model")

    def test_gemini_model_discovery_requires_key(self):
        async def run():
            with self.assertRaisesRegex(RuntimeError, "API key"):
                await GeminiAdapter().list_models(ProviderConfig("gemini","gemini","Gemini"), None)
        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
