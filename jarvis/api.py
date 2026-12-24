import asyncio
import io
import re
import wave
from contextlib import asynccontextmanager
from typing import Literal

import httpx
from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from . import desktop
from .audio import windows_speech
from .config import Settings
from .engine import Engine
from .memory import Memory
from .metrics import Metrics
from .router_http import connection_error, openrouter_client
from .store import Store
from .tools import Tools, allowed, materialize


class Command(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    due: float = Field(default=0, ge=0, le=4102444800)
    repeat: int = Field(default=0, ge=0, le=31536000)
    conversation: str | None = Field(default=None, pattern=r"^[a-f0-9-]{36}$")


class Note(BaseModel):
    text: str = Field(min_length=1, max_length=1200)
    kind: Literal["note", "project", "preference"] = "note"
    id: int | None = None


class Preferences(BaseModel):
    key: str | None = Field(default=None, max_length=500)
    model: str = Field(pattern=r"^[a-zA-Z0-9._-]+/[a-zA-Z0-9.:_-]+$", max_length=120)
    context: bool = False
    daily: int | None = Field(default=None, ge=0, le=10000)


class Approval(BaseModel):
    token: str | None = None


class LocalSpeech(BaseModel):
    text: str = Field(min_length=1, max_length=1200)
    lang: Literal["tr", "en"]


class Speech(BaseModel):
    text: str = Field(min_length=1, max_length=1200)
    voice: Literal["Kore", "Charon", "Puck", "Zephyr", "Leda", "Orus"] = "Charon"


class Semantic(BaseModel):
    text: str = Field(min_length=1, max_length=1200)
    approved: Literal[True]


def fail(message, code=400):
    return JSONResponse({"error": message}, status_code=code)


def create_app(cfg: Settings):

    @asynccontextmanager
    async def lifespan(app):
        nonlocal store, engine, metrics, router, memory
        store = Store(cfg)
        metrics = Metrics()
        memory = Memory(cfg, store)
        engine = Engine(store, Tools(cfg, memory, metrics))
        router = engine.tools.router
        router.pool = openrouter_client()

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
            await router.pool.aclose()
            store.db.close()

    store = engine = metrics = router = memory = None
    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def guard(request: Request, call_next):
        if not request.client or request.client.host != "desktop":
            return fail("Yalnızca masaüstü oturumu kabul edilir.", 403)
        if int(request.headers.get("content-length", 0)) > 1_100_000:
            return fail("İstek çok büyük.", 413)
        return await call_next(request)

    @app.exception_handler(ValueError)
    async def bad(request, exc):
        return fail(str(exc)[:200] if type(exc) is ValueError else "Geçersiz veri.")

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return fail("Alanları kontrol edin.", 422)

    @app.exception_handler(httpx.HTTPError)
    async def remote(request, exc):
        if isinstance(exc, httpx.TransportError):
            return fail(connection_error(exc), 502)
        return fail("Sağlayıcıya bağlanılamadı.", 502)

    def state():
        jobs = store.snapshot()
        for job in jobs:
            job.pop("ticket", None)
            local = engine.tools.local.get(job["id"])
            if local is not None:
                job["windows"] = local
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
            daily=router.daily,
            dailyLocked=cfg.daily_locked,
            tools=sorted(cfg.enabled),
            healthy=all(not w.done() for w in app.state.workers),
        )

    @app.get("/api/state")
    async def snapshot(since: str = ""):
        # Wait for telemetry or a database change without continually copying history.
        for _ in range(80):
            version = f"{store.db.total_changes}-{metrics.data['time']}"
            if version != since:
                break
            await asyncio.sleep(0.05)
        return {**state(), "revision": version}

    @app.post("/api/verify")
    async def verify():
        allowed(cfg, "cloud")
        return await router.verify()

    @app.post("/api/settings")
    async def settings(p: Preferences):
        if p.daily is not None and cfg.daily_locked:
            raise ValueError("Günlük sınır ortam değişkeninden yönetiliyor.")
        if p.key is not None:
            if cfg.key:
                raise ValueError("Anahtar ortam değişkeninden yönetiliyor.")
            if p.key and not re.fullmatch(r"sk-or-[\w.-]{16,}", p.key):
                raise ValueError("OpenRouter anahtar biçimi geçersiz.")
            store.configure("api", p.key)
        if p.daily is not None:
            store.configure("daily", p.daily)
        store.configure("model", p.model)
        store.configure("context", p.context)
        return {"ok": True}

    @app.post("/api/jobs")
    async def enqueue(cmd: Command):
        if cmd.repeat and cmd.repeat < 60:
            raise ValueError("En kısa tekrar bir dakika.")
        return {"id": engine.enqueue(cmd.text, cmd.due, cmd.repeat, cmd.conversation)}

    @app.post("/api/screen/{ident}")
    async def preview(ident: int):
        allowed(cfg, "vision")

        def pending():
            job = store.get(ident)
            if store.stopped or job["status"] != "approval" or materialize(job)["tool"] != "vision":
                raise ValueError("Ekran analizi isteği geçersiz.")

        pending()
        image = await desktop.screenshot()
        pending()
        return {"token": engine.screens.save(ident, image), "image": image}

    @app.post("/api/jobs/{ident}/{action}")
    async def control(ident: int, action: str, approval: Approval | None = None):
        engine.control(ident, action, approval.token if approval else None)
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
        engine.tools.local.items.clear()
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
    async def semantic(p: Semantic):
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
        result = await router.speak(p.text, p.voice)
        if result is None:
            return {"streamed": True}
        audio, mime = result
        return Response(audio, media_type=mime)

    @app.post("/api/transcribe")
    async def transcribe(
        request: Request,
        lang: Literal["tr", "en"],
        engine: Literal["default", "whisper", "accurate"] = "default",
    ):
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
        return {"text": await router.transcribe(raw, lang, engine)}

    return app
