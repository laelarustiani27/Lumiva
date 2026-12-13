"""OCR.space provider — free tier, key-free demo key by default.

Get a personal free key at https://ocr.space/ocrapi/freekey and set
OCR_SPACE_API_KEY in .env for higher limits.
"""

import logging

import requests
from django.conf import settings

from .exceptions import AIProviderError

logger = logging.getLogger("lumiva.ai")


def is_configured():
    return bool(settings.OCR_SPACE_API_KEY)


def extract_text(path, filename="image.jpg", mime_type="image/jpeg", language="eng"):
    if not settings.OCR_SPACE_API_KEY:
        from .exceptions import AIConfigurationError

        raise AIConfigurationError(
            "OCR belum dikonfigurasi. Isi OCR_SPACE_API_KEY di .env."
        )

    try:
        with open(path, "rb") as handle:
            files = {"file": (filename, handle, mime_type)}
            data = {
                "apikey": settings.OCR_SPACE_API_KEY,
                "language": language,
                "isOverlayRequired": "false",
                "OCREngine": "2",
                "scale": "true",
                "detectOrientation": "true",
            }
            response = requests.post(
                settings.OCR_SPACE_URL,
                files=files,
                data=data,
                timeout=min(settings.AI_REQUEST_TIMEOUT, 90),
            )
    except requests.RequestException as exc:
        logger.warning("OCR.space request failed: %s", exc)
        raise AIProviderError("Layanan OCR sedang tidak dapat dihubungi.") from exc

    if response.status_code != 200:
        logger.warning("OCR.space HTTP %s", response.status_code)
        raise AIProviderError("Layanan OCR sedang sibuk. Coba lagi.")

    try:
        payload = response.json()
    except ValueError as exc:
        raise AIProviderError("Respons OCR tidak dapat dibaca.") from exc

    if payload.get("IsErroredOnProcessing"):
        message = payload.get("ErrorMessage") or "OCR gagal memproses gambar."
        if isinstance(message, list):
            message = " ".join(str(item) for item in message)
        raise AIProviderError(str(message))

    results = payload.get("ParsedResults") or []
    text = "\n\n".join(
        (item.get("ParsedText") or "").strip()
        for item in results
        if (item.get("ParsedText") or "").strip()
    )
    if not text:
        raise AIProviderError("Tidak ada teks yang terdeteksi pada gambar.")
    return text
