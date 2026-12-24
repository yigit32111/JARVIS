import re

COMMANDS = {
    "hatırlat": "reminder",
    "sistem": "system",
    "system": "system",
    "saat": "clock",
    "time": "clock",
    "ara": "files",
    "files": "files",
    "oku": "read",
    "read": "read",
    "yaz": "write",
    "write": "write",
    "hatırla": "memory",
    "remember": "memory",
    "bul": "recall",
    "recall": "recall",
    "haber": "news",
    "news": "news",
    "github": "github",
    "posta": "mail",
    "mail": "mail",
    "klasör": "folder",
    "folder": "folder",
    "aç": "app",
    "open": "app",
    "web": "browser",
    "terminal": "terminal",
    "python": "python",
    "mcp": "mcp",
    "bulut": "cloud",
    "ekran": "vision",
    "pencereler": "overview",
    "sekmeler": "overview",
    "sor": "cloud",
    "ask": "cloud",
    "rapor": "report",
    "kod": "generate",
}


def step(tool, arg=""):
    return {"tool": tool, "arg": arg}


def folder_request(text):
    """Fast local routes keep explicit paths off the network. Other phrasing uses the planner."""
    s = re.sub(r"^(?:(?:lütfen|bana|benim için)\s+)+", "", text.strip(" .?!"), flags=re.I)
    s = re.sub(r"(?:\s+lütfen)?$", "", s, flags=re.I)
    match = re.fullmatch(r"(.+?)\s+(?:aç|göster|açsana|açar mısın|açabilir misin)", s, re.I)
    if match:
        target = match[1]
        if re.match(r'^[“"]?[a-z]:[\\/]', target, re.I):
            return target
        bare = re.sub(r"\s+(?:(?:adlı|isimli)\s+)?klasör(?:ü(?:nü|mü)?)?$", "", target, flags=re.I)
        if bare != target:
            if re.search(r"\b(?:ve|sonra|değil|ama)\b", bare, re.I):
                return None
            return re.sub(
                r"^(masaüstü|belgeler|indirilenler|resimler)(?:m|n)?(?:deki|daki)\s+",
                r"\1/",
                bare,
                flags=re.I,
            )
        known = re.fullmatch(
            r"(masaüstü|belgeler(?:im)?|indirilenler|indirmeler|resimler|videolar|müzikler)(?:['’]?[iıüu]|nü|mü)?",
            bare,
            re.I,
        )
        if known:
            return known[1]
    if re.fullmatch(r"open [a-z]:[\\/].+", s, re.I):
        return s[5:]
    english = re.fullmatch(
        r"(?:please )?open (?:the )?(?:folder (.+)|(.+) folder|(documents|downloads|desktop|pictures|videos|music|[a-z]:[\\/].+))",
        s,
        re.I,
    )
    if english:
        return next(group for group in english.groups() if group)
    return None


