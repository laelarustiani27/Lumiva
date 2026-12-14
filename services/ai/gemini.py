"""Google Gemini provider (chat, vision, audio transcription, voice translation)."""

import json
import logging
from pathlib import Path

from django.conf import settings

from .exceptions import (
    AIConfigurationError,
    AIConnectionError,
    AIProviderError,
    AIRateLimitError,
    AIValidationError,
)
from .languages import LANGUAGES, LANGUAGE_NAMES, language_name

logger = logging.getLogger("lumiva.ai")

INLINE_AUDIO_LIMIT_BYTES = 18 * 1024 * 1024


def is_configured():
    return bool((settings.GEMINI_API_KEY or "").strip())


def _client():
    api_key = (settings.GEMINI_API_KEY or "").strip()
    if not api_key:
        raise AIConfigurationError()
    from google import genai
    from google.genai import types

    timeout_ms = max(int(getattr(settings, "AI_REQUEST_TIMEOUT", 60)) * 1000, 15000)
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=timeout_ms,
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )


def _candidate_models():
    candidates = []
    primary = (getattr(settings, "GEMINI_MODEL", "") or "").strip()
    fallbacks = getattr(
        settings,
        "GEMINI_FALLBACK_MODELS",
        [
            "gemini-3.6-flash",
            "gemini-3.5-flash",
            "gemini-3.5-flash-lite",
            "gemini-3.1-flash-lite",
        ],
    )
    for model in [primary, *fallbacks]:
        clean = (model or "").strip().removeprefix("models/")
        if clean and clean not in candidates:
            candidates.append(clean)
    return candidates or ["gemini-3.6-flash", "gemini-3.5-flash"]


def _classify_error(exc):
    message = str(exc)
    lowered = message.lower()
    if "api_key" in lowered or "permission_denied" in lowered or "401" in lowered or "403" in lowered:
        return AIProviderError(
            "API key Google Gemini tidak valid atau belum memiliki akses. "
            "Periksa GEMINI_API_KEY di file .env."
        )
    if "429" in lowered or "resource_exhausted" in lowered or "quota" in lowered:
        return AIRateLimitError()
    if (
        "503" in lowered
        or "unavailable" in lowered
        or "504" in lowered
        or "timeout" in lowered
        or "timed out" in lowered
        or "connect" in lowered
        or "getaddrinfo" in lowered
    ):
        return AIConnectionError()
    return AIProviderError(f"Pemrosesan Google Gemini gagal: {message[:180]}")


def _is_retryable_model_error(exc):
    lowered = str(exc).lower()
    return any(
        token in lowered
        for token in (
            "503",
            "unavailable",
            "404",
            "not_found",
            "429",
            "resource_exhausted",
            "timeout",
            "timed out",
        )
    )


def _generate_with_fallback(client, contents, config):
    last_exc = None
    for model_name in _candidate_models():
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=config,
            )
            return response, model_name
        except Exception as exc:  # pragma: no cover - network dependent
            last_exc = exc
            logger.warning("Gemini model %s failed: %s", model_name, exc)
            if _is_retryable_model_error(exc):
                continue
            raise _classify_error(exc) from exc

    raise _classify_error(last_exc) from last_exc


def _content_parts(messages):
    from google.genai import types

    contents = []
    for message in messages:
        role = "model" if message.get("role") == "assistant" else "user"
        text = (message.get("content") or "").strip()
        if not text:
            continue
        contents.append(types.Content(role=role, parts=[types.Part(text=text)]))
    return contents


def chat(messages, system_prompt=None, temperature=0.7, max_tokens=1600):
    from google.genai import types

    client = _client()
    config = types.GenerateContentConfig(
        temperature=temperature,
        max_output_tokens=max_tokens,
        system_instruction=system_prompt or None,
    )
    try:
        response, _model = _generate_with_fallback(
            client, _content_parts(messages), config
        )
        text = (getattr(response, "text", "") or "").strip()
        if not text:
            raise AIProviderError("Gemini mengembalikan respons kosong.")
        return text
    finally:
        client.close()


