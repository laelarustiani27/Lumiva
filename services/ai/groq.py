"""Groq provider (fast LLM + Whisper transcription)."""

import logging

from django.conf import settings

from .exceptions import AIConfigurationError, AIProviderError

logger = logging.getLogger("lumiva.ai")


def is_configured():
    return bool(settings.GROQ_API_KEY)


def _client():
    if not settings.GROQ_API_KEY:
        raise AIConfigurationError()
    from groq import Groq

    return Groq(api_key=settings.GROQ_API_KEY)


def chat(messages, system_prompt=None, temperature=0.7, max_tokens=1600):
    client = _client()
    payload = []
    if system_prompt:
        payload.append({"role": "system", "content": system_prompt})
    payload.extend(
        {
            "role": "assistant" if message.get("role") == "assistant" else "user",
            "content": message.get("content") or "",
        }
        for message in messages
    )
    try:
        completion = client.chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=payload,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        text = (completion.choices[0].message.content or "").strip()
        if not text:
            raise AIProviderError("Groq mengembalikan respons kosong.")
        return text
    except AIProviderError:
        raise
    except Exception as exc:  # pragma: no cover
        logger.warning("Groq chat failed: %s", exc)
        raise AIProviderError("Groq sedang tidak dapat dihubungi.") from exc


def transcribe(path, language=None):
    client = _client()
    try:
        with open(path, "rb") as handle:
            result = client.audio.transcriptions.create(
                file=handle,
                model="whisper-large-v3-turbo",
                language=language or None,
                response_format="text",
            )
        text = result if isinstance(result, str) else getattr(result, "text", "")
        text = (text or "").strip()
        if not text:
            raise AIProviderError("Groq tidak menghasilkan transkripsi.")
        return text
    except AIProviderError:
        raise
    except Exception as exc:  # pragma: no cover
        logger.warning("Groq transcription failed: %s", exc)
        raise AIProviderError("Transkripsi via Groq gagal.") from exc
