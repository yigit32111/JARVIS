import json
import re
import sqlite3
import time

from cryptography.fernet import Fernet

from .config import env

ACTIVE = ("queued", "running", "approval", "paused")
SECRET = re.compile(
    r"(?i)(?:sk-[a-z0-9_-]{12,}|gh[pousr]_[a-z0-9_]{10,}|-----BEGIN .*PRIVATE KEY|(?:password|parola|şifre|api[_ -]?key|token|secret)\s*[:=]\s*\S+)"
)


def check_text(value):
    if not value.strip() or SECRET.search(value):
        raise ValueError("Boş metin veya olası gizli bilgi kaydedilemez.")
    return value.strip()


class Store:
    """Single event-loop writer. Only scheduling metadata is indexed in clear."""

    def __init__(self, cfg):
        cfg.workspace.mkdir(exist_ok=True, parents=True)
        path = cfg.home / "vault.key"
        key = env("VAULT_KEY")
        if not key:
            if not path.exists():
                with path.open("xb") as out:
                    out.write(Fernet.generate_key())
                path.chmod(0o600)
            key = path.read_bytes()
        self.box = Fernet(key)
        self.db = sqlite3.connect(cfg.home / "jarvis.db", isolation_level=None)
        self.db.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY, status TEXT, due REAL, body BLOB);
        CREATE INDEX IF NOT EXISTS ready ON jobs(status,due);
        CREATE TABLE IF NOT EXISTS memories(id INTEGER PRIMARY KEY, body BLOB);
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, ts REAL, job INTEGER, event TEXT);
        CREATE TABLE IF NOT EXISTS flags(name TEXT PRIMARY KEY, value INTEGER);
        """)
        self.db.execute("CREATE TABLE IF NOT EXISTS vault(name TEXT PRIMARY KEY, body BLOB)")
        # Fail closed when a different vault key is supplied.
        for table in ("jobs", "memories"):
            row = self.db.execute(f"SELECT body FROM {table} LIMIT 1").fetchone()
            if row:
                self.unpack(row[0])

    def setting(self, name, default=""):
        row = self.db.execute("SELECT body FROM vault WHERE name=?", (name,)).fetchone()
        return self.unpack(row[0]) if row else default

    def configure(self, name, value):
        self.db.execute("INSERT OR REPLACE INTO vault VALUES(?,?)", (name, self.pack(value)))
        self.log(0, "settings." + name)

    def pack(self, obj):
        return self.box.encrypt(json.dumps(obj, ensure_ascii=False).encode())

    def unpack(self, data):
        return json.loads(self.box.decrypt(data))

    def log(self, job, event):
        self.db.execute("INSERT INTO events(ts,job,event) VALUES(?,?,?)", (time.time(), job, event))

    def events(self):
        return [
            dict(time=t, job=j, event=e)
            for t, j, e in self.db.execute(
                "SELECT ts,job,event FROM events ORDER BY id DESC LIMIT 100"
            )
        ]

    @property
    def stopped(self):
        return bool(self.db.execute("SELECT 1 FROM flags WHERE name='stop' AND value=1").fetchone())

    def stop(self, on):
        self.db.execute("INSERT OR REPLACE INTO flags VALUES('stop',?)", (int(on),))
        self.log(0, "stop" if on else "unlock")

    def create(self, text, due=0, repeat=0):
        body = dict(
            text=check_text(text),
            created=time.time(),
            repeat=repeat,
            plan=[],
            outputs=[],
            error="",
            attempt=0,
            inflight=False,
        )
        ident = self.db.execute(
            "INSERT INTO jobs(status,due,body) VALUES('queued',?,?)",
            (due or time.time(), self.pack(body)),
        ).lastrowid
        self.log(ident, "queued")
        return ident

    def jobs(self, where="1", params=(), limit=50):
        rows = self.db.execute(
            f"SELECT id,status,due,body FROM jobs WHERE {where} ORDER BY id DESC LIMIT ?",
            (*params, limit),
        )
        return [dict(self.unpack(b), id=i, status=s, due=d) for i, s, d, b in rows]

    def snapshot(self):
        return self.jobs("status IN (?,?,?,?)", ACTIVE, -1) + self.jobs(
            "status NOT IN (?,?,?,?)", ACTIVE, 30
        )

    def get(self, ident):
        rows = self.jobs("id=?", (ident,))
        if not rows:
            raise ValueError("Görev bulunamadı.")
        return rows[0]

    def save(self, job, status, event=None):
        job["status"] = status
        self.db.execute(
            "UPDATE jobs SET status=?,due=?,body=? WHERE id=?",
            (status, job["due"], self.pack(job), job["id"]),
        )
        self.log(job["id"], event or status)

    def forget_history(self):
        self.db.execute("DELETE FROM jobs WHERE status NOT IN (?,?,?,?)", ACTIVE)
        self.log(0, "history.cleared")

    def memories(self):
        return [
            dict(self.unpack(b), id=i)
            for i, b in self.db.execute("SELECT id,body FROM memories ORDER BY id DESC")
        ]

    def remember(self, text, kind, vector, model, ident=None):
        data = self.pack(dict(text=check_text(text), kind=kind, vector=vector, model=model))
        if ident is None:
            ident = self.db.execute("INSERT INTO memories(body) VALUES(?)", (data,)).lastrowid
        elif not self.db.execute("UPDATE memories SET body=? WHERE id=?", (data, ident)).rowcount:
            raise ValueError("Kayıt bulunamadı.")
        self.log(0, "memory.saved")
        return ident

    def forget(self, ident):
        self.db.execute("DELETE FROM memories WHERE id=?", (ident,))
        self.log(0, "memory.deleted")