def _inline_part(path, mime_type, max_bytes=INLINE_AUDIO_LIMIT_BYTES):
    from google.genai import types

    data = Path(path).read_bytes()
    if len(data) > max_bytes:
        raise AIProviderError("Ukuran file melebihi batas unggahan langsung Gemini.")
    return types.Part.from_bytes(data=data, mime_type=mime_type)


def _audio_part(client, path, mime_type):
    file_path = Path(path)
    size = file_path.stat().st_size
    if size == 0:
        raise AIValidationError("File audio kosong dan tidak berisi rekaman.")
    if size <= INLINE_AUDIO_LIMIT_BYTES:
        return _inline_part(path, mime_type), None
    uploaded = client.files.upload(file=str(file_path), config={"mime_type": mime_type})
    return uploaded, uploaded


def _cleanup_uploaded_file(client, uploaded):
    if uploaded is None:
        return
    try:
        client.files.delete(name=uploaded.name)
    except Exception:  # noqa: BLE001
        pass


def vision(path, prompt, mime_type="image/jpeg"):
    from google.genai import types

    client = _client()
    contents = [
        types.Content(
            role="user",
            parts=[_inline_part(path, mime_type), types.Part(text=prompt)],
        )
    ]
    try:
        response, _model = _generate_with_fallback(
            client,
            contents,
            types.GenerateContentConfig(temperature=0.2, max_output_tokens=2000),
        )
        text = (getattr(response, "text", "") or "").strip()
        if not text:
            raise AIProviderError("Gemini tidak mengembalikan teks untuk gambar ini.")
        return text
    finally:
        client.close()


def _normalize_language_code(code, label=""):
    supported = {item_code for item_code, _ in LANGUAGES}
    clean = (code or "").strip()
    if clean in supported:
        return clean
    lowered = clean.lower()
    if lowered.startswith("zh"):
        return "zh-CN"
    short = lowered.split("-")[0]
    if short in supported:
        return short
    label_lower = (label or "").lower()
    for item_code, item_name in LANGUAGES:
        if item_name.lower() in label_lower:
            return item_code
    return clean or "auto"


def _parse_json_response(raw_text):
    text = (raw_text or "").strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    try:
        return json.loads(text)
    except ValueError:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(text[start : end + 1])
            except ValueError:
                pass
    return None


