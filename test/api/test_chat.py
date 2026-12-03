import asyncio
import json
import unittest

from httpx import ASGITransport, AsyncClient

import test._env  # noqa: F401
from app.main import app
from app.routers import vllm_serve
from app.security.deps import get_current_user


class _Stream:
    def __init__(self, status_code, lines):
        self.status_code = status_code
        self._lines = lines

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_exc):
        return False

    async def aread(self):
        return b"triton rejected"

    async def aiter_lines(self):
        for line in self._lines:
            yield line


class _Client:
    sent = None

    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_exc):
        return False

    def stream(self, _method, _url, json=None):
        _Client.sent = json
        return _Stream(200, ['data: {"text_output": "Hello"}'])


class _BrokenClient(_Client):
    def stream(self, _method, _url, json=None):
        _Client.sent = json
        return _Stream(400, [])


class FakeUser:
    id = 1
    email = "user@example.com"


async def _as_user():
    return FakeUser()


class ChatRouteTests(unittest.TestCase):
    def setUp(self):
        app.dependency_overrides[get_current_user] = _as_user
        self._original = vllm_serve.httpx.AsyncClient

    def tearDown(self):
        vllm_serve.httpx.AsyncClient = self._original
        app.dependency_overrides.clear()

    def test_chat_forwards_flat_payload_and_triton_lines(self):
        vllm_serve.httpx.AsyncClient = _Client

        async def request():
            transport = ASGITransport(app=app)
            async with AsyncClient(
                transport=transport, base_url="http://test"
            ) as client:
                return await client.post(
                    "/v2/models/qwen2.5-1.5b/chat",
                    json={
                        "messages": [{"role": "user", "content": "Hi"}],
                        "max_tokens": 20,
                    },
                )

        response = asyncio.run(request())
        self.assertEqual(response.status_code, 200)
        self.assertIn('"text_output": "Hello"', response.text)
        self.assertIn("data: [DONE]", response.text)

        sent = _Client.sent
        self.assertTrue(sent["stream"])
        self.assertEqual(sent["max_tokens"], 20)
        self.assertNotIn("parameters", sent)
        self.assertIn("<|im_start|>user\nHi<|im_end|>", sent["text_input"])
        self.assertTrue(sent["text_input"].endswith("<|im_start|>assistant\n"))

    def test_chat_surfaces_triton_error_body(self):
        vllm_serve.httpx.AsyncClient = _BrokenClient

        async def request():
            transport = ASGITransport(app=app)
            async with AsyncClient(
                transport=transport, base_url="http://test"
            ) as client:
                return await client.post(
                    "/v2/models/qwen2.5-1.5b/chat",
                    json={"messages": [{"role": "user", "content": "Hi"}]},
                )

        response = asyncio.run(request())
        self.assertEqual(response.status_code, 200)
        payload = json.loads(response.text.removeprefix("data: ").split("\n", 1)[0])
        self.assertEqual(payload["error"], "triton rejected")
