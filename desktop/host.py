"""Loopback service scoped to the native WebView2 window."""

import asyncio
import os
import secrets
import socket
import sys
import threading
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parent))
from jarvis.api import create_app
from jarvis.config import Settings


class Session:
    def __init__(self, app, secret):
        self.app = app
        self.expected = ("jarvis_session=" + secret).encode("ascii")

    async def __call__(self, scope, receive, send):
        if scope["type"] in ("http", "websocket"):
            cookies = dict(scope["headers"]).get(b"cookie", b"").split(b"; ")
            if not any(secrets.compare_digest(c, self.expected) for c in cookies):
                if scope["type"] == "websocket":
                    await send({"type": "websocket.close", "code": 1008})
                else:
                    await send({"type": "http.response.start", "status": 403, "headers": []})
                    await send({"type": "http.response.body", "body": b"Forbidden"})
                return
        await self.app(scope, receive, send)


async def run():
    home = Path(os.environ.pop("JARVIS_PROFILE"))
    secret = secrets.token_hex(32)
    config = Settings(home=home / "data")
    server = uvicorn.Server(
        uvicorn.Config(
            Session(create_app(config), secret),
            access_log=False,
            proxy_headers=False,
            timeout_graceful_shutdown=4,
            log_level="warning",
        )
    )

    def exit_on_close():
        sys.stdin.readline()
        server.should_exit = True

    threading.Thread(target=exit_on_close, daemon=True).start()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        sock.bind(("127.0.0.1", 0 if os.environ.get("JARVIS_SMOKE") == "1" else 18765))
        task = asyncio.create_task(server.serve(sockets=[sock]))
        while not server.started and not task.done():
            await asyncio.sleep(0.03)
        if server.started:
            print(str(sock.getsockname()[1]) + " " + secret, flush=True)
        await task


if __name__ == "__main__":
    asyncio.run(run())
