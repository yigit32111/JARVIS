"""On-demand local desktop overview. Persist only counts, never raw window data."""

import json
import time
from pathlib import Path

from .metrics import process
from .store import SECRET

NAMES = {
    "msedge": "Edge",
    "chrome": "Chrome",
    "firefox": "Firefox",
    "explorer": "Dosya Gezgini",
    "brave": "Brave",
}


def clean(text):
    text = " ".join(str(text).split())[:140]
    return "[Gizlendi]" if SECRET.search(text) else text


def describe(rows, tabs_only=False):
    details = []
    background = []
    if isinstance(rows, dict):
        if not tabs_only:
            background = [clean(name) for name in rows["background"][:60]]
        rows = rows["windows"]
    apps = set()
    count = 0
    incomplete = False
    for row in rows:
        if tabs_only and not row["browser"]:
            continue
        name = clean(row["name"])
        name = NAMES.get(name.lower(), name)
        apps.add(name)
        titles = [clean(t) for t in row["tabs"]]
        count += len(titles)
        partial = row["browser"] and (not titles or row["partial"])
        incomplete |= partial
        details.append(
            dict(
                app=name,
                minimized=row["minimized"],
                focused=row["focused"],
                tabs=titles,
                partial=partial,
            )
        )
    if not details and not background:
        return (
            "Görünür tarayıcı penceresi bulamadım."
            if tabs_only
            else "Başka açık pencere bulamadım."
        ), []
    summary = f"{len(apps)} uygulamada {len(details)} pencere açık."
    if tabs_only or count or incomplete:
        summary += f" {count} sekme başlığı okunabildi."
    if incomplete:
        summary += " Bazı sekmelere erişilemedi."
    if background:
        summary += f" Ayrıca {len(background)} arka plan işlem grubu görünüyor."
        details.append(
            dict(
                app="Arka plan işlemleri",
                background=True,
                tabs=background,
                partial=False,
                minimized=False,
                focused=False,
            )
        )
    return summary, details


async def inspect(target):
    helper = Path(__file__).resolve().parent.parent / "JarvisInspector.exe"
    if not helper.is_file():
        raise ValueError("Pencere okuyucusu bulunamadı. Windows kurulumunu güncelle.")
    try:
        result = await process(str(helper), timeout=6, limit=256000)
        return describe(json.loads(result), target == "tabs")
    except (OSError, TimeoutError, json.JSONDecodeError):
        raise ValueError("Pencereler okunamadı. Tarayıcıyı görünür yapıp tekrar dene.") from None


class LocalResults:
    def __init__(self):
        self.items = {}

    def put(self, ident, data):
        self.items[ident] = (time.monotonic() + 180, data)
        while len(self.items) > 5:
            del self.items[next(iter(self.items))]

    def get(self, ident):
        for key, (expiry, _) in list(self.items.items()):
            if expiry <= time.monotonic():
                self.items.pop(key)
        return self.items.get(ident, (0, None))[1]
