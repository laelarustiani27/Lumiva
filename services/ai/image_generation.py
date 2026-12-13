"""Text-to-image via Pollinations (free, no API key)."""

import logging
import random
import time
from urllib.parse import quote

import requests
from django.conf import settings

from .exceptions import AIProviderError

logger = logging.getLogger("lumiva.ai")

STYLE_PROMPTS = {
    "realistis": "photorealistic, natural light, high detail, 50mm lens",
    "ilustrasi": "digital illustration, clean shapes, soft shading, editorial",
    "3d": "3d render, soft studio lighting, pastel materials, octane",
    "minimalis": "minimalist design, generous negative space, flat colors",
    "cat-air": "soft watercolor painting, paper texture, gentle washes",
    "sinematik": "cinematic lighting, atmospheric depth, film still",
    "anime": "anime illustration, expressive, clean line art, vibrant",
    "poster": "modern poster design, bold composition, typography-friendly",
}

EXTENSIONS = {
    "image/jpeg": "jpg",
    "image/jpg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}


def generate_image(prompt, style="realistis", width=1024, height=1024):
    style_text = STYLE_PROMPTS.get(style, STYLE_PROMPTS["realistis"])
    full_prompt = f"{prompt.strip()}. {style_text}. No text, no watermark."
    seed = random.randint(1, 2_000_000_000)
    url = f"{settings.POLLINATIONS_IMAGE_URL}/{quote(full_prompt, safe='')}"
    params = {
        "width": width,
        "height": height,
        "seed": seed,
        "nologo": "true",
        "enhance": "true",
    }
    headers = {"User-Agent": "Lumiva/1.0 (creative workspace)"}
    try:
        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=settings.AI_REQUEST_TIMEOUT,
        )
    except requests.RequestException as exc:
        logger.warning("Image generation request failed: %s", exc)
        raise AIProviderError("Generator gambar sedang tidak dapat dihubungi.") from exc

    if response.status_code != 200:
        logger.warning("Pollinations image HTTP %s", response.status_code)
        raise AIProviderError("Generator gambar sedang sibuk. Coba lagi.")

    content_type = (response.headers.get("Content-Type") or "").split(";")[0].lower()
    if not content_type.startswith("image/"):
        logger.warning("Unexpected image content type: %s", content_type)
        raise AIProviderError("Generator gambar mengembalikan respons yang tidak valid.")

    if len(response.content) < 1024:
        raise AIProviderError("Gambar yang dihasilkan terlalu kecil. Coba lagi.")

    extension = EXTENSIONS.get(content_type, "jpg")
    return response.content, extension, content_type
