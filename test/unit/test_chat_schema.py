import unittest

from pydantic import ValidationError

import test._env  # noqa: F401
from app.schemas.chat import ChatRequest


class ChatRequestTests(unittest.TestCase):
    def test_defaults_fill_in_when_only_messages_are_sent(self):
        body = ChatRequest(messages=[{"role": "user", "content": "hi"}])
        self.assertEqual(body.temperature, 0.5)
        self.assertEqual(body.max_tokens, 512)
        self.assertTrue(body.stream)

    def test_empty_body_is_rejected(self):
        with self.assertRaises(ValidationError):
            ChatRequest()
