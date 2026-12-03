import threading
from pathlib import Path

import requests
from locust import HttpUser, between, task

IMAGE = (
    Path(__file__).resolve().parents[1] / "test_data" / "imgs" / "add_your_image.png"
).read_bytes()
EMAIL = "load@example.com"
PASSWORD = "secret"


_token = None
_lock = threading.Lock()


def _login_once(host):
    global _token
    with _lock:
        if _token:
            return _token
        requests.post(
            f"{host}/auth/register",
            json={"email": EMAIL, "password": PASSWORD},
            timeout=30,
        )
        response = requests.post(
            f"{host}/auth/login",
            data={"username": EMAIL, "password": PASSWORD},
            timeout=30,
        )
        response.raise_for_status()
        _token = response.json()["access_token"]
        return _token


class _LoggedInUser(HttpUser):
    abstract = True
    wait_time = between(0.05, 0.2)

    def on_start(self):
        token = _login_once(self.host)
        self.client.headers["Authorization"] = f"Bearer {token}"


class VisionUser(_LoggedInUser):
    @task
    def classify(self):
        with self.client.post(
            "/v2/models/mobilenet-v3-large/vision",
            files={"file": ("i.png", IMAGE, "image/png")},
            timeout=30,
            catch_response=True,
        ) as response:
            if response.status_code != 200 or b"predictions" not in response.content:
                response.failure(f"{response.status_code} {response.text[:200]}")
            else:
                response.success()


class ChatUser(_LoggedInUser):
    """Qwen через SSE. Время запроса включает всю генерацию, не первый байт."""

    @task
    def chat(self):
        with self.client.post(
            "/v2/models/qwen2.5-1.5b/chat",
            json={
                "messages": [{"role": "user", "content": "Capital of France?"}],
                "max_tokens": 32,
                "temperature": 0,
                "stream": True,
            },
            timeout=120,
            stream=True,
            catch_response=True,
        ) as response:
            body = response.content
            if response.status_code != 200 or b"text_output" not in body:
                response.failure(f"{response.status_code} {body[:200]!r}")
            else:
                response.success()
