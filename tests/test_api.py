import io
import time
import wave

import httpx
import pytest
from fastapi.testclient import TestClient

from jarvis.api import create_app
from jarvis.config import Settings
from jarvis.models import Router
from jarvis.store import Store


@pytest.fixture
def client(tmp_path):
    with TestClient(
        create_app(Settings(home=tmp_path, key="")),
        base_url="http://localhost",
        headers={"x-jarvis": "1"},
    ) as c:
        yield c


def test_websocket_and_jobs(client):
    assert client.get("/api/state", headers={"origin": "https://evil.invalid"}).status_code == 403
    with client.websocket_connect(
        "ws://localhost/ws", headers={"origin": "http://localhost"}
    ) as ws:
        assert "metrics" in ws.receive_json()
        i = client.post("/api/jobs", json={"text": "/sistem"}).json()["id"]
        for _ in range(30):
            row = client.get("/api/state").json()["jobs"][0]
            if row["status"] == "done":
                break
            time.sleep(0.05)
        assert i == row["id"] and row["status"] == "done"
        assert client.post("/api/power/stop", json={}).is_success
        assert client.post("/api/jobs", json={"text": "/saat"}).status_code == 400
        assert client.post("/api/power/unlock", json={}).is_success


def test_key(client):
    secret = "sk-or-" + "x" * 20
    assert client.post("/api/settings", json={"key": secret, "model": "openrouter/free"}).is_success
    state = client.get("/api/state")
    assert state.json()["configured"] and secret not in state.text
    assert secret not in client.get("/api/events").text
    assert secret not in client.post("/api/settings", json={"key": secret, "model": "bad"}).text


def test_voice(client, monkeypatch):
    async def post(self, path, body, paid):
        assert paid
        if path == "audio/speech":
            assert body["response_format"] == "pcm"
            return b"RIFF", "audio/wav"
        assert body["input_audio"]["format"] == "wav" and body["language"] == "tr"
        return {"text": "Merhaba"}

    monkeypatch.setattr(Router, "post", post)
    assert client.post("/api/speech", json={"text": "ok"}).status_code == 422
    response = client.post("/api/speech", json={"text": "ok", "approved": True})
    assert response.content == b"RIFF" and response.headers["content-type"] == "audio/wav"
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", ""))
        wav.writeframes(bytes(4800))
    assert (
        client.post("/api/transcribe?lang=tr&approved=yes", content=buf.getvalue()).json()["text"]
        == "Merhaba"
    )


def test_router(tmp_path, monkeypatch):
    import asyncio
    import ssl

    cfg = Settings(home=tmp_path, key="abc", daily=1)
    store = Store(cfg)
    router = Router(cfg, store)

    async def post(self, url, json, headers):
        assert url == "https://openrouter.ai/api/v1/chat/completions"
        assert headers["Authorization"] == "Bearer abc"
        assert json["response_format"]["type"] == "json_schema"
        return httpx.Response(
            200, json={"choices": [{"message": {"content": '{"steps":[],"answer":"Merhaba"}'}}]}
        )

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    monkeypatch.setattr(
        ssl, "create_default_context", lambda: ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    )
    assert asyncio.run(router.chat("paid/model", "selam", True)).answer == "Merhaba"
    with pytest.raises(ValueError, match="Günlük"):
        asyncio.run(router.speak("hi", "Charon"))
    store.db.close()
