import asyncio
import os
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from jarvis import desktop
from jarvis.config import Settings
from jarvis.engine import Engine
from jarvis.memory import Memory
from jarvis.metrics import Metrics
from jarvis.models import Proposal
from jarvis.store import Store
from jarvis.tools import Tools


def test_store_reopen(tmp_path):
    cfg = Settings(home=tmp_path, key="")
    store = Store(cfg)
    store.configure("api", "private")
    store.stop(True)
    store.db.close()
    store = Store(cfg)
    assert store.setting("api") == "private" and store.stopped
    store.db.close()


def test_untrusted_tool():
    with pytest.raises(ValidationError):
        Proposal(steps=[{"tool": "terminal", "arg": "git status"}], answer="")


def test_generated_write(tmp_path):
    cfg = Settings(home=tmp_path, key="example", router="openrouter/free", code_model="")
    store = Store(cfg)
    tools = Tools(cfg, Memory(cfg, store), Metrics())
    tools.router.chat = AsyncMock(return_value="print(123)")
    engine = Engine(store, tools)
    i = engine.enqueue("/kod example.py | sayı yaz")
    asyncio.run(engine.execute(i))
    assert store.get(i)["status"] == "approval"
    assert not (cfg.workspace / "example.py").exists()
    engine.control(i, "approve")
    asyncio.run(engine.execute(i))
    assert desktop.read(cfg.workspace, "example.py") == "print(123)"
    store.db.close()


def test_disabled(tmp_path):
    cfg = Settings(home=tmp_path, enabled=frozenset({"system"}))
    store = Store(cfg)
    engine = Engine(store, Tools(cfg, Memory(cfg, store), Metrics()))
    i = engine.enqueue("/yaz deneme.txt | text")
    asyncio.run(engine.execute(i))
    assert store.get(i)["status"] == "failed"
    assert not list(cfg.workspace.iterdir())
    store.db.close()


@pytest.mark.skipif(os.environ.get("JARVIS_TEST_DOCKER") != "1", reason="explicit Docker test")
def test_isolation():
    code = """import os, pathlib
assert os.getuid()==65534
assert os.statvfs('/').f_flag & os.ST_RDONLY
assert set(os.listdir('/sys/class/net')) == {'lo'}
assert not pathlib.Path('/var/run/docker.sock').exists()
print(6*7)"""
    assert asyncio.run(desktop.sandbox(code)) == "42"