def transcribe_audio_with_language(path, mime_type="audio/mpeg", language_hint="auto"):
    """Transcribe spoken audio verbatim and detect its language using Google Gemini API."""
    from google.genai import types

    client = _client()
    uploaded = None
    hint_name = (
        language_name(language_hint, "")
        if language_hint and language_hint != "auto"
        else ""
    )
    hint_instruction = (
        f"Pengguna memperkirakan bahasa audio adalah {hint_name} ({language_hint}), "
        "namun tetap transkripsikan sesuai bahasa yang benar-benar terdengar.\n"
        if hint_name
        else "Deteksi otomatis bahasa yang digunakan dalam audio.\n"
    )
    supported_list = ", ".join(f"{code}={name}" for code, name in LANGUAGES)
    prompt = (
        "Dengarkan audio ini dengan saksama dan lakukan transkripsi Speech-to-Text.\n"
        f"{hint_instruction}"
        "Aturan wajib:\n"
        "1. Transkripsikan kata demi kata dalam bahasa aslinya sesuai ucapan pengguna.\n"
        "2. Pertahankan makna, istilah, dan kalimat asli tanpa mengarang, menambah, atau mengubah isi ucapan.\n"
        "3. Jika audio tidak berisi ucapan manusia yang jelas, hening, atau hanya noise, set has_speech=false dan transcript=''.\n"
        f"4. Gunakan kode bahasa dari daftar ini jika cocok: {supported_list}.\n"
        "5. Kembalikan HANYA JSON valid dengan format:\n"
        '{"has_speech": true, "detected_language_code": "id", "detected_language": "Indonesia", "transcript": "teks transkripsi"}'
    )

    try:
        audio_part, uploaded = _audio_part(client, path, mime_type)
        contents = [audio_part, prompt]
        config = types.GenerateContentConfig(
            temperature=0.1,
            max_output_tokens=4000,
            response_mime_type="application/json",
        )
        response, model_used = _generate_with_fallback(client, contents, config)
        raw_text = (getattr(response, "text", "") or "").strip()
        if not raw_text:
            raise AIProviderError("Gemini tidak mengembalikan hasil transkripsi.")

        parsed = _parse_json_response(raw_text)
        if not isinstance(parsed, dict):
            # Fallback jika respons bukan JSON terstruktur
            return {
                "transcript": raw_text,
                "detected_language_code": language_hint if language_hint != "auto" else "auto",
                "detected_language": (
                    language_name(language_hint, "Terdeteksi otomatis")
                    if language_hint != "auto"
                    else "Terdeteksi otomatis"
                ),
                "model": model_used,
            }

        has_speech = parsed.get("has_speech", True)
        transcript = (parsed.get("transcript") or "").strip()
        if not has_speech or not transcript:
            raise AIValidationError(
                "Tidak ada ucapan yang terdengar jelas pada audio. "
                "Pastikan mikrofon aktif dan coba rekam ulang atau unggah audio lain."
            )

        detected_code = _normalize_language_code(
            parsed.get("detected_language_code"),
            parsed.get("detected_language", ""),
        )
        detected_name = (
            LANGUAGE_NAMES.get(detected_code)
            or (parsed.get("detected_language") or "").strip()
            or "Terdeteksi otomatis"
        )
        return {
            "transcript": transcript,
            "detected_language_code": detected_code,
            "detected_language": detected_name,
            "model": model_used,
        }
    finally:
        _cleanup_uploaded_file(client, uploaded)
        client.close()


def transcribe(path, mime_type="audio/mpeg", language_hint="auto"):
    """Transcribe audio file to plain text using Google Gemini API."""
    result = transcribe_audio_with_language(
        path, mime_type=mime_type, language_hint=language_hint
    )
    return result["transcript"]


def translate_text(text, source="auto", target="en", tone=""):
    """Translate text accurately using Google Gemini API."""
    from google.genai import types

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

    client = _client()
    try:
        response, _model = _generate_with_fallback(
            client,
            prompt,
            types.GenerateContentConfig(temperature=0.2, max_output_tokens=4000),
        )
        translated = (getattr(response, "text", "") or "").strip()
        if not translated:
            raise AIProviderError("Gemini tidak mengembalikan hasil terjemahan.")
        return translated.strip('"').strip()
    finally:
        client.close()


def voice_translate(path, mime_type="audio/mpeg", source_lang="auto", target_lang="en", tone="natural"):
    """Two-step Gemini pipeline: audio -> verbatim transcript -> target translation."""
    stt = transcribe_audio_with_language(
        path, mime_type=mime_type, language_hint=source_lang
    )
    transcript = stt["transcript"]
    detected_code = stt["detected_language_code"]
    detected_name = stt["detected_language"]

    effective_source = source_lang if source_lang != "auto" else detected_code
    if effective_source == target_lang:
        translated = transcript
    else:
        translated = translate_text(
            transcript,
            source=effective_source if effective_source != "auto" else "auto",
            target=target_lang,
            tone=tone,
        )

    return {
        "transcript": transcript,
        "translation": translated,
        "detected_language_code": detected_code,
        "detected_language": detected_name,
        "source_language": source_lang,
        "target_language": target_lang,
        "target_language_name": language_name(target_lang, target_lang),
        "model": stt["model"],
    }
