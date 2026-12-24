import asyncio
import time
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi.testclient import TestClient

from jarvis import desktop, overview
from jarvis.api import create_app
from jarvis.config import Settings
from jarvis.models import Router
from jarvis.planner import plan
from jarvis.store import Store
from jarvis.streaming import sink, stream_pcm


@pytest.mark.parametrize(
    "text,tool,arg",
    [
        ("Arka planda ne açık?", "overview", ""),
        ("Hey Jarvis, arkaplanda neler çalışıyor?", "overview", ""),
        ("Arka planda açık olan sekmeler", "overview", "tabs"),
        ("Chrome'da hangi sekmeler açık?", "overview", "tabs"),
        ("Sekmeleri göster", "overview", "tabs"),
        ("Açık pencereleri listele", "overview", ""),
        ("/sekmeler", "overview", "tabs"),
        ("Ekranda ne var?", "vision", "Ekranda ne var?"),
        ("Ekranı analiz et", "vision", "Ekranı analiz et"),
        ("Ekran ayarlarını aç", "settings", "ekran"),
        ("CPU kullanım durumu", "system", ""),
    ],
)
def test_intent(text, tool, arg):
    assert plan(text) == [{"tool": tool, "arg": arg}]


def test_minimized_and_restricted():
    browser = dict(
        name="msedge",
        minimized=True,
        focused=False,
        tabs=["Sekme", "token=private"],
        browser=True,
        partial=True,
    )
    other = dict(browser, name="WINWORD", browser=False, tabs=[])
    rows = dict(windows=[browser, other], background=["tray"])
    summary, items = overview.describe(rows, True)
    assert "Sekme" not in summary and "erişilemedi" in summary
    assert len(items) == 1 and items[0]["minimized"]
    assert items[0]["tabs"] == ["Sekme", "[Gizlendi]"]
    assert overview.describe(rows)[1][-1]["background"]
    assert overview.describe([], True)[1] == []


@pytest.fixture
def client(tmp_path):
    with TestClient(
        create_app(Settings(home=tmp_path, key="offline")), client=("desktop", 0)
    ) as api:
        yield api


def wait(client, status):
    for _ in range(80):
        job = client.get("/api/state").json()["jobs"][0]
        if job["status"] == status:
            return job
        time.sleep(0.025)
    pytest.fail(str(job))


def test_local_only(client, monkeypatch):
    inspect = AsyncMock(return_value=("2 sekme", [{"app": "local", "tabs": ["test-private"]}]))
    monkeypatch.setattr(overview, "inspect", inspect)
    monkeypatch.setattr(Router, "chat", AsyncMock(side_effect=AssertionError()))
    client.post("/api/jobs", json={"text": "arka planda ne açık"})
    row = wait(client, "done")
    assert row["windows"][0]["tabs"] == ["test-private"]
    assert "test-private" not in str(row["outputs"])
    inspect.assert_awaited_once_with("")
    assert "test-private" not in client.get("/api/events").text


def test_same_frame_only(client, monkeypatch):
    capture = AsyncMock(side_effect=["frame-A", "frame-B"])
    chat = AsyncMock(return_value="Deneme")
    monkeypatch.setattr(desktop, "screenshot", capture)
    monkeypatch.setattr(Router, "chat", chat)
    ident = client.post("/api/jobs", json={"text": "ekranı analiz et"}).json()["id"]
    wait(client, "approval")
    approve = f"/api/jobs/{ident}/approve"
    assert client.post(approve, json={}).status_code == 400
    capture.assert_not_awaited()
    a = client.post(f"/api/screen/{ident}", json={}).json()
    b = client.post(f"/api/screen/{ident}", json={}).json()
    assert client.post(approve, json={"token": a["token"]}).status_code == 400
    chat.assert_not_awaited()
    assert client.post(approve, json={"token": b["token"]}).is_success
    row = wait(client, "done")
    assert chat.await_count == 1 and chat.call_args.kwargs["image"] == "frame-B"
    assert "frame-B" not in str(row) and b["token"] not in str(row)
    assert client.post(f"/api/screen/{ident}", json={}).status_code == 400


def test_reject_screen(client, monkeypatch):
    capture = AsyncMock(return_value="local")
    monkeypatch.setattr(desktop, "screenshot", capture)
    chat = AsyncMock()
    monkeypatch.setattr(Router, "chat", chat)
    i = client.post("/api/jobs", json={"text": "/ekran oku"}).json()["id"]
    wait(client, "approval")
    client.post(f"/api/screen/{i}", json={})
    client.post(f"/api/jobs/{i}/cancel", json={})
    assert client.post(f"/api/jobs/{i}/approve", json={}).status_code == 400
    chat.assert_not_awaited()


def test_audio_transport(tmp_path):
    async def run():
        cfg = Settings(home=tmp_path, key="test")
        store = Store(cfg)
        router = Router(cfg, store)
        calls = []

        async def emit(chunk, rate):
            calls.append((len(chunk), rate))

        def respond(request):
            return httpx.Response(
                200, content=bytes(11000), headers={"Content-Type": "audio/pcm;rate=24000"}
            )

        token = sink.set(emit)
        try:
            async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
                router.pool = client
                assert await router.speak("Test", "Charon") is None
                assert router.count() == 1
                assert calls == [(4096, 24000), (4096, 24000), (2808, 24000)]
                bad = httpx.Response(200, content=bytes(19), headers={"Content-Type": "audio/pcm"})
                with pytest.raises(ValueError):
                    await stream_pcm(bad, emit)
        finally:
            sink.reset(token)
            store.db.close()

    asyncio.run(run())
