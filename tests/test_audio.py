import asyncio
import io
import wave

import pytest

from jarvis.audio import speech_audio


def test_pcm():
    samples = b"\x02\x04" * 24000
    data, mime = speech_audio(samples, "audio/pcm;rate=24000;channels=1", "pcm")
    assert mime == "audio/wav"
    with wave.open(io.BytesIO(data)) as wav:
        assert wav.getframerate() == 24000 and wav.getnchannels() == 1
        assert wav.readframes(24000) == samples
    assert speech_audio(data, "audio/wav", "pcm") == (data, mime)


def test_mp3():
    data = b"ID3" + bytes(80)
    assert speech_audio(data, "audio/mpeg", "mp3") == (data, "audio/mpeg")


@pytest.mark.parametrize(
    "body,typ",
    [
        (b"{" + bytes(80), "application/json"),
        (b"x" * 21, "audio/pcm"),
        (bytes(160), "audio/pcm;rate=0"),
    ],
)
def test_malformed(body, typ):
    with pytest.raises(ValueError):
        speech_audio(body, typ, "pcm")


def test_real_windows_voice():
    pytest.importorskip("winrt.windows.media.speechsynthesis")
    from winrt.windows.media.speechsynthesis import SpeechSynthesizer

    from jarvis.audio import windows_speech

    voices = list(SpeechSynthesizer.all_voices)
    if not voices:
        pytest.skip("No Windows voices")
    content = asyncio.run(windows_speech("Jarvis", voices[0].language.split("-")[0]))
    with wave.open(io.BytesIO(content)) as f:
        assert f.getnframes() > 1000
        assert any(f.readframes(f.getnframes()))
