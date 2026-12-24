"""One-use screen frames, bound to a pending task. Never serialized into a job."""

import asyncio
import secrets
import time


class Screens:
    def __init__(self):
        self.frames = {}

    def save(self, ident, image):
        token = secrets.token_urlsafe(24)
        if len(self.frames) >= 4:
            self.frames.pop(next(iter(self.frames)))
        self.frames[ident] = (token, image, time.monotonic() + 90)
        asyncio.get_running_loop().call_later(90, self.expire, ident, token)
        return token

    def expire(self, ident, token):
        if self.frames.get(ident, (None,))[0] == token:
            self.frames.pop(ident, None)

    def validate(self, ident, token):
        data = self.frames.get(ident)
        if not data or data[0] != token or data[2] <= time.monotonic():
            raise ValueError("Önizleme süresi doldu. Yeni bir görüntü al.")

    def take(self, ident, token):
        self.validate(ident, token)
        return self.frames.pop(ident)[1]
