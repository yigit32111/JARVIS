import asyncio
import time
from unittest.mock import AsyncMock

import httpx
import pytest

from jarvis import connectors, desktop
from jarvis.config import Settings
from jarvis.engine import Engine
from jarvis.memory import Memory, cosine
from jarvis.metrics import Metrics
from jarvis.models import Choice, Proposal, free
from jarvis.planner import plan
from jarvis.store import Store
from jarvis.tools import Tools

run = asyncio.run


@pytest.fixture
def engine(tmp_path):
    cfg = Settings(home=tmp_path, key="test", router="openrouter/free")
    store = Store(cfg)
    yield Engine(store, Tools(cfg, Memory(cfg, store), Metrics()))
    store.db.close()


@pytest.mark.parametrize(
    ("text", "tool"),
    [
        ("Jarvis, saat kaç?", "clock"),
        ("Şu anki işlemci yükü", "system"),
        ("Bunu hatırla: X", "memory"),
        ("YouTube'da jazz ara", "browser"),
        ("hello", "agent"),
        ("not defterini aç", "app"),
        ("/kod test.py | merhaba", "generate"),
    ],
)
def test_plan(text, tool):
    assert plan(text)[0]["tool"] == tool


def test_pipeline(engine):
    i = engine.enqueue("/sistem\n/saat\n/rapor", repeat=60)
    run(engine.execute(i))
    row = engine.store.get(i)
    assert row["status"] == "done" and "CPU" in row["outputs"][-1]
    assert engine.store.get(i + 1)["due"] > time.time()


def test_approval(engine):
    i = engine.enqueue("/yaz deneme.txt | merhaba\n/oku deneme.txt")
    run(engine.execute(i))
    assert engine.store.get(i)["status"] == "approval"
    assert not list(engine.tools.cfg.workspace.iterdir())
    engine.control(i, "approve")
    run(engine.execute(i))
    assert engine.store.get(i)["outputs"][-1] == "merhaba"
    with pytest.raises(ValueError):
        engine.control(i, "approve")


@pytest.mark.parametrize(
    "name",
    [
        "../escape.txt",
        "CON.txt",
        "bad:alt.txt",
        "x.exe",
        "C:\\evil.txt",
        "file.md/other.txt",
        "test.txt.",
    ],
)
def test_paths(tmp_path, name):
    with pytest.raises(ValueError):
        desktop.file_at(tmp_path, name)


def test_shell(tmp_path):
    with pytest.raises(ValueError):
        run(desktop.terminal(tmp_path, "git status && whoami"))
    assert "Python" in run(desktop.terminal(tmp_path, "python --version"))


def test_memory(engine):
    mem = engine.tools.memory
    i = run(mem.save("Özel proje"))
    assert b"proje" not in engine.store.db.execute("SELECT body FROM memories").fetchone()[0]
    assert run(mem.find("proje"))[0]["id"] == i
    run(mem.save("updated", ident=i))
    assert not run(mem.find("proje"))
    r = engine.tools.router
    r.vectors = AsyncMock(return_value=[[1, 0], [0.8, 0.2]])
    assert run(mem.semantic("güncel", r)) == ["updated"]
    assert cosine([1, 0], [0, 1]) == 0
    engine.store.forget(i)
    assert not run(mem.find())
    with pytest.raises(ValueError):
        engine.enqueue("token=secret")


def test_stop_and_recovery(engine):
    i = engine.enqueue("/saat")
    engine.store.save(engine.store.get(i), "running")
    Engine(engine.store, engine.tools)
    assert engine.store.get(i)["status"] == "queued"
    engine.stop()
    assert engine.store.get(i)["status"] == "paused"
    with pytest.raises(ValueError):
        engine.enqueue("/saat")
    engine.store.stop(False)
    engine.control(i, "resume")
    row = engine.store.get(i)
    row["inflight"] = True
    engine.store.save(row, "running")
    Engine(engine.store, engine.tools)
    assert engine.store.get(i)["status"] == "failed"


def test_retry(engine):
    engine.tools.run = AsyncMock(side_effect=[httpx.ConnectError("offline"), "OK"])
    i = engine.enqueue("/saat")
    run(engine.execute(i))
    assert engine.store.get(i)["attempt"] == 1
    run(engine.execute(i))
    assert engine.store.get(i)["status"] == "done"


def test_agent(engine):
    router = engine.tools.router
    router.chat = AsyncMock(
        return_value=Proposal(
            steps=[Choice(tool="system", arg=""), Choice(tool="report", arg="")], answer=""
        )
    )
    i = engine.enqueue("Test")
    run(engine.execute(i))
    assert "CPU" in engine.store.get(i)["outputs"][-1]
    router.chat.reset_mock()
    engine.store.configure("model", "openai/gpt-4o-mini")
    i = engine.enqueue("Test")
    run(engine.execute(i))
    router.chat.assert_awaited_once()
    assert engine.store.get(i)["status"] == "done"
    scheduled = engine.enqueue("Test", repeat=60)
    run(engine.execute(scheduled))
    assert engine.store.get(scheduled)["status"] == "approval"
    assert free("openrouter/free") and not free("abc/free")


def test_network(engine, monkeypatch):
    with pytest.raises(ValueError):
        run(connectors.github("../foo"))
    with pytest.raises(ValueError):
        run(connectors.mcp(engine.tools.cfg, "invalid {}"))
    monkeypatch.setattr(
        connectors,
        "fetch",
        AsyncMock(
            return_value=b"<rss><channel><item><title>News</title><link>https://example.org</link></item></channel></rss>"
        ),
    )
    assert "News" in run(connectors.news(""))