def direct(text):
    if text.startswith("/"):
        result = []
        for part in re.split(r"\n(?=/)", text):
            key, _, arg = part[1:].partition(" ")
            tool = COMMANDS.get(key.lower())
            if not tool:
                raise ValueError("Bilinmeyen komut: /" + key[:32])
            if tool == "app" and (
                arg.casefold() in ("masaüstü", "indirilenler", "belgeler")
                or re.match(r"^[a-zA-Z]:[\\/]", arg)
            ):
                tool = "folder"
            if key.lower() == "sekmeler":
                arg = "tabs"
            if tool == "report" and not result:
                result.append(step("system"))
            result.append(step(tool, arg.strip()))
            if tool == "generate":
                name, sep, request = arg.partition("|")
                if not sep or not request.strip():
                    raise ValueError("/kod dosya.py | istek")
                result[-1]["arg"] = request.strip()
                result.append(step("write", name.strip() + " | $OUTPUT"))
        if len(result) > 8:
            raise ValueError("En fazla sekiz adım kullanılabilir.")
        return result
    text = re.sub(r"^(?:hey[ ,]+)?(?:jarvis|carvis|cervis)[ ,!.]+", "", text.strip(), flags=re.I)
    if text.startswith("/"):
        return direct(text)
    query = " ".join(text.casefold().replace("i̇", "i").strip(".?! ").split())
    query = query.removeprefix("lütfen ").removesuffix(" lütfen")
    query = re.sub(r" m[ıiuü]s[ıiuü]n(?:[ıiuü]z)?$", "", query)
    compact = query.replace("ı", "i")
    if not re.search(r"\b(kapat|sil|temizle|kapatir|açma|durdur|kapatma|close|delete)\b", compact):
        if compact in (
            "neler açik",
            "ne açik",
            "bilgisayarimda ne açik",
            "bilgisayarda neler açik",
            "what's open",
        ):
            return [step("overview")]
        if re.search(r"\b(?:sekme(?:ler)?(?:im|i|imi|de|deki)?|tabs?)\b", compact) and re.search(
            r"açik|neler|hangi|kaç|listele|göster|say|var|open|list|show|tarayici|chrome|edge|firefox",
            compact,
        ):
            return [step("overview", "tabs")]
        if re.search(
            r"\b(?:arka ?plan(?:da|daki)?|arkada|açik olan|pencere\w*|uygulama\w*|program\w*|background|windows open)\b",
            compact,
        ) and re.search(r"ne |neler|açik|çaliş|göster|listele|say|var|open|running|what", compact):
            return [step("overview")]
        if re.search(r"\b(?:ekran\w*|screen)\b", compact) and re.search(
            r"analiz|incele|yorumla|açikla|ne var|ne gör|neler|okur|oku\b|anlat|hata|describe|analy[sz]e|what.*on",
            compact,
        ):
            return [step("vision", text)]
    folder = folder_request(text)
    if folder:
        return [step("folder", folder)]
    page = re.fullmatch(
        r"(?:(?:windows|sistem|bilgisayar) )?(?:(ses|ekran|bluetooth|wi-fi) )?ayarlar(?:[ıi](?:n[ıi])?)? (?:aç|ac|göster|açar)",
        query,
    )
    if page or query in ("open settings", "open windows settings"):
        return [step("settings", (page[1] or "") if page else "")]
    if (
        re.fullmatch(
            r"(?:çöp|geri dönüşüm) kutusu(?:nu)? (?:temizle|boşalt|temizler|boşaltır)", query
        )
        or query == "empty recycle bin"
    ):
        return [step("recycle")]
    music = re.fullmatch(
        r"(?:(spotify|youtube)(?:['’]?d[ae]n?)? )?(?:bir )?(?:müzik|şarkı|parça) (?:aç|çal|başlat|açar|çalar)",
        query,
    )
    if music or query == "play music":
        return [step("music", (music[1] or "auto") if music else "auto")]
    if query in ("ne hatırlıyorsun", "what do you remember"):
        return [step("recall")]
    if query.startswith("bunu hatırla:"):
        return [step("memory", text.split(":", 1)[1].strip())]
    if query in ("not defterini aç", "hesap makinesini aç", "paint aç"):
        return [
            step(
                "app",
                {"not": "not defteri", "hesap": "hesap makinesi", "paint": "paint"}[
                    query.split()[0]
                ],
            )
        ]
    search = re.fullmatch(r"(youtube|spotify|google)(?:'|’)?d[ae] (.+?) (?:ara|çal)", query)
    if search:
        return [step("browser", search[1] + " " + search[2])]
    if query.startswith(("pil durumu", "ram ne kadar", "disk kullanımı")):
        return [step("system")]
    for prefix, tool in [
        ("hatırla:", "memory"),
        ("remember:", "memory"),
        ("dosya ara ", "files"),
        ("github ", "github"),
    ]:
        if query.startswith(prefix):
            return [step(tool, text[len(prefix) :].strip())]
    result = []
    if re.search(
        r"sistem (durum|sağlı|rapor)|system (status|health)|\b(cpu|ram|gpu|işlemci|bellek)\b.*(kullanım|durum|usage|kaç|yük|dolu)",
        query,
    ):
        result.append(step("system"))
    if re.search(r"saat kaç|what time is it|şu anki saat", query):
        result.append(step("clock"))
    if re.search(r"teknoloji haber|tech news", query):
        result.append(step("news"))
    if query in ("dosyaları listele", "list files"):
        result.append(step("files"))
    if result and re.search(r"rapor|report", query):
        result.append(step("report"))
    return result


def plan(text):
    return direct(text) or [step("agent", text)]
