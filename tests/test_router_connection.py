"""Regression coverage for the actual desktop HTTP pool, without network use."""

import asyncio
import ssl

import httpx
import pytest
from fastapi.testclient import TestClient

from jarvis.api import create_app
from jarvis.config import Settings
from jarvis.models import Router
from jarvis.store import Store


def test_verify_and_chat_share_system_trust(tmp_path, monkeypatch):
    original = httpx.AsyncClient
    clients = []
    calls = []

    def reply(request):
        calls.append(request.url.path)
        if request.url.path.endswith("/key"):
            return httpx.Response(200, json={"data": {}})
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    def client(**kwargs):
        clients.append(kwargs)
        return original(transport=httpx.MockTransport(reply), **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", client)
    cfg = Settings(home=tmp_path, key="test")
    with TestClient(create_app(cfg), client=("desktop", 0)) as desktop:
        assert desktop.post("/api/verify").is_success
        # The router is used directly inside the worker, not through a second pool.
        assert desktop.post("/api/jobs", json={"text": "/sor selam"}).is_success
        state = desktop.get("/api/state").json()
        for _ in range(5):
            if state["jobs"][0]["status"] in ("done", "failed"):
                break
            state = desktop.get("/api/state", params={"since": state["revision"]}).json()
        assert state["jobs"][0]["outputs"] == ["ok"]
    assert calls == ["/api/v1/key", "/api/v1/chat/completions"]
    assert len(clients) == 1
    options = clients[0]
    assert options["trust_env"] is False
    context = options["verify"]
    assert isinstance(context, ssl.SSLContext)
    assert context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED
    assert context.cert_store_stats()["x509_ca"] > 0


@pytest.mark.parametrize(
    "failure,reserved",
    [
        (httpx.ConnectError, 0),
        (httpx.ConnectTimeout, 0),
        (httpx.PoolTimeout, 0),
        (httpx.ReadTimeout, 1),
        (httpx.WriteError, 1),
    ],
)
def test_only_unsent_calls_release_their_slot(tmp_path, failure, reserved):
    cfg = Settings(home=tmp_path, key="test", daily=1)
    store = Store(cfg)

    def fail(request):
        raise failure("private diagnostics")

    async def run():
        router = Router(cfg, store)
        async with httpx.AsyncClient(transport=httpx.MockTransport(fail)) as client:
            router.pool = client
            with pytest.raises(failure):
                await router.speak("test", "Charon")
            assert router.count() == reserved
            assert "private diagnostics" not in str(store.events())

    try:
        asyncio.run(run())
    finally:
        store.db.close()


def test_certificate_error_across_chat_and_speech(tmp_path, monkeypatch):
    async def fail(*args, **kwargs):
        raise httpx.ConnectError("CERTIFICATE_VERIFY_FAILED private diagnostics")

    monkeypatch.setattr(httpx.AsyncClient, "post", fail)
    cfg = Settings(home=tmp_path, key="test", router="paid/model", daily=1)
    with TestClient(create_app(cfg), client=("desktop", 0)) as desktop:
        desktop.post("/api/jobs", json={"text": "selam"}).raise_for_status()
        state = desktop.get("/api/state").json()
        for _ in range(5):
            if state["jobs"][0]["status"] == "failed":
                break
            state = desktop.get("/api/state", params={"since": state["revision"]}).json()
        assert state["paid"] == 0
        error = state["jobs"][0]["error"]
        assert "sertifikası" in error and "private diagnostics" not in error
        response = desktop.post("/api/speech", json={"text": "test"})
        assert response.status_code == 502
        assert response.json()["error"] == error
        assert desktop.get("/api/state").json()["paid"] == 0
