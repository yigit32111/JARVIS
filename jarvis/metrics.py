import asyncio
import contextlib
import shutil
import subprocess
import time

import psutil


async def process(*args, timeout=5, cwd=None, stdin=None, limit=6000):
    proc = await asyncio.create_subprocess_exec(
        *args,
        cwd=cwd,
        stdin=asyncio.subprocess.PIPE if stdin else asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    try:
        output = await asyncio.wait_for(proc.communicate(stdin), timeout)
    finally:
        if proc.returncode is None:
            with contextlib.suppress(ProcessLookupError):
                proc.kill()
            await proc.wait()
    if proc.returncode:
        raise ValueError("İşlem başarısız. Çıkış kodu " + str(proc.returncode))
    return output[0].decode("utf-8-sig", errors="replace").strip()[:limit]


class Metrics:
    def __init__(self):
        self.data = {}
        self.sample()

    def sample(self):
        ram = psutil.virtual_memory()
        battery = psutil.sensors_battery()
        self.data.update(
            disk=psutil.disk_usage(".").percent, battery=round(battery.percent) if battery else None
        )
        self.data.update(
            cpu=psutil.cpu_percent(),
            ram=ram.percent,
            ramGB=round(ram.total / 2**30, 1),
            gpu=self.data.get("gpu"),
            uptime=int(time.time() - psutil.boot_time()),
            time=time.time(),
        )

    async def refresh(self):
        self.sample()
        exe = shutil.which("nvidia-smi")
        if exe:
            try:
                result = await process(
                    exe,
                    "--query-gpu=utilization.gpu,name",
                    "--format=csv,noheader,nounits",
                    timeout=2,
                )
                value, name = result.splitlines()[0].split(",", 1)
                self.data.update(gpu=int(value), gpuName=name.strip())
            except (ValueError, OSError, TimeoutError, IndexError):
                self.data["gpu"] = None

    def report(self):
        d = self.data
        gpu = "ölçülemiyor" if d["gpu"] is None else f"%{d['gpu']}"
        power = f" · Pil %{d['battery']}" if d["battery"] is not None else ""
        return f"CPU %{d['cpu']} · RAM %{d['ram']} / {d['ramGB']} GB · GPU {gpu} · Disk %{d['disk']}{power} · Çalışma süresi {d['uptime'] // 60} dk"
