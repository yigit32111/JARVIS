"""JARVIS desktop IPC. No network listener, static server or browser entry point."""

import asyncio
import base64
import json
import os
import re
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from jarvis.api import create_app
from jarvis.config import Settings
from jarvis.streaming import sink

MAX_LINE = 1_600_000


async def dispatch(client, message):
    """Translate a WebView2 request into an in-memory ASGI call."""
    path = message.get("path", "")
    method = message.get("method")
    if method not in ("GET", "POST", "DELETE") or not re.fullmatch(
        r"[a-z]+(?:/[\w-]+)*(?:\?[a-zA-Z0-9&=._%-]+)?", path
    ):
        raise ValueError("Geçersiz masaüstü komutu.")
    body = message.get("data")
    if path.startswith("transcribe?"):
        payload = {
            "content": base64.b64decode(body, validate=True),
            "headers": {"content-type": "audio/wav"},
        }
    else:
        payload = {"json": body} if method != "GET" else {}
    result = await client.request(method, "/api/" + path, **payload)
    mime = result.headers.get("content-type", "")
    if result.is_success and mime.startswith("audio/"):
        return {"audio": base64.b64encode(result.content).decode("ascii"), "mime": mime}
    if not result.is_success:
        return {"error": result.json().get("error", "Geçersiz işlem.")}
    return {"data": result.json()}


async def serve(cfg):
    app = create_app(cfg)
    transport = httpx.ASGITransport(app=app, client=("desktop", 0))
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(
            transport=transport, base_url="http://desktop.invalid", trust_env=False
        ) as client,
    ):
        pending = set()
        writer = asyncio.Lock()

        async def send(reply):
            line = json.dumps(reply, ensure_ascii=True, separators=(",", ":")) + "\n"
            async with writer:
                await asyncio.to_thread(sys.stdout.write, line)
                await asyncio.to_thread(sys.stdout.flush)

        async def handle(message):
            async def chunk(data, rate):
                await send(
                    {
                        "id": message["id"],
                        "pcm": base64.b64encode(data).decode("ascii"),
                        "rate": rate,
                    }
                )

            if message.get("path") == "speech" and message.get("stream") is True:
                sink.set(chunk)
            try:
                reply = await dispatch(client, message)
            except Exception:
                # Never echo the input, credentials, or provider errors back into logs.
                reply = {"error": "Masaüstü işlemi tamamlanamadı."}
            reply["id"] = message["id"]
            await send(reply)

        print("JARVIS_READY", flush=True)
        try:
            while True:
                line = await asyncio.to_thread(sys.stdin.buffer.readline, MAX_LINE + 1)
                if not line or len(line) > MAX_LINE:
                    break
                try:
                    message = json.loads(line)
                except (ValueError, UnicodeDecodeError):
                    continue
                if not isinstance(message, dict) or not isinstance(message.get("id"), str):
                    continue
                if len(pending) >= 32:
                    await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
                task = asyncio.create_task(handle(message))
                pending.add(task)
                task.add_done_callback(pending.discard)
        finally:
            for task in pending:
                task.cancel()
            await asyncio.gather(*pending, return_exceptions=True)


if __name__ == "__main__":
    asyncio.run(serve(Settings(home=Path(os.environ.pop("JARVIS_PROFILE")) / "data")))
