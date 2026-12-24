import asyncio
import os
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from jarvis import windows
from jarvis.config import Settings
from jarvis.engine import Engine
from jarvis.models import Choice
from jarvis.planner import plan
from jarvis.store import Store
from jarvis.tools import Tools, allowed

run = asyncio.run


@pytest.fixture
def engine(tmp_path, monkeypatch):
    monkeypatch.setattr(windows, "require_windows", lambda: None)
    monkeypatch.setattr(windows, "_empty", Mock())
    monkeypatch.setattr(windows, "bin_count", Mock(side_effect=[1, 0]))
    cfg = Settings(home=tmp_path, key="", enabled=frozenset({"settings", "recycle", "music"}))
    store = Store(cfg)
    yield Engine(store, Tools(cfg, SimpleNamespace(store=store), None))
    store.db.close()


@pytest.mark.parametrize(
    "phrase,tool,arg",
    [
        ("Hey Jarvis, ayarları aç!", "settings", ""),
        ("Windows ayarlarını aç", "settings", ""),
        ("Ses ayarlarını açar mısın?", "settings", "ses"),
        ("Çöp kutusunu temizle.", "recycle", ""),
        ("Geri dönüşüm kutusunu boşalt", "recycle", ""),
        ("MÜZİK AÇ", "music", "auto"),
        ("Spotify'dan müzik aç", "music", "spotify"),
        ("YouTube’dan bir şarkı çal", "music", "youtube"),
        ("Hey Carvis, müzik açar mısın?", "music", "auto"),
    ],
)
def test_direct(phrase, tool, arg):
    assert plan(phrase) == [{"tool": tool, "arg": arg}]


@pytest.mark.parametrize("tool", ["settings", "recycle", "music"])
def test_tool_permissions(tool):
    if tool == "recycle":
        with pytest.raises(ValueError):
            Choice(tool=tool, arg="")
    else:
        assert Choice(tool=tool, arg="").tool == tool
    with pytest.raises(ValueError):
        allowed(Settings(enabled=frozenset()), tool)
    assert plan("Çöp kutusunu temizleme")[0]["tool"] == "agent"


def test_settings(engine, monkeypatch):
    start = Mock()
    monkeypatch.setattr(os, "startfile", start, raising=False)
    ident = engine.enqueue("Ayarları aç")
    run(engine.execute(ident))
    assert engine.store.get(ident)["status"] == "done"
    with pytest.raises(ValueError):
        windows.settings("file:///bad")
    start.assert_called_once_with("ms-settings:")


@pytest.mark.parametrize("action", ["cancel", "approve", "restart", "expired"])
def test_recycle(engine, action):
    ident = engine.enqueue("çöp kutusunu temizle")
    run(engine.execute(ident))
    assert engine.store.get(ident)["status"] == "approval"
    windows._empty.assert_not_called()
    engine.control(ident, "cancel" if action == "cancel" else "approve")
    if action == "restart":
        engine = Engine(engine.store, engine.tools)
    if action == "expired":
        engine.recycle_grants[ident] = 0
    run(engine.execute(ident))
    run(engine.execute(ident))
    if action == "approve":
        windows._empty.assert_called_once_with()
        assert engine.store.get(ident)["status"] == "done"
    else:
        windows._empty.assert_not_called()
        assert engine.store.get(ident)["status"] == (
            "cancelled" if action == "cancel" else "approval"
        )


def test_empty_and_partial(engine):
    windows.bin_count.side_effect = [0, 2, 1]
    assert "zaten boş" in windows.recycle()
    windows._empty.assert_not_called()
    with pytest.raises(ValueError, match="hâlâ"):
        windows.recycle()


@pytest.mark.parametrize(
    "source,available", [("auto", True), ("auto", False), ("youtube", True), ("spotify", False)]
)
def test_music(engine, monkeypatch, source, available):
    play = AsyncMock(return_value=available)
    browser = Mock(return_value=True)
    monkeypatch.setattr(windows, "_play_spotify", play)
    monkeypatch.setattr(windows.webbrowser, "open", browser)
    if source == "spotify":
        with pytest.raises(ValueError, match="Spotify"):
            run(windows.music(source))
        browser.assert_not_called()
        play.assert_awaited_once_with(True)
        return
    ident = engine.enqueue("YouTube'dan müzik aç" if source == "youtube" else "müzik aç")
    run(engine.execute(ident))
    assert engine.store.get(ident)["status"] == "done"
    if source == "youtube" or not available:
        browser.assert_called_once_with(windows.RADIO, new=2)
    else:
        browser.assert_not_called()
    if source == "youtube":
        play.assert_not_awaited()


@pytest.mark.skipif(sys.platform != "win32", reason="WinRT")
def test_spotify_session(monkeypatch):
    import winrt.windows.media.control as media

    session = Mock(source_app_user_model_id="SpotifyAB.SpotifyMusic_x!Spotify")
    session.try_play_async = AsyncMock(return_value=True)
    other = Mock(source_app_user_model_id="other.exe")
    manager = Mock()
    manager.get_sessions.return_value = [other, session]
    monkeypatch.setattr(
        media,
        "GlobalSystemMediaTransportControlsSessionManager",
        SimpleNamespace(request_async=AsyncMock(return_value=manager)),
    )
    assert run(windows._play_spotify(False))
    other.try_play_async.assert_not_called()
    session.try_play_async.assert_awaited_once_with()
