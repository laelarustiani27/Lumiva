"""Groq provider (fast OpenAI-compatible LLM, translation, and Whisper STT)."""

import logging
import re
from pathlib import Path

import requests
from django.conf import settings

from .exceptions import (
    AIConfigurationError,
    AIConnectionError,
    AIProviderError,
    AIRateLimitError,
    AIValidationError,
)
from .languages import language_name

logger = logging.getLogger("lumiva.ai")

THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)


def _api_keys():
    keys = list(getattr(settings, "GROQ_API_KEYS", []) or [])
    single = (getattr(settings, "GROQ_API_KEY", "") or "").strip()
    if single and single not in keys:
        keys.insert(0, single)
    return [k for k in keys if k]


def is_configured():
    return bool(_api_keys())


def _base_url():
    return (
        getattr(settings, "GROQ_BASE_URL", "https://api.groq.com/openai/v1")
        or "https://api.groq.com/openai/v1"
    ).rstrip("/")


def _candidate_models():
    candidates = []
    primary = (getattr(settings, "GROQ_MODEL", "") or "").strip()
    fallbacks = getattr(
        settings,
        "GROQ_FALLBACK_MODELS",
        ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"],
    )
    for model in [primary, *fallbacks]:
        clean = (model or "").strip()
        if clean and clean not in candidates:
            candidates.append(clean)
    return candidates or ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]


def _clean_output(text):
    cleaned = THINK_BLOCK_RE.sub("", text or "").strip()
    return cleaned


def _timeout():
    return max(int(getattr(settings, "AI_REQUEST_TIMEOUT", 60)), 15)


def _whisper_language_code(language):
    """Convert UI language tags to the ISO-639-1 codes expected by Whisper."""
    return language.split("-", 1)[0].lower()


def chat(messages, system_prompt=None, temperature=0.7, max_tokens=1600):
    keys = _api_keys()
    if not keys:
        raise AIConfigurationError()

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

    url = f"{_base_url()}/chat/completions"
    last_error = None
    saw_rate_limit = False

    for model in _candidate_models():
        for key_idx, key in enumerate(keys):
            try:
                response = requests.post(
                    url,
                    headers={
                        "Authorization": f"Bearer {key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": model,
                        "messages": payload,
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                    },
                    timeout=_timeout(),
                )
            except requests.RequestException as exc:
                last_error = exc
                logger.warning("Groq connection error (%s, key#%s): %s", model, key_idx + 1, exc)
                continue

            if response.status_code == 200:
                try:
                    data = response.json()
                    raw = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
                except ValueError as exc:
                    last_error = exc
                    continue
                text = _clean_output(raw)
                if text:
                    return text
                last_error = AIProviderError("Groq mengembalikan respons kosong.")
                continue

            if response.status_code == 429:
                saw_rate_limit = True
                logger.warning("Groq rate limit (%s, key#%s)", model, key_idx + 1)
                continue

            if response.status_code in {401, 403}:
                logger.warning("Groq auth error (%s, key#%s): %s", model, key_idx + 1, response.status_code)
                last_error = AIProviderError("API key Groq tidak valid atau tidak memiliki akses.")
                continue

            if response.status_code in {404, 400, 500, 502, 503, 504}:
                logger.warning(
                    "Groq HTTP %s (%s, key#%s): %s",
                    response.status_code,
                    model,
                    key_idx + 1,
                    response.text[:160],
                )
                last_error = AIProviderError(f"Groq HTTP {response.status_code}")
                break  # model unavailable/bad request -> try next model

    if saw_rate_limit and last_error is None:
        raise AIRateLimitError()
    if isinstance(last_error, requests.RequestException):
        raise AIConnectionError() from last_error
    if isinstance(last_error, AIProviderError):
        raise last_error
    raise AIProviderError("Groq sedang tidak dapat dihubungi.")


def translate_text(text, source="auto", target="en", tone=""):
    clean_text = (text or "").strip()
    if not clean_text:
        return ""
    if source != "auto" and source == target:
        return clean_text

    source_label = (
        language_name(source, "deteksi otomatis")
        if source != "auto"
        else "deteksi otomatis"
    )
    target_label = language_name(target, "Inggris")
    tone_instruction = f" Gunakan gaya bahasa {tone}." if tone else ""

    prompt = (
        f"Terjemahkan SELURUH teks berikut dari bahasa {source_label} ke bahasa "
        f"{target_label} (kode {target}).{tone_instruction}\n"
        f"Seluruh hasil wajib menggunakan bahasa {target_label}. Teks sumber mungkin "
        "berisi beberapa bahasa; terjemahkan semua kalimat dan frasa, termasuk bagian "
        "yang sudah berbahasa Inggris. Jangan sisakan kalimat dalam bahasa Inggris "
        "kecuali bahasa tujuan memang Inggris.\n"
        "Pertahankan makna asli, konteks, nama diri, angka, dan tanda baca secara akurat "
        "tanpa mengarang informasi tambahan.\n"
        "Kembalikan HANYA teks hasil terjemahan tanpa catatan, penjelasan, atau tanda kutip pembungkus.\n\n"
        f"--- TEKS ASLI ---\n{clean_text}\n--- AKHIR TEKS ---"
    )
    translated = chat(
        [{"role": "user", "content": prompt}],
        system_prompt=(
            "Anda adalah penerjemah profesional. Ikuti bahasa tujuan secara ketat. "
            "Terjemahkan semua bagian teks, termasuk bagian yang menggunakan bahasa "
            "berbeda; jangan default ke bahasa Inggris. Keluarkan hanya terjemahan."
        ),
        temperature=0.2,
        max_tokens=3000,
    )
    return translated.strip('"').strip()


def transcribe(path, language=None):
    keys = _api_keys()
    if not keys:
        raise AIConfigurationError()

    file_path = Path(path)
    if not file_path.exists() or file_path.stat().st_size == 0:
        raise AIValidationError("File audio kosong dan tidak berisi rekaman.")

    url = f"{_base_url()}/audio/transcriptions"
    last_error = None
    saw_rate_limit = False

    for stt_model in ("whisper-large-v3-turbo", "whisper-large-v3"):
        for key_idx, key in enumerate(keys):
            try:
                with open(file_path, "rb") as handle:
                    data = {"model": stt_model, "response_format": "text"}
                    if language and language != "auto":
                        data["language"] = _whisper_language_code(language)
                    response = requests.post(
                        url,
                        headers={"Authorization": f"Bearer {key}"},
                        files={"file": (file_path.name, handle, "application/octet-stream")},
                        data=data,
                        timeout=_timeout(),
                    )
            except requests.RequestException as exc:
                last_error = exc
                logger.warning("Groq STT connection error (%s, key#%s): %s", stt_model, key_idx + 1, exc)
                continue

            if response.status_code == 200:
                text = (response.text or "").strip()
                if text:
                    return text
                raise AIValidationError(
                    "Tidak ada ucapan yang terdengar jelas pada audio."
                )

            if response.status_code == 429:
                saw_rate_limit = True
                logger.warning("Groq STT rate limit (%s, key#%s)", stt_model, key_idx + 1)
                continue

            if response.status_code in {401, 403}:
                last_error = AIProviderError("API key Groq tidak valid untuk transkripsi.")
                continue

            logger.warning("Groq STT HTTP %s (%s): %s", response.status_code, stt_model, response.text[:160])
            last_error = AIProviderError("Transkripsi via Groq gagal.")
            break

    if saw_rate_limit and last_error is None:
        raise AIRateLimitError()
    if isinstance(last_error, AIProviderError):
        raise last_error
    raise AIProviderError("Transkripsi via Groq gagal.")
