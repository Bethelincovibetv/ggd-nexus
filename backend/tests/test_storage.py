import os
import tempfile
import unittest
from unittest.mock import patch

class ConversationStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.temp.name, "nexus-test.db")
        patcher = patch.dict(os.environ, {"NEXUS_DB_PATH": self.db})
        patcher.start()
        self.addCleanup(patcher.stop)
        from app import storage
        storage.engine.dispose()
        storage.DB_PATH = self.db
        storage.engine = storage.create_engine(f"sqlite:///{self.db}", connect_args={"check_same_thread": False})
        self.storage = storage
        storage.init_db()

    def tearDown(self):
        self.storage.engine.dispose()
        self.temp.cleanup()

    def test_exchange_is_persisted_and_retrievable(self):
        self.storage.save_exchange("conversation-1", "Hello Nexus", "ollama", "Hello", "Hi there")
        result = self.storage.get_conversation("conversation-1")
        self.assertEqual(result["conversation"]["title"], "Hello Nexus")
        self.assertEqual([message["role"] for message in result["messages"]], ["user", "assistant"])
        self.assertEqual(result["messages"][1]["content"], "Hi there")

    def test_user_message_is_persisted_before_provider_reply(self):
        self.storage.save_user_message("conversation-failed", "First prompt", "First prompt", "gemini")
        result = self.storage.get_conversation("conversation-failed")
        self.assertEqual(result["conversation"]["title"], "First prompt")
        self.assertEqual(len(result["messages"]), 1)
        self.assertEqual(result["messages"][0]["role"], "user")
        self.assertEqual(result["messages"][0]["content"], "First prompt")

    def test_assistant_reply_can_be_saved_after_user_message(self):
        self.storage.save_user_message("conversation-2", "Hello", "Hello", "auto")
        self.storage.save_assistant_message("conversation-2", "ollama", "Hi")
        result = self.storage.get_conversation("conversation-2")
        self.assertEqual([message["role"] for message in result["messages"]], ["user", "assistant"])
        self.assertEqual(result["messages"][1]["provider"], "ollama")

    def test_unknown_conversation_returns_none(self):
        self.assertIsNone(self.storage.get_conversation("missing"))

if __name__ == "__main__":
    unittest.main()
