import asyncio
from datetime import datetime

from . import connectors, desktop, folders, models, overview, windows
from .store import check_text

APPROVAL = {"browser", "python", "write", "terminal", "vision", "mcp", "mail", "recycle"}
EXTERNAL = {"news", "github"}
ALIASES = {"generate": "cloud", "agent": "cloud"}


def allowed(cfg, name):
    if ALIASES.get(name, name) not in cfg.enabled:
        raise ValueError("Araç izni kapalı: " + name)


def materialize(job):
    current = job["plan"][len(job["outputs"])].copy()
    if current["tool"] == "write" and current["arg"].endswith(" | $OUTPUT") and job["outputs"]:
        current["arg"] = current["arg"][:-7] + job["outputs"][-1]
    return current


class Tools:
    def __init__(self, cfg, memory, metrics):
        self.cfg, self.memory, self.metrics = cfg, memory, metrics
        self.local = overview.LocalResults()
        self.router = models.Router(cfg, memory.store)

    async def run(self, step, outputs):
        cfg = self.cfg
        tool, arg = step["tool"], step["arg"]
        allowed(cfg, tool)
        folder = cfg.workspace
        match tool:
            case "overview":
                result, details = await overview.inspect(arg)
                self.local.put(step["ident"], details)
            case "system":
                result = self.metrics.report()
            case "clock":
                result = datetime.now().astimezone().strftime("%d.%m.%Y %H:%M:%S %Z")
            case "files":
                result = desktop.files(folder, arg)
            case "read":
                result = desktop.read(folder, arg)
            case "write":
                result = desktop.write(folder, arg)
            case "app":
                result = desktop.launch(arg)
            case "folder":
                target = await asyncio.to_thread(folders.resolve, arg)
                result = folders.open_directory(target)
            case "settings":
                result = windows.settings(arg)
            case "recycle":
                result = await asyncio.to_thread(windows.recycle)
            case "music":
                result = await windows.music(arg)
            case "browser":
                result = desktop.browse(arg)
            case "terminal":
                result = await desktop.terminal(folder, arg)
            case "python":
                result = await desktop.sandbox(arg)
            case "memory":
                await self.memory.save(arg)
                result = "Hafızaya kaydedildi."
            case "recall":
                result = (
                    "\n".join(r["text"] for r in (await self.memory.find(arg))[:10])
                    or "Kayıt bulunamadı."
                )
            case "news":
                result = await connectors.news(arg)
            case "github":
                result = await connectors.github(arg)
            case "mail":
                result = await connectors.mail()
            case "mcp":
                result = await connectors.mcp(cfg, arg)
            case "report":
                result = (
                    "JARVIS · "
                    + datetime.now().strftime("%d.%m.%Y %H:%M")
                    + "\n"
                    + "\n".join(outputs)
                )
            case "cloud":
                result = await self.router.chat(step["model"], arg, context=step.get("context", ""))
            case "agent":
                proposal = await self.router.chat(
                    step["model"],
                    arg,
                    planning=True,
                    context=step.get("context", ""),
                    voice=step.get("voice", False),
                )
                if proposal.steps:
                    return [s.model_dump() for s in proposal.steps]
                result = proposal.answer
            case "vision":
                result = await self.router.chat(
                    step["model"], arg or "Ekranı açıkla", image=step["frame"]
                )
            case "generate":
                result = await self.router.chat(
                    step["model"], "Return only source code without Markdown for: " + arg
                )
                if result.startswith(chr(96) * 3):
                    result = result.partition("\n")[2].removesuffix(chr(96) * 3).strip()
            case "reminder":
                result = "Hatırlatıcı · " + arg
            case _:
                raise ValueError("Bilinmeyen araç.")
        return check_text(result)[:6000]
