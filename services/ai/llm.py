"""Provider router for all text generation — Groq primary, Gemini & Pollinations fallback."""

import logging

from . import gemini, groq, pollinations
from .exceptions import AIConfigurationError, AIError, AIProviderError
from .prompts import LUMIVA_SYSTEM

logger = logging.getLogger("lumiva.ai")


def chat_completion(
    messages,
    system_prompt=None,
    temperature=0.7,
    max_tokens=1600,
):
    system_prompt = system_prompt or LUMIVA_SYSTEM

    if groq.is_configured():
        try:
            text = groq.chat(
                messages,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            logger.info("AI response via Groq (%s chars)", len(text))
            return text
        except AIError as exc:
            logger.warning("Groq failed, trying fallback: %s", exc.message)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Groq unexpected failure, trying fallback: %s", exc)

    if gemini.is_configured():
        try:
            text = gemini.chat(
                messages,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            logger.info("AI response via Gemini (%s chars)", len(text))
            return text
        except AIError:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.warning("Gemini failed: %s", exc)
            raise AIProviderError("Penyedia AI sedang tidak dapat dihubungi.") from exc

    try:
        return pollinations.chat(
            messages,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )
    except Exception as exc:  # noqa: BLE001
        raise AIConfigurationError() from exc


def complete_text(prompt, system_prompt=None, temperature=0.7, max_tokens=1600):
    return chat_completion(
        [{"role": "user", "content": prompt}],
        system_prompt=system_prompt,
        temperature=temperature,
        max_tokens=max_tokens,
    )
