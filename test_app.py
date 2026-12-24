"""Le webhook ne doit écrire ni numéro ni message dans les journaux."""

import importlib
import os
import unittest
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

PHONE = "212600000000"


class TestWebhook(unittest.TestCase):
    def setUp(self):
        env = {"VERIFY_TOKEN": "verify", "HASH_SALT": "salt"}
        for patcher in (patch.dict(os.environ, env), patch("db.get_weaviate_client", return_value=MagicMock())):
            patcher.start()
            self.addCleanup(patcher.stop)
        with patch("conversation_manager.get_weaviate_client", return_value=MagicMock()):
            self.app = importlib.reload(importlib.import_module("app"))
        self.app.cm = MagicMock()
        self.client = TestClient(self.app.app)

    def test_verification(self):
        ok = {"hub.mode": "subscribe", "hub.verify_token": "verify", "hub.challenge": "42"}
        self.assertEqual(self.client.get("/webhook", params=ok).json(), 42)
        self.assertEqual(self.client.get("/webhook", params={**ok, "hub.verify_token": "no"}).status_code, 403)

    def test_message_is_handled_but_not_logged(self):
        message = {"from": PHONE, "type": "text", "text": {"body": "private question"}}
        body = {"entry": [{"changes": [{"value": {"messages": [message]}}]}]}
        with self.assertLogs(level="INFO") as logs:
            self.assertEqual(self.client.post("/webhook", json=body).status_code, 200)
        self.app.cm.handle_incoming_message.assert_called_once()
        text = " ".join(logs.output)
        self.assertNotIn(PHONE, text)
        self.assertNotIn("private question", text)

    def test_user_id_needs_a_private_salt(self):
        from session_manager import generate_user_id

        self.assertNotIn(PHONE, generate_user_id(PHONE))
        with patch.dict(os.environ, {"HASH_SALT": ""}), self.assertRaises(ValueError):
            generate_user_id(PHONE)


if __name__ == "__main__":
    unittest.main()
