import asyncio
import email
import imaplib
import json
import re
import ssl
from email.header import decode_header, make_header
from urllib.parse import urlsplit

import httpx
from defusedxml import ElementTree

from .config import env


async def fetch(url):
    async with httpx.AsyncClient(
        trust_env=False, timeout=12, verify=ssl.create_default_context()
    ) as client:
        async with client.stream("GET", url, headers={"User-Agent": "JARVIS-local/0.1"}) as res:
            res.raise_for_status()
            buf = bytearray()
            async for chunk in res.aiter_bytes():
                buf.extend(chunk)
                if len(buf) > 1_500_000:
                    raise ValueError("Yanıt çok büyük.")
            return bytes(buf)


async def news(query):
    for source in (
        "https://feeds.arstechnica.com/arstechnica/index",
        "https://techcrunch.com/feed/",
    ):
        try:
            root = ElementTree.fromstring(await fetch(source))
            lines = [
                f"{i.findtext('title')} — {i.findtext('link')}"
                for i in root.findall(".//item")
                if query.casefold() in str(i.findtext("title")).casefold()
            ]
            if lines:
                return "\n".join(lines[:8])
        except (httpx.HTTPError, ElementTree.ParseError):
            continue
    raise ValueError("Haber kaynağına ulaşılamadı veya eşleşme yok.")


async def github(repo):
    if not re.fullmatch(r"[\w-]+/[\w.-]+", repo, re.ASCII) or repo.endswith(("/.", "/..")):
        raise ValueError("Depo biçimi sahip/depo olmalı.")
    url = "https://api.github.com/repos/" + repo
    rows = json.loads(await fetch(url + "/commits?per_page=5"))
    return "\n".join(
        f"{r['sha'][:7]} · {r['commit']['message'].splitlines()[0]} — {r['html_url']}" for r in rows
    )


def inbox():
    host, user, password = env("IMAP_HOST"), env("IMAP_USER"), env("IMAP_PASSWORD")
    if not all((host, user, password)):
        raise ValueError("IMAP yapılandırılmamış.")
    with imaplib.IMAP4_SSL(host, ssl_context=ssl.create_default_context(), timeout=10) as box:
        box.login(user, password)
        box.select("INBOX", readonly=True)
        status, data = box.search(None, "UNSEEN")
        if status != "OK":
            raise ValueError("Posta araması başarısız.")
        rows = []
        for num in data[0].split()[-8:]:
            status, parts = box.fetch(num, "(BODY.PEEK[HEADER.FIELDS (SUBJECT)])")
            if status == "OK":
                subject = email.message_from_bytes(parts[0][1]).get("Subject", "—")
                rows.append(str(make_header(decode_header(subject)))[:200])
        return "\n".join(rows) or "Okunmamış ileti yok."


async def mcp(cfg, arg):
    name, _, raw = arg.partition(" ")
    url = urlsplit(cfg.mcp)
    if (
        url.scheme != "http"
        or url.hostname != "127.0.0.1"
        or url.username
        or name not in cfg.mcp_tools
    ):
        raise ValueError("MCP adresi veya araç izni geçersiz.")
    params = json.loads(raw or "{}")
    if not isinstance(params, dict):
        raise ValueError("MCP argümanı JSON nesnesi olmalı.")
    version = "2025-06-18"
    headers = {"Accept": "application/json, text/event-stream"}
    async with httpx.AsyncClient(timeout=20, trust_env=False) as client:

        async def send(method, values, ident=None):
            body = {"jsonrpc": "2.0", "method": method, "params": values}
            if ident:
                body["id"] = ident
            async with client.stream("POST", cfg.mcp, json=body, headers=headers) as res:
                res.raise_for_status()
                if sid := res.headers.get("mcp-session-id"):
                    headers["Mcp-Session-Id"] = sid
                if not ident:
                    return
                buf = ""
                async for line in res.aiter_lines():
                    if len(buf) + len(line) > 256000:
                        raise ValueError("MCP yanıtı çok büyük.")
                    if line.startswith("data:"):
                        msg = json.loads(line[5:])
                        if msg.get("id") == ident:
                            break
                    else:
                        buf += line
                else:
                    msg = json.loads(buf)
                if msg.get("id") != ident or "error" in msg:
                    raise ValueError("MCP protokol hatası.")
                return msg["result"]

        hello = await send(
            "initialize",
            {
                "protocolVersion": version,
                "clientInfo": {"name": "jarvis", "version": "0.1"},
                "capabilities": {},
            },
            1,
        )
        if hello["protocolVersion"] != version:
            raise ValueError("MCP sürümü uyumsuz.")
        headers["MCP-Protocol-Version"] = version
        await send("notifications/initialized", {})
        result = await send("tools/call", {"name": name, "arguments": params}, 2)
        if result.get("isError"):
            raise ValueError("MCP aracı başarısız.")
        return "\n".join(c["text"] for c in result["content"] if c["type"] == "text")


async def mail():
    return await asyncio.to_thread(inbox)
