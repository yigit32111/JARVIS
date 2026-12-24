import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def env(key, default=""):
    return os.getenv("JARVIS_" + key, default).strip()


@dataclass(frozen=True)
class Settings:
    home: Path = ROOT / "runtime"
    router: str = field(default_factory=lambda: env("ROUTER_MODEL", "openrouter/free"))
    code_model: str = field(default_factory=lambda: env("CODE_MODEL"))
    embedding: str = field(
        default_factory=lambda: env("EMBED_MODEL", "openai/text-embedding-3-small")
    )
    vision: str = field(default_factory=lambda: env("VISION_MODEL", "openrouter/free"))
    speech: str = field(
        default_factory=lambda: env("TTS_MODEL", "google/gemini-3.8-flash-lite-tts")
    )
    whisper: str = field(default_factory=lambda: env("STT_MODEL", "openai/gpt-4o-transcribe"))
    key: str = field(
        default_factory=lambda: os.getenv("OPENROUTER_API_KEY", "").strip(), repr=False
    )
    daily_locked: bool = field(default_factory=lambda: bool(env("PAID_CALLS")))
    daily: int = field(default_factory=lambda: int(env("PAID_CALLS", "10")))
    enabled: frozenset = field(
        default_factory=lambda: frozenset(
            env(
                "TOOLS",
                "system,overview,vision,clock,files,read,write,memory,recall,cloud,voice,report,python,terminal,app,folder,settings,recycle,music,browser,news,github,reminder",
            ).split(",")
        )
    )
    mcp: str = field(default_factory=lambda: env("MCP_URL"))
    mcp_tools: tuple = field(
        default_factory=lambda: tuple(filter(None, env("MCP_TOOLS").split(",")))
    )

    @property
    def workspace(self):
        return self.home / "workspace"
