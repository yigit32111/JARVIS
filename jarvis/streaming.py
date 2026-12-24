"""Stream a single paid PCM request directly to the originating desktop request."""

import re
from contextvars import ContextVar

sink = ContextVar("desktop_speech", default=None)


async def stream_pcm(response, emit):
    mime = response.headers.get("content-type", "").lower()
    if mime.split(";")[0].strip() not in ("audio/pcm", "audio/x-pcm"):
        return False
    params = dict(re.findall(r'\b(rate|channels)\s*=\s*"?(\d+)', mime))
    rate = int(params.get("rate", 24000))
    if not 8000 <= rate <= 96000 or params.get("channels", "1") != "1":
        return False
    carry = b""
    total = 0
    async for part in response.aiter_bytes(4096):
        data = carry + part
        if not total and data.startswith((b"RIFF", b"ID3")):
            raise ValueError("Sağlayıcı PCM yerine farklı bir biçim döndürdü.")
        cut = len(data) & ~1
        carry = data[cut:]
        if cut:
            await emit(data[:cut], rate)
            total += cut
    if carry or total < 16:
        raise ValueError("Eksik ses akışı.")
    return True
