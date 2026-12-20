"""Fixed Windows actions. No command line or URI is accepted from a model."""

import asyncio
import ctypes
import os
import sys
import webbrowser

PAGES = {
    "": "",
    "ses": "sound",
    "ekran": "display",
    "bluetooth": "bluetooth",
    "wi-fi": "network-wifi",
}
RADIO = "https://www.youtube.com/watch?v=jfKfPfyJRdk&autoplay=1"


def require_windows():
    if sys.platform != "win32":
        raise ValueError("Bu işlem Windows gerektirir.")


def settings(page):
    require_windows()
    if page not in PAGES:
        raise ValueError("Bilinmeyen ayarlar sayfası.")
    os.startfile("ms-settings:" + PAGES[page])
    return "Windows Ayarları için açılış isteği gönderildi."


class BinInfo(ctypes.Structure):
    _fields_ = [("length", ctypes.c_uint32), ("size", ctypes.c_int64), ("items", ctypes.c_int64)]


def bin_count():
    query = ctypes.WinDLL("shell32").SHQueryRecycleBinW
    query.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(BinInfo)]
    query.restype = ctypes.c_int32
    info = BinInfo(ctypes.sizeof(BinInfo))
    if query(None, ctypes.byref(info)) != 0 or info.items < 0:
        raise ValueError("Geri Dönüşüm Kutusu denetlenemedi.")
    return info.items


def _empty():
    empty = ctypes.WinDLL("shell32").SHEmptyRecycleBinW
    empty.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint32]
    empty.restype = ctypes.c_int32
    # Only invoked after a one-use, interactive approval in the desktop panel.
    if empty(None, None, 0x1 | 0x2 | 0x4) != 0:
        raise ValueError("Windows kutuyu tamamen boşaltamadı. İçeriği kontrol et.")


def recycle():
    require_windows()
    if not bin_count():
        return "Geri Dönüşüm Kutusu zaten boş."
    _empty()
    if bin_count():
        raise ValueError("Geri Dönüşüm Kutusu'nda hâlâ öğeler var.")
    return "Geri Dönüşüm Kutusu boşaltıldı ve kontrol edildi."


async def _play_spotify(launch):
    from winrt.windows.media.control import (
        GlobalSystemMediaTransportControlsSessionManager as Manager,
    )
    from winrt.windows.media.control import (
        GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status,
    )

    manager = await Manager.request_async()
    for attempt in range(13 if launch else 1):
        for session in manager.get_sessions():
            name = session.source_app_user_model_id.lower()
            if name != "spotify.exe" and not name.startswith("spotifyab.spotifymusic_"):
                continue
            if session.get_playback_info().playback_status == Status.PLAYING:
                return True
            if await session.try_play_async():
                return True
            return False
        if not launch:
            return False
        if attempt == 0:
            os.startfile("spotify:")
        await asyncio.sleep(0.4)
    return False


async def music(source):
    require_windows()
    if source not in ("auto", "youtube", "spotify"):
        raise ValueError("Müzik kaynağı desteklenmiyor.")
    if source != "youtube":
        explicit = source == "spotify"
        try:
            if await asyncio.wait_for(_play_spotify(explicit), timeout=8):
                return "Spotify oynatma isteğini kabul etti."
        except (OSError, ImportError, RuntimeError):
            pass
        if explicit:
            raise ValueError(
                "Spotify oynatmayı başlatamadı. Spotify'da bir parça seç veya “YouTube'dan müzik aç” de."
            )
    if not webbrowser.open(RADIO, new=2):
        raise ValueError("YouTube açılamadı. Varsayılan tarayıcıyı kontrol et.")
    return "YouTube’da lo-fi yayınına yönlendirdim. Otomatik oynatma kapalıysa Oynat’a bas."
