import math
import re

from .store import check_text


def cosine(a, b):
    if not a or len(a) != len(b):
        return 0
    return sum(x * y for x, y in zip(a, b, strict=True)) / (math.hypot(*a) * math.hypot(*b) or 1)


def terms(text):
    return set(re.findall(r"\w+", text.casefold().replace("i̇", "i")))


class Memory:
    def __init__(self, cfg, store):
        self.cfg, self.store = cfg, store

    async def save(self, text, kind="note", ident=None):
        return self.store.remember(check_text(text), kind, [], "", ident)

    async def semantic(self, query, router):
        entries = self.store.memories()[:32]
        missing = [r for r in entries if not r["vector"] or r["model"] != self.cfg.embedding]
        if not entries:
            return []
        vec, *vectors = await router.vectors([check_text(query)] + [r["text"] for r in missing])
        current = {r["id"]: r for r in self.store.memories()}
        for r, v in zip(missing, vectors, strict=True):
            if current.get(r["id"]) == r:
                r.update(vector=v, model=self.cfg.embedding)
                self.store.remember(r["text"], r["kind"], v, self.cfg.embedding, r["id"])
        return [
            r["text"]
            for r in sorted(entries, key=lambda r: cosine(vec, r["vector"]), reverse=True)[:5]
            if r["id"] in current
        ]

    async def find(self, query="", context=False):
        entries = self.store.memories()

        def score(row):
            words = terms(query) & terms(row["text"])
            lexical = len(words) / max(1, len(terms(query)))
            return max(lexical, 0.22 if context and row["kind"] == "preference" else 0)

        if query:
            entries = sorted((r for r in entries if score(r) >= 0.2), key=score, reverse=True)
        return [
            dict(id=r["id"], kind=r["kind"], text=r["text"], indexed=bool(r["vector"]))
            for r in entries
        ]
