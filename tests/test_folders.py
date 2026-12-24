import asyncio
import os
from unittest.mock import AsyncMock, Mock

import pytest

from jarvis import folders
from jarvis.config import Settings
from jarvis.engine import Engine
from jarvis.memory import Memory
from jarvis.models import Choice, Proposal
from jarvis.planner import plan
from jarvis.store import Store
from jarvis.tools import Tools


@pytest.fixture
def places(tmp_path, monkeypatch):
    desktop = tmp_path / "Desktop"
    desktop.mkdir()
    (desktop / "Yaz Projeleri").mkdir()
    (desktop / "folder.exe").write_text("test")
    (tmp_path / "Arşiv").mkdir()
    (tmp_path / "Arşiv" / "Müşteri Sunumları").mkdir()
    monkeypatch.setattr(
        folders, "roots", lambda: {"home": tmp_path, "desktop": desktop, "masaustu": desktop}
    )
    monkeypatch.setattr(folders, "require_windows", lambda: None)
    monkeypatch.setattr(os, "startfile", Mock(), raising=False)
    return desktop


@pytest.mark.parametrize(
    "phrase,target",
    [
        ("İndirilenleri aç", "İndirilenler"),
        ("Masaüstünü aç", "Masaüstü"),
        ("Jarvis, bana Belgelerimi açar mısın?", "Belgelerim"),
        ("Masaüstündeki Yaz Projeleri klasörünü aç", "Masaüstü/Yaz Projeleri"),
        ("Lütfen Sunumlar adlı klasörü göster", "Sunumlar"),
        ("Open the Design folder", "Design"),
        (r"C:\Yeni Klasör aç", r"C:\Yeni Klasör"),
        ("/klasör Çalışma", "Çalışma"),
    ],
)
def test_phrase(phrase, target):
    assert plan(phrase) == [{"tool": "folder", "arg": target}]


def test_real_paths(places):
    assert folders.resolve("Masaüstü/Yaz Projeleri") == places / "Yaz Projeleri"
    assert folders.resolve("musteri sunumlari").name == "Müşteri Sunumları"
    assert folders.resolve(str(places)) == places
    assert folders.resolve("Masaüstü") == places
    with pytest.raises(ValueError):
        folders.resolve(str(places / "folder.exe"))
    assert not os.startfile.called


@pytest.mark.parametrize(
    "path",
    [
        "..",
        "../Windows",
        r"\\server\share",
        r"\\?\C:\Windows",
        "shell:AppsFolder",
        "https://example.com",
        "C:relative",
        "NUL:",
        "*.exe",
        "",
    ],
)
def test_no_nonlocal_targets(places, path):
    with pytest.raises(ValueError):
        folders.resolve(path)


def test_choose_duplicate(places):
    (places / "Özel").mkdir()
    (places / "Özel" / "Belgeler 2026").mkdir()
    (places.parent / "Arşiv" / "Belgeler 2026").mkdir()
    with pytest.raises(folders.Ambiguous) as err:
        folders.resolve("Belgeler 2026")
    assert len(err.value.paths) == 2
    assert not os.startfile.called


def test_model_tool_and_conversation(places):
    cfg = Settings(home=places.parent / "state", key="test", router="paid/example")
    store = Store(cfg)
    try:
        tools = Tools(cfg, Memory(cfg, store), None)
        engine = Engine(store, tools)
        router = tools.router
        router.chat = AsyncMock(return_value=Proposal(answer="Merhaba", steps=[]))
        group = "voice-session"
        i = engine.enqueue("Bugün sunum hazırlıyorum", conversation=group)
        asyncio.run(engine.execute(i))
        assert store.get(i)["status"] == "done"
        assert "sunum" in router.context(group)
        assert "sunum" not in router.context("another")
        assert not router.context()
        router.chat.return_value = Proposal(
            answer="", steps=[Choice(tool="folder", arg="Müşteri Sunumları")]
        )
        i = engine.enqueue(
            "Çalıştığım müşteri sunumlarının olduğu yere götür beni", conversation=group
        )
        asyncio.run(engine.execute(i))
        assert store.get(i)["status"] == "done"
        assert "sunum" in router.chat.call_args.kwargs["context"]
        os.startfile.assert_called_once_with(
            str(places.parent / "Arşiv" / "Müşteri Sunumları"), "open"
        )
        router.chat.reset_mock()
        i = engine.enqueue("Üzerinde çalıştığım müşteri klasörünü aç")
        asyncio.run(engine.execute(i))
        assert store.get(i)["status"] == "done"
        router.chat.assert_awaited_once()
        assert "Müşteri Sunumları" not in router.chat.call_args.args[1]
        router.chat.reset_mock()
        for text in ("/klasör bulunmayan", r"C:\yok-jarvis-12345 aç"):
            i = engine.enqueue(text)
            asyncio.run(engine.execute(i))
            assert store.get(i)["status"] == "failed"
        router.chat.assert_not_awaited()
        i = engine.enqueue("/sor Merhaba")
        router.chat.return_value = "Selam"
        asyncio.run(engine.execute(i))
        assert store.get(i)["status"] == "done"
    finally:
        store.db.close()
