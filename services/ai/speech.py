"""Text-to-speech (Edge TTS / gTTS) and speech-to-text (Google Gemini API)."""

import asyncio
import logging
from pathlib import Path

from . import gemini, groq
from .exceptions import AIProviderError, AIValidationError
from .languages import GTTS_LANG_CODES, TTS_VOICES, tts_voice_for_language

logger = logging.getLogger("lumiva.ai")

VOICE_IDS = {voice for voice, _label in TTS_VOICES}
DEFAULT_VOICE = "id-ID-GadisNeural"


def synthesize_speech(text, voice=None, output_path=None, language_code=None):
    """Render text to an MP3 file using Edge TTS with gTTS fallback."""
    text = (text or "").strip()
    if not text:
        raise AIValidationError("Teks untuk diubah menjadi suara masih kosong.")
    if len(text) > 5000:
        raise AIValidationError("Teks untuk TTS maksimal 5.000 karakter.")

    if not voice or voice not in VOICE_IDS:
        voice = tts_voice_for_language(language_code, DEFAULT_VOICE)

    out_file = Path(output_path)

    try:
        import edge_tts

        async def _run():
            communicator = edge_tts.Communicate(text=text, voice=voice)
            await communicator.save(str(out_file))

        asyncio.run(_run())
        if out_file.exists() and out_file.stat().st_size >= 512:
            return out_file
    except Exception as exc:  # noqa: BLE001
        logger.warning("Edge TTS failed (%s), trying gTTS fallback: %s", voice, exc)

    try:
        from gtts import gTTS

        gtts_lang = GTTS_LANG_CODES.get(language_code or "", "")
        if not gtts_lang and voice:
            prefix = voice.split("-")[0].lower()
            gtts_lang = "zh-CN" if voice.lower().startswith("zh") else prefix
        gTTS(text=text, lang=gtts_lang or "id").save(str(out_file))
        if out_file.exists() and out_file.stat().st_size >= 256:
            return out_file
    except Exception as exc:  # noqa: BLE001
        logger.warning("gTTS fallback failed: %s", exc)

    raise AIProviderError(
        "Suara belum bisa dibuat. Periksa koneksi internet lalu coba lagi."
    )


def transcribe_audio(path, mime_type="audio/mpeg", language_hint="auto"):
    """Transcribe an audio file using Groq Whisper primary with Gemini fallback."""
    if groq.is_configured():
        try:
            return groq.transcribe(path, language=language_hint)
        except AIValidationError:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.warning("Groq STT failed, trying Gemini fallback: %s", exc)
    return gemini.transcribe(
        path, mime_type=mime_type, language_hint=language_hint or "auto"
    )
