"""Pollinations provider — free, key-free LLM endpoint (OpenAI compatible)."""

import logging

import requests
from django.conf import settings

from .exceptions import AIProviderError

logger = logging.getLogger("lumiva.ai")


def chat(messages, system_prompt=None, temperature=0.7, max_tokens=1600):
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
    body = {
        "model": settings.POLLINATIONS_MODEL,
        "messages": payload,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "private": True,
        "referrer": "lumiva",
    }
    try:
        response = requests.post(
            settings.POLLINATIONS_TEXT_URL,
            json=body,
            timeout=settings.AI_REQUEST_TIMEOUT,
            headers={"Accept": "application/json"},
        )
    except requests.RequestException as exc:
        logger.warning("Pollinations request failed: %s", exc)
        raise AIProviderError("Penyedia AI gratis sedang tidak dapat dihubungi.") from exc

    if response.status_code != 200:
        logger.warning(
            "Pollinations HTTP %s: %s", response.status_code, response.text[:200]
        )
        raise AIProviderError("Penyedia AI gratis sedang sibuk. Coba lagi.")

    try:
        data = response.json()
    except ValueError as exc:
        logger.warning("Pollinations returned non-JSON: %s", response.text[:200])
        raise AIProviderError("Respons penyedia AI tidak dapat dibaca.") from exc

    choices = data.get("choices") or []
    if choices:
        text = (choices[0].get("message") or {}).get("content") or ""
    else:
        text = data.get("text") or data.get("response") or ""
    text = text.strip()
    if not text:
        raise AIProviderError("Penyedia AI gratis mengembalikan respons kosong.")
    return text
