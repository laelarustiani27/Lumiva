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
    url = f"{settings.POLLINATIONS_IMAGE_URL}/{quote(full_prompt, safe='')}"
    headers = {"User-Agent": "Lumiva/1.0 (creative workspace)"}

    last_error = None
    for attempt in range(3):
        seed = random.randint(1, 2_000_000_000)
        params = {
            "width": width,
            "height": height,
            "seed": seed,
            "nologo": "true",
            "enhance": "true",
        }
        try:
            response = requests.get(
                url,
                params=params,
                headers=headers,
                timeout=settings.AI_REQUEST_TIMEOUT,
            )
        except requests.RequestException as exc:
            last_error = exc
            logger.warning("Image generation attempt %s failed: %s", attempt + 1, exc)
            time.sleep(1.5)
            continue

        if response.status_code == 200:
            content_type = (response.headers.get("Content-Type") or "").split(";")[0].lower()
            if content_type.startswith("image/") and len(response.content) >= 1024:
                extension = EXTENSIONS.get(content_type, "jpg")
                return response.content, extension, content_type
            logger.warning("Unexpected image response (%s, %s bytes)", content_type, len(response.content))
            last_error = AIProviderError("Generator gambar mengembalikan respons yang tidak valid.")
        if response.status_code in {402, 429}:
            logger.warning("Pollinations image rate limit HTTP %s", response.status_code)
            last_error = AIProviderError(
                "Batas gratis generator gambar tercapai (1 gambar setiap 45 detik). Tunggu sebentar lalu coba lagi."
            )
            break
        logger.warning("Pollinations image HTTP %s (attempt %s)", response.status_code, attempt + 1)
        last_error = AIProviderError("Generator gambar sedang sibuk. Coba lagi.")

        if attempt < 2:
            time.sleep(1.5)

    if isinstance(last_error, AIProviderError):
        raise last_error
    raise AIProviderError("Generator gambar sedang tidak dapat dihubungi.") from last_error
