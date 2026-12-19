"""Normalize TTS streams to audio formats that browsers can play directly."""

import io
import re
import wave


async def windows_speech(text: str, language: str) -> bytes:
    """Use only Windows' installed voices. No network or temporary files."""
    try:
        from winrt.windows.media.speechsynthesis import SpeechSynthesizer
        from winrt.windows.storage.streams import DataReader
    except ImportError:
        raise ValueError("Windows sesleri bu cihazda kullanılamıyor.") from None
    voice = next(
        (
            item
            for item in SpeechSynthesizer.all_voices
            if item.language.lower().split("-")[0] == language
        ),
        None,
    )
    if not voice:
        raise ValueError("Bu dil için Windows sesi kurulu değil.")
    with SpeechSynthesizer() as synth:
        synth.voice = voice
        with await synth.synthesize_text_to_stream_async(text) as stream:
            with DataReader(stream.get_input_stream_at(0)) as reader:
                size = await reader.load_async(stream.size)
                if size != stream.size or size <= 44:
                    raise ValueError("Windows eksik ses üretti.")
                result = bytearray(size)
                reader.read_bytes(result)
                return bytes(result)


def speech_audio(data: bytes, content_type: str, requested: str) -> tuple[bytes, str]:
    if len(data) < 16:
        raise ValueError("Sağlayıcı eksik ses gönderdi.")
    mime = content_type.lower().split(";")[0].strip()
    if data.startswith(b"RIFF") and data[8:12] == b"WAVE":
        return data, "audio/wav"
    if mime in {"audio/mpeg", "audio/mp3"} or data.startswith(b"ID3"):
        return data, "audio/mpeg"
    if mime == "application/octet-stream" and requested == "mp3":
        return data, "audio/mpeg"
    if mime not in {"audio/pcm", "audio/x-pcm", "application/octet-stream"}:
        raise ValueError("OpenRouter beklenen ses biçimini göndermedi.")
    if len(data) % 2:
        raise ValueError("PCM yanıtı yarım kaldı.")
    params = dict(re.findall(r'\b(rate|channels)\s*=\s*"?(\d+)', content_type.lower()))
    rate, channels = int(params.get("rate", 24000)), int(params.get("channels", 1))
    if channels not in (1, 2) or not 8000 <= rate <= 96000 or len(data) % (2 * channels):
        raise ValueError("PCM başlık değerleri geçersiz.")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setparams((channels, 2, rate, 0, "NONE", ""))
        wav.writeframes(data)
    return buf.getvalue(), "audio/wav"
