"""Resolve user-named local directories without reading their files."""

import ctypes
import os
import re
import sys
import time
import unicodedata
from collections import deque
from pathlib import Path

from .windows import require_windows

KNOWN = {
    "Desktop": ("Desktop", "Masaüstü", "Masaüstüm"),
    "Personal": ("Documents", "Belgeler", "Belgelerim"),
    "{374DE290-123F-4565-9164-39C4925E467B}": (
        "Downloads",
        "İndirilenler",
        "İndirmeler",
        "Karşıdan Yüklemeler",
    ),
    "My Pictures": ("Pictures", "Resimler", "Fotoğraflar"),
    "My Music": ("Music", "Müzik", "Müzikler"),
    "My Video": ("Videos", "Videolar"),
}
SKIP = {
    "appdata",
    "node_modules",
    "__pycache__",
    "venv",
    "$recycle.bin",
    "system volume information",
}


def normal(name):
    value = unicodedata.normalize("NFKD", name.casefold().replace("ı", "i"))
    return " ".join("".join(c for c in value if not unicodedata.combining(c)).split())


def roots():
    locations = {"home": Path.home()}
    for key, names in KNOWN.items():
        path = Path.home() / names[0]
        if sys.platform == "win32":
            import winreg

            try:
                with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
                ) as reg:
                    path = Path(os.path.expandvars(winreg.QueryValueEx(reg, key)[0]))
            except OSError:
                pass
        for name in names:
            locations[normal(name)] = path
    return locations


def local(path):
    if not path.is_absolute() or ".." in path.parts:
        return False
    if os.name == "nt":
        if not re.fullmatch("[a-zA-Z]:", path.drive):
            return False
        if ctypes.windll.kernel32.GetDriveTypeW(str(path.anchor)) not in (2, 3):
            return False
    try:
        for part in [*reversed(path.parents), path]:
            if part.is_symlink() or part.is_junction():
                return False
        return path.is_dir()
    except OSError:
        return False


class Missing(ValueError):
    """No match for a natural-language folder name."""


class Ambiguous(ValueError):
    def __init__(self, paths):
        super().__init__("Birden fazla klasör buldum. Hangisini açayım?")
        self.paths = sorted(map(str, paths))[:8]


def unique(paths):
    paths = set(paths)
    if len(paths) > 1:
        raise Ambiguous(paths)
    return next(iter(paths), None)


def search(start, name):
    queue = deque((path, 0) for path in dict.fromkeys(start) if local(path))
    seen = set()
    matches = set()
    first_depth = None
    deadline = time.monotonic() + 3
    visited = 0
    while queue:
        parent, depth = queue.popleft()
        if first_depth is not None and depth > first_depth:
            break
        if parent in seen:
            continue
        seen.add(parent)
        try:
            with os.scandir(parent) as entries:
                for entry in entries:
                    visited += 1
                    if visited > 50000 or time.monotonic() > deadline or len(seen) > 3000:
                        raise ValueError(
                            "Arama sınırına ulaştım. Üst klasörü veya tam yolu belirt."
                        )
                    if entry.name.startswith(".") or entry.name.casefold() in SKIP:
                        continue
                    if (
                        not entry.is_dir(follow_symlinks=False)
                        or entry.is_junction()
                        or entry.is_symlink()
                    ):
                        continue
                    child = Path(entry.path)
                    if normal(entry.name) == name:
                        matches.add(child)
                        first_depth = depth
                    if depth < 6:
                        queue.append((child, depth + 1))
        except OSError:
            continue
    return unique(matches)


def resolve(target):
    raw = target.strip().strip('"“”').strip()
    if not raw:
        raise ValueError("Hangi klasörü açmamı istersin?")
    if (
        raw.startswith(("\\", "//"))
        or re.search(r'[\x00-\x1f<>"|?*]', raw)
        or ":" in re.sub(r"^[a-zA-Z]:[\\/]", "", raw)
        or any(s == ".." or s.endswith((" ", ".")) for s in re.split(r"[\\/]", raw))
    ):
        raise ValueError("Yerel bir klasör adı veya tam yolu gerekli.")
    path = Path(raw)
    if path.is_absolute():
        if local(path):
            return path
        raise ValueError("Bu yerel klasöre erişemedim.")
    parts = path.parts
    locations = roots()
    first = normal(parts[0])
    if first in locations:
        base = locations[first]
        if not local(base):
            raise ValueError("Bu klasöre erişemedim.")
        target_path = base.joinpath(*parts[1:])
        if local(target_path):
            return target_path
        start = [base]
    else:
        start = list(dict.fromkeys(locations.values()))
        match = unique(base / path for base in start if local(base / path))
        if match:
            return match
    if len(parts) == 1 or (first in locations and len(parts) == 2):
        match = search(start, normal(parts[-1]))
        if match:
            return match
    raise Missing("Klasörü bulamadım. Üst klasörü ya da tam yolu belirt.")


def open_directory(path):
    require_windows()
    if not local(path):
        raise ValueError("Klasöre erişilemedi.")
    os.startfile(str(path), "open")
    return f"{path.name or path.anchor} klasörünü açtım."
