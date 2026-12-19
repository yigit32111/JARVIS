import asyncio
import io
import re
import wave
from contextlib import asynccontextmanager
from typing import Literal

import httpx
from fastapi import FastAPI, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .audio import windows_speech
from .config import ROOT, Settings
from .engine import Engine
from .memory import Memory
from .metrics import Metrics
from .store import Store
from .tools import Tools, allowed, materialize


class Command(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    due: float = Field(default=0, ge=0, le=4102444800)
    repeat: int = Field(default=0, ge=0, le=31536000)


class Note(BaseModel):
    text: str = Field(min_length=1, max_length=1200)
    kind: Literal["note", "project", "preference"] = "note"
    id: int | None = None


class Preferences(BaseModel):
    key: str | None = Field(default=None, max_length=500)
    model: str = Field(pattern=r"^[a-zA-Z0-9._-]+/[a-zA-Z0-9.:_-]+$", max_length=120)
    context: bool = False


class LocalSpeech(BaseModel):
    text: str = Field(min_length=1, max_length=1200)
    lang: Literal["tr", "en"]


class Speech(BaseModel):
    text: str = Field(min_length=1, max_length=1200)
    voice: Literal["Kore", "Charon", "Puck", "Zephyr", "Leda", "Orus"] = "Charon"
    approved: Literal[True]


def safe_origin(headers, required=False):
    host = headers.get("host", "")
    origin = headers.get("origin")
    return bool(
        re.fullmatch(r"(localhost|127\.0\.0\.1)(:\d+)?", host)
        and ((not required and not origin) or origin in ("http://" + host, "https://" + host))
    )


def fail(message, code=400):
    return JSONResponse({"error": message}, status_code=code)


def create_app(cfg=None):
    cfg = cfg or Settings()

    @asynccontextmanager
    async def lifespan(app):
        nonlocal store, engine, metrics, router, memory
        store = Store(cfg)
        metrics = Metrics()
        memory = Memory(cfg, store)
        engine = Engine(store, Tools(cfg, memory, metrics))
        router = engine.tools.router

        async def sampler():
            while True:
                await metrics.refresh()
                await asyncio.sleep(2)

        workers = [asyncio.create_task(engine.loop()), asyncio.create_task(sampler())]
        app.state.workers = workers
        try:
            yield
        finally:
            for task in workers:
                task.cancel()
            await asyncio.gather(*workers, return_exceptions=True)
            store.db.close()

    store = engine = metrics = router = memory = None
    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def guard(request: Request, call_next):
        if not safe_origin(request.headers):
            return fail("Kaynak reddedildi.", 403)
        if request.url.path.startswith("/api/"):
            if request.headers.get("x-jarvis") != "1":
                return fail("İstemci reddedildi.", 403)
            if request.method != "GET" and not request.headers.get("content-length", "").isdigit():
                return fail("Uzunluk gerekli.", 411)
            if int(request.headers.get("content-length", 0)) > 1_100_000:
                return fail("İstek çok büyük.", 413)
        response = await call_next(request)
        response.headers.update(
            {
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; style-src 'self' 'unsafe-inline'; media-src 'self' blob:; connect-src 'self' ws://127.0.0.1:* ws://localhost:*",
            }
        )
        return response

    @app.exception_handler(ValueError)
    async def bad(request, exc):
        return fail(str(exc)[:200] if type(exc) is ValueError else "Geçersiz veri.")

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return fail("Alanları kontrol edin.", 422)

    @app.exception_handler(httpx.HTTPError)
    async def remote(request, exc):
        return fail("Sağlayıcıya bağlanılamadı.", 502)

    def state():
        jobs = store.snapshot()
        for job in jobs:
            job.pop("ticket", None)
            if job["status"] == "approval":
                job["pending"] = materialize(job)
        return dict(
            jobs=jobs,
            metrics=metrics.data,
            stopped=store.stopped,
            configured=bool(router.key),
            envKey=bool(cfg.key),
            model=router.model,
            context=store.setting("context", False),
            paid=router.count(),
            daily=cfg.daily,
            tools=sorted(cfg.enabled),
            healthy=all(not w.done() for w in app.state.workers),
        )

    @app.get("/api/state")
    async def snapshot():
        return state()

    @app.websocket("/ws")
    async def stream(ws: WebSocket):
        if not safe_origin(ws.headers, True):
            await ws.close(code=1008)
            return
        await ws.accept()
        try:
            previous = None
            while True:
                version = (store.db.total_changes, metrics.data["time"])
                if version != previous:
                    await ws.send_json(state())
                    previous = version
                try:
                    await asyncio.wait_for(ws.receive_text(), 0.35)
                except TimeoutError:
                    pass
        except WebSocketDisconnect:
            pass

    @app.post("/api/verify")
    async def verify():
        allowed(cfg, "cloud")
        return await router.verify()

    @app.post("/api/settings")
    async def settings(p: Preferences):
        if p.key is not None:
            if cfg.key:
                raise ValueError("Anahtar ortam değişkeninden yönetiliyor.")
            if p.key and not re.fullmatch(r"sk-or-[\w.-]{16,}", p.key):
                raise ValueError("OpenRouter anahtar biçimi geçersiz.")
            store.configure("api", p.key)
        store.configure("model", p.model)
        store.configure("context", p.context)
        return {"ok": True}

    @app.post("/api/jobs")
    async def enqueue(cmd: Command):
        if cmd.repeat and cmd.repeat < 60:
            raise ValueError("En kısa tekrar bir dakika.")
        return {"id": engine.enqueue(cmd.text, cmd.due, cmd.repeat)}

    @app.post("/api/jobs/{ident}/{action}")
    async def control(ident: int, action: str):
        engine.control(ident, action)
        return {"ok": True}

    @app.post("/api/power/{action}")
    async def stop(action: Literal["stop", "unlock"]):
        if action == "stop":
            engine.stop()
        else:
            store.stop(False)
        return {"ok": True}

    @app.get("/api/events")
    async def events():
        return store.events()

    @app.delete("/api/history")
    async def clear():
        store.forget_history()
        return {"ok": True}

    @app.get("/api/memory")
    async def memories(q: str = ""):
        allowed(cfg, "recall")
        return await memory.find(q)

    @app.post("/api/memory")
    async def remember(note: Note):
        allowed(cfg, "memory")
        return {"id": await memory.save(note.text, note.kind, note.id)}

    @app.delete("/api/memory/{ident}")
    async def forget(ident: int):
        store.forget(ident)
        return {"ok": True}

    @app.post("/api/semantic")
    async def semantic(p: Speech):
        for name in ("memory", "recall", "cloud"):
            allowed(cfg, name)
        return await memory.semantic(p.text, router)

    @app.post("/api/speech/windows")
    async def windows(p: LocalSpeech):
        allowed(cfg, "voice")
        if store.stopped:
            raise ValueError("Acil durdurma etkin.")
        try:
            data = await windows_speech(p.text, p.lang)
        except (RuntimeError, OSError):
            return fail("Windows ses motoruna erişilemedi.", 503)
        return Response(data, media_type="audio/wav")

    @app.post("/api/speech")
    async def speech(p: Speech):
        allowed(cfg, "voice")
        audio, mime = await router.speak(p.text, p.voice)
        return Response(audio, media_type=mime)

    @app.post("/api/transcribe")
    async def transcribe(request: Request, lang: Literal["tr", "en"], approved: Literal["yes"]):
        allowed(cfg, "voice")
        raw = await request.body()
        try:
            with wave.open(io.BytesIO(raw)) as audio:
                if (
                    audio.getnchannels() != 1
                    or audio.getsampwidth() != 2
                    or audio.getframerate() != 16000
                    or not 1600 <= audio.getnframes() <= 480000
                ):
                    raise ValueError("16 kHz mono WAV gerekli. En fazla 30 sn.")
                if len(audio.readframes(audio.getnframes())) != audio.getnframes() * 2:
                    raise ValueError("Eksik kayıt.")
        except (wave.Error, EOFError):
            return fail("Geçersiz WAV.")
        return {"text": await router.transcribe(raw, lang)}

    dist = ROOT / "frontend/dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True))
    return app


app = create_app()
