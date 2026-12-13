"""Provider router for all text generation — Google Gemini primary."""

import logging

from . import gemini, pollinations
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
            raise AIProviderError("Google Gemini sedang tidak dapat dihubungi.") from exc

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
