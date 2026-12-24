import asyncio
import time

import httpx

from .folders import Ambiguous, Missing
from .models import free
from .planner import plan
from .router_http import connection_error
from .screens import Screens
from .store import ACTIVE
from .tools import APPROVAL, EXTERNAL, allowed, materialize


class Engine:
    """One durable queue, one worker. Never replay an ambiguous side effect."""

    def __init__(self, store, tools):
        self.store, self.tools = store, tools
        self.task = None
        self.current = None
        self.recycle_grants = {}
        self.screens = Screens()
        self.previews = {}
        for job in store.jobs("status='running'", limit=-1):
            if job["inflight"]:
                job["error"] = "İşlem yarıda kesildi. Sonucu denetleyin, otomatik tekrarlanmadı."
                store.save(job, "failed")
            else:
                store.save(job, "queued", "recovered")

    def enqueue(self, text, due=0, repeat=0, conversation=None):
        if self.store.stopped:
            raise ValueError("Acil durdurma etkin.")
        if len(self.store.jobs("status IN (?,?,?,?)", ACTIVE, 100)) >= 100:
            raise ValueError("Kuyruk dolu.")
        return self.store.create(text, due, repeat, conversation)

    def control(self, ident, action, token=None):
        job = self.store.get(ident)
        state = job["status"]
        if action == "cancel" and state in ACTIVE:
            new = "cancelled"
        elif (
            action == "pause" and state in ("running", "queued", "approval") and not job["inflight"]
        ):
            new = "paused"
        elif action == "resume" and state == "paused" and not self.store.stopped:
            new = "queued"
        elif action == "approve" and state == "approval" and not self.store.stopped:
            new = "queued"
            job["ticket"] = materialize(job)
            if job["ticket"]["tool"] == "vision":
                self.screens.validate(ident, token)
                self.previews[ident] = token
            if job["ticket"]["tool"] == "recycle":
                self.recycle_grants[ident] = time.monotonic() + 60
        else:
            raise ValueError("Görev bu işleme uygun değil.")
        if new != "queued":
            job.pop("ticket", None)
            self.recycle_grants.pop(ident, None)
            self.previews.pop(ident, None)
            self.screens.frames.pop(ident, None)
        if self.task and self.current == ident:
            self.task.cancel()
        self.store.save(job, new, action)

    def stop(self):
        self.store.stop(True)
        for job in self.store.jobs("status IN ('queued','running','approval')", limit=-1):
            self.control(job["id"], "cancel" if job["inflight"] else "pause")

    async def loop(self):
        while True:
            if not self.store.stopped:
                row = self.store.db.execute(
                    "SELECT id FROM jobs WHERE status='queued' AND due<=? ORDER BY due,id LIMIT 1",
                    (time.time(),),
                ).fetchone()
                if row:
                    self.current = row[0]
                    self.task = asyncio.create_task(self.execute(self.current))
                    try:
                        await self.task
                    except asyncio.CancelledError:
                        if asyncio.current_task().cancelling():
                            raise
                    finally:
                        self.task = self.current = None
                    continue
            await asyncio.sleep(0.045)

    async def execute(self, ident):
        job = self.store.get(ident)
        if job["status"] != "queued" or self.store.stopped:
            return
        cfg = self.tools.cfg
        self.store.save(job, "running")
        tool = "plan"
        try:
            if not job["plan"]:
                job["plan"] = plan(job["text"])
                for step in job["plan"]:
                    allowed(cfg, step["tool"])
                    if step["tool"] in ("agent", "cloud", "vision", "generate"):
                        step["model"] = self.tools.router.select(step["tool"])
                self.store.save(job, "running", "planned")
            while len(job["outputs"]) < len(job["plan"]):
                step = materialize(job)
                tool = step["tool"]
                allowed(cfg, tool)
                if "model" in step and not self.tools.router.key:
                    raise ValueError("Ayarlar bölümünden OpenRouter API anahtarı ekleyin.")
                paid = "model" in step and not free(step["model"])
                chat = tool in ("agent", "cloud") and not job.get("scheduled", True)
                sensitive = (
                    tool in APPROVAL
                    or (tool in EXTERNAL and not job["text"].startswith("/"))
                    or (paid and not chat)
                )
                if sensitive and (
                    job.pop("ticket", None) != step
                    or (tool == "vision" and ident not in self.previews)
                    or (tool == "recycle" and time.monotonic() >= self.recycle_grants.pop(ident, 0))
                ):
                    self.store.save(job, "approval", tool + ".approval")
                    return
                job["inflight"] = (
                    sensitive or paid or tool in ("memory", "settings", "music", "app", "folder")
                )
                self.store.save(job, "running", tool + ".start")
                if tool == "vision":
                    step["frame"] = self.screens.take(ident, self.previews.pop(ident))
                if tool == "overview":
                    step["ident"] = ident
                if tool in ("agent", "cloud"):
                    step["voice"] = bool(job.get("conversation"))
                    step["context"] = self.tools.router.context(job.get("conversation"))
                try:
                    output = await self.tools.run(step, job["outputs"])
                except Missing:
                    # Resolve uncommon phrasing once. Never send an explicit path or directory listing.
                    if (
                        tool != "folder"
                        or len(job["plan"]) != 1
                        or not self.tools.router.key
                        or "cloud" not in cfg.enabled
                        or any(c in job["text"] for c in "/\\:")
                    ):
                        raise
                    job["plan"] = [
                        {
                            "tool": "agent",
                            "model": self.tools.router.select("agent"),
                            "arg": job["text"],
                        }
                    ]
                    job["inflight"] = False
                    self.store.save(job, "running", "folder.replan")
                    continue
                if isinstance(output, list):
                    for item in output:
                        allowed(cfg, item["tool"])
                        if item["tool"] == "vision":
                            item["model"] = self.tools.router.select("vision")
                    job["plan"].extend(output)
                    output = "Plan · " + " → ".join(item["tool"] for item in output)
                job["outputs"].append(output)
                job.update(attempt=0, error="", inflight=False)
                self.store.save(job, "running", tool + ".ok")
            self.store.db.execute("BEGIN IMMEDIATE")
            try:
                self.store.save(job, "done")
                if job["repeat"]:
                    self.store.create(job["text"], time.time() + job["repeat"], job["repeat"])
                self.store.db.execute("COMMIT")
            except Exception:
                self.store.db.execute("ROLLBACK")
                raise
        except Exception as exc:
            transient = isinstance(exc, (httpx.TransportError, TimeoutError))
            if transient and not job["inflight"] and job["attempt"] < 1:
                job.update(attempt=1, due=time.time() + 2)
                self.store.save(job, "queued", tool + ".retry")
                return
            if isinstance(exc, Ambiguous):
                job["folders"] = exc.paths
                error = str(exc)
            elif type(exc) in (ValueError, Missing) and tool not in ("mcp", "mail"):
                error = str(exc)[:240]
            elif transient and tool in ("agent", "cloud", "generate", "vision"):
                error = connection_error(exc)
            else:
                error = f"{tool}: {type(exc).__name__}. Yapılandırmayı ve bağlantıyı kontrol edin."
            job["error"] = error
            self.store.save(job, "failed", tool + ".error")
