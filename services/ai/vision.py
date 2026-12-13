"""Image understanding and OCR orchestration.

Gemini Vision gives both OCR and a natural description. Without a Gemini key,
image-to-text still works for printed text through OCR.space.
"""

import logging

from . import gemini, ocr
from .exceptions import AIConfigurationError
from .prompts import vision_description_prompt, vision_ocr_prompt

logger = logging.getLogger("lumiva.ai")


def can_describe():
    return gemini.is_configured()


def extract_text(path, mime_type="image/jpeg"):
    if gemini.is_configured():
        try:
            return gemini.vision(path, vision_ocr_prompt(), mime_type)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Gemini OCR failed, falling back to OCR.space: %s", exc)
    return ocr.extract_text(path, mime_type=mime_type)


def describe_image(path, mime_type="image/jpeg"):
    if not gemini.is_configured():
        raise AIConfigurationError(
            "Deskripsi objek gambar membutuhkan GEMINI_API_KEY. "
            "Ekstraksi teks tetap tersedia lewat OCR tanpa key."
        )
    return gemini.vision(path, vision_description_prompt(), mime_type)
