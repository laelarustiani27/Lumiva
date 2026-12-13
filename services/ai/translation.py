"""Translation service powered by Google Gemini API."""

import logging

from . import gemini
from .exceptions import AIError, AIProviderError

logger = logging.getLogger("lumiva.ai")


def translate_text(text, source="auto", target="en", tone=""):
    """Translate text using Google Gemini API without Groq."""
    clean = (text or "").strip()
    if not clean:
        return ""
    if source != "auto" and source == target:
        return clean

    try:
        return gemini.translate_text(clean, source=source, target=target, tone=tone)
    except AIError:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.warning("Gemini translation failed: %s", exc)
        raise AIProviderError(
            "Terjemahan melalui Google Gemini gagal diproses. Coba lagi sebentar lagi."
        ) from exc
