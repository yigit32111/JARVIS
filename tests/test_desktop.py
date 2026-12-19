import asyncio
from unittest.mock import AsyncMock

from desktop.host import Session


def test_desktop_is_private():
    delegate = AsyncMock()
    send = AsyncMock()
    session = Session(delegate, "example-token")
    for kind in ["websocket", "http"]:
        asyncio.run(session({"type": kind, "headers": []}, AsyncMock(), send))
    delegate.assert_not_awaited()
    assert send.await_args_list[0].args[0]["code"] == 1008
    assert send.await_args_list[1].args[0]["status"] == 403
    scope = {"type": "http", "headers": [(b"cookie", b"other=x; jarvis_session=example-token")]}
    asyncio.run(session(scope, AsyncMock(), send))
    delegate.assert_awaited_once()
