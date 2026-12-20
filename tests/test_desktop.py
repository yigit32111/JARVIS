import asyncio
import base64
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi.testclient import TestClient

from desktop.host import dispatch
from jarvis.api import create_app
from jarvis.config import Settings


def test_no_network_entry(tmp_path):
    with TestClient(create_app(Settings(home=tmp_path, key=""))) as client:
        assert client.get("/api/state", headers={"X-Jarvis": "1"}).status_code == 403
        assert client.get("/").status_code == 403


@pytest.mark.parametrize(
    "path", ["http://example.com", "../settings", "jobs\n", "/", "file://secret", "..\\test"]
)
def test_reject_invalid_path(path):
    client = AsyncMock()
    with pytest.raises(ValueError):
        asyncio.run(dispatch(client, {"method": "GET", "path": path}))
    client.request.assert_not_called()


def test_audio_pipe():
    raw = b"RIFF test"
    client = AsyncMock()
    client.request.return_value = httpx.Response(
        200, headers={"content-type": "audio/wav"}, content=raw
    )
    result = asyncio.run(
        dispatch(
            client,
            {"method": "POST", "path": "speech/windows", "data": {"text": "test", "lang": "tr"}},
        )
    )
    assert base64.b64decode(result["audio"]) == raw
    assert result["mime"] == "audio/wav"
