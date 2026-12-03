import asyncio
import unittest

from httpx import ASGITransport, AsyncClient

import test._env  # noqa: F401
from app.main import app


class HealthTests(unittest.TestCase):
    def test_health_returns_ok(self):
        async def request():
            transport = ASGITransport(app=app)
            async with AsyncClient(
                transport=transport, base_url="http://test"
            ) as client:
                return await client.get("/health")

        response = asyncio.run(request())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"fastapi": "ok"})
