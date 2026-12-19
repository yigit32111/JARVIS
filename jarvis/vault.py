"""Protect the vault key with the current Windows user's DPAPI credentials."""

import ctypes
import os

from cryptography.fernet import Fernet

from .config import env


class Blob(ctypes.Structure):
    _fields_ = [("length", ctypes.c_uint32), ("pointer", ctypes.c_void_p)]


def windows(data, *, encrypt):
    buffer = ctypes.create_string_buffer(data)
    source = Blob(len(data), ctypes.addressof(buffer))
    target = Blob()
    library = ctypes.WinDLL("crypt32", use_last_error=True)
    call = library.CryptProtectData if encrypt else library.CryptUnprotectData
    if not call(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(target)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(target.pointer, target.length)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(target.pointer))


def cipher(home):
    if key := env("VAULT_KEY"):
        return Fernet(key)
    protect = os.name == "nt"
    path = home / ("vault.dpapi" if protect else "vault.key")
    if not path.exists():
        if (home / "jarvis.db").exists():
            raise ValueError("Kasa anahtarı yok. Yedeği geri yükleyin.")
        key = Fernet.generate_key()
        data = windows(key, encrypt=True) if protect else key
        with path.open("xb") as out:
            out.write(data)
        path.chmod(0o600)
    data = path.read_bytes()
    return Fernet(windows(data, encrypt=False) if protect else data)
