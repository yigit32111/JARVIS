import asyncio
import base64
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import webbrowser
from pathlib import Path
from urllib.parse import quote

from .metrics import process
from .store import check_text


def file_at(folder, name):
    # Flat namespace. Do not accept device names, ADS or links on Windows.
    if not re.fullmatch(
        r"[\w][\w .-]{0,90}\.(?:txt|md|py|json|csv|ts|tsx|css|html|js)", name, re.I
    ) or re.match(r"^(?:con|nul|aux|prn|com\d|lpt\d)(?:\.| )", name, re.I):
        raise ValueError("Yalnızca çalışma alanında basit metin dosyası adları kullanılabilir.")
    target = folder / name
    if (
        folder.is_symlink()
        or folder.is_junction()
        or target.is_symlink()
        or target.is_junction()
        or (target.exists() and (not target.is_file() or target.stat().st_nlink != 1))
    ):
        raise ValueError("Bağlantılara erişim engellendi.")
    return target


def files(folder, query):
    names = []
    for file in folder.iterdir():
        if query.casefold() in file.name.casefold():
            try:
                file_at(folder, file.name)
            except ValueError:
                continue
            names.append(file.name)
    return "\n".join(sorted(names)[:100]) or "Eşleşen dosya yok."


def read(folder, name):
    path = file_at(folder, name)
    if not path.exists() or path.stat().st_size > 24000:
        raise ValueError("Dosya yok veya 24 KB sınırı aşıldı.")
    return check_text(path.read_text(encoding="utf-8"))


def write(folder, arg):
    name, sep, data = arg.partition("|")
    path = file_at(folder, name.strip())
    if not sep:
        raise ValueError("/yaz dosya.txt | içerik")
    data = check_text(data)
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as f:
        f.write(data.encode())
    tmp = Path(f.name)
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)
    if read(folder, path.name) != data.replace("\r\n", "\n"):
        raise ValueError("Dosya doğrulanamadı.")
    return f"{path.name} kaydedildi ve doğrulandı."


def launch(name):
    directory = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
    apps = {
        "notepad": "notepad.exe",
        "not defteri": "notepad.exe",
        "hesap makinesi": "calc.exe",
        "calculator": "calc.exe",
        "paint": "mspaint.exe",
    }
    if sys.platform != "win32" or name.lower() not in apps:
        raise ValueError("Desteklenen Windows uygulamaları: Not Defteri, Hesap Makinesi, Paint.")
    subprocess.Popen([str(directory / apps[name.lower()])], shell=False)
    return name + " için açılış isteği gönderildi."


def browse(arg):
    site, _, query = arg.partition(" ")
    pages = {
        "google": "https://www.google.com/search?q=",
        "youtube": "https://www.youtube.com/results?search_query=",
        "spotify": "https://open.spotify.com/search/",
        "github": "https://github.com/search?q=",
    }
    if site not in pages:
        raise ValueError("İzinli siteler: " + ", ".join(pages))
    if not webbrowser.open(pages[site] + quote(query, safe="")):
        raise ValueError("Tarayıcı açılamadı.")
    return site + " tarayıcıya iletildi."


async def terminal(folder, arg):
    commands = {
        "python --version": [sys.executable, "-I", "--version"],
        "git --version": ["git", "--version"],
        "git status": [
            "git",
            "--no-optional-locks",
            "-c",
            "core.fsmonitor=false",
            "status",
            "--short",
            "--branch",
        ],
    }
    if arg not in commands:
        raise ValueError("Terminal komutuna izin verilmedi.")
    return await process(*commands[arg], cwd=folder)


async def sandbox(code):
    exe = shutil.which("docker")
    if not exe:
        raise ValueError("Docker CLI bulunamadı.")
    # A bounded output pipe and a second, in-container timeout survive host cancellation.
    runner = """import subprocess,sys
with subprocess.Popen([sys.executable,'-I','-B','-c',sys.stdin.read()],stdout=subprocess.PIPE,stderr=subprocess.STDOUT) as child:
    out=child.stdout.read(6001)
    if len(out)>6000: child.kill()
    print(out[:6000].decode(errors='replace'))
    sys.exit(child.wait())
"""
    return (
        await process(
            exe,
            "run",
            "--pull=never",
            "--rm",
            "-i",
            "--network=none",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--memory=128m",
            "--cpus=0.5",
            "--pids-limit=24",
            "--user=65534:65534",
            "python:3.12-slim",
            "timeout",
            "6",
            "python",
            "-I",
            "-B",
            "-c",
            runner,
            stdin=code.encode(),
            timeout=12,
        )
        or "Çıkış kodu 0."
    )


async def screenshot():
    def capture():
        try:
            from PIL import ImageGrab
        except ImportError:
            raise ValueError("Ekran analizi için Pillow gerekli.") from None
        img = ImageGrab.grab()
        img.thumbnail((1280, 800))
        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="JPEG", quality=80)
        return base64.b64encode(buf.getvalue()).decode()

    return await asyncio.to_thread(capture)
