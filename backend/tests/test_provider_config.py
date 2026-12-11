import os
import tempfile
import unittest
from unittest.mock import patch


class ProviderConfigTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.temp.name, "providers.db")
        patcher = patch.dict(os.environ, {"NEXUS_DB_PATH": self.db})
        patcher.start()
        self.addCleanup(patcher.stop)
        from app import storage
        storage.engine.dispose()
        storage.DB_PATH = self.db
        storage.engine = storage.create_engine("sqlite:///" + self.db, connect_args={"check_same_thread": False})
        storage.init_db()
        self.storage = storage
        from app import provider_config
        self.config = provider_config

    def tearDown(self):
        self.storage.engine.dispose()
        self.temp.cleanup()

    def test_provider_configuration_persists_without_secret_field(self):
        self.config.save_config("openrouter", "openai", "OpenRouter",
                                "https://openrouter.ai/api/v1", "provider/model")
        result = self.config.get_config("openrouter")
        self.assertEqual(result.model, "provider/model")
        saved = self.storage.get_provider_config("openrouter")
        self.assertNotIn("api_key", saved)
        self.assertNotIn("secret", saved)

    def test_rejects_remote_plain_http(self):
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            self.config.save_config("custom", "openai", "Custom", "http://example.com/v1", "model")

    def test_default_ollama_configuration_is_available(self):
        result = self.config.get_config("ollama")
        self.assertEqual(result.type, "ollama")
        self.assertEqual(result.base_url, "http://127.0.0.1:11434")


if __name__ == "__main__":
    unittest.main()
