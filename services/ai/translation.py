"""Translation service powered by Groq primary with Google Gemini fallback."""

import logging

from . import gemini, groq
from .exceptions import AIError, AIProviderError

logger = logging.getLogger("lumiva.ai")


def translate_text(text, source="auto", target="en", tone=""):
    """Translate text using Groq primary and Gemini fallback."""
    clean = (text or "").strip()
    if not clean:
        return ""
    if source != "auto" and source == target:
        return clean

    if groq.is_configured():
        try:
            return groq.translate_text(clean, source=source, target=target, tone=tone)
        except AIError as exc:
            logger.warning("Groq translation failed, trying Gemini: %s", exc.message)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Groq translation error, trying Gemini: %s", exc)

    if gemini.is_configured():
        try:
            return gemini.translate_text(clean, source=source, target=target, tone=tone)
        except AIError:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.warning("Gemini translation failed: %s", exc)
            raise AIProviderError(
                "Terjemahan gagal diproses. Coba lagi sebentar lagi."
            ) from exc

    raise AIProviderError("Layanan terjemahan belum dikonfigurasi.")
