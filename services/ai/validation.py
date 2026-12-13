"""Upload validation with user-friendly Indonesian messages."""

from pathlib import Path

from django.conf import settings

from .exceptions import AIValidationError

AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".ogg", ".webm", ".flac", ".mp4", ".aac"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}


def validate_text(value, *, label="Teks", min_length=3, required=True):
    text = (value or "").strip()
    if required and len(text) < min_length:
        raise AIValidationError(f"{label} minimal {min_length} karakter.")
    if len(text) > settings.MAX_TEXT_CHARS:
        raise AIValidationError(
            f"{label} terlalu panjang (maksimal {settings.MAX_TEXT_CHARS:,} karakter)."
        )
    return text


def validate_audio(upload):
    if not upload:
        raise AIValidationError("Pilih file audio terlebih dahulu.")
    extension = Path(upload.name).suffix.lower()
    if extension not in AUDIO_EXTENSIONS:
        raise AIValidationError(
            "Format audio harus MP3, WAV, M4A, OGG, WEBM, atau FLAC."
        )
    max_bytes = settings.MAX_AUDIO_MB * 1024 * 1024
    if upload.size > max_bytes:
        raise AIValidationError(
            f"Ukuran audio maksimal {settings.MAX_AUDIO_MB} MB."
        )
    return extension


def validate_image(upload):
    if not upload:
        raise AIValidationError("Pilih file gambar terlebih dahulu.")
    extension = Path(upload.name).suffix.lower()
    if extension not in IMAGE_EXTENSIONS:
        raise AIValidationError("Format gambar harus JPG, PNG, WEBP, GIF, atau BMP.")
    max_bytes = settings.MAX_IMAGE_MB * 1024 * 1024
    if upload.size > max_bytes:
        raise AIValidationError(
            f"Ukuran gambar maksimal {settings.MAX_IMAGE_MB} MB."
        )
    try:
        from PIL import Image

        image = Image.open(upload)
        image.verify()
    except Exception as exc:  # noqa: BLE001
        raise AIValidationError("File tersebut bukan gambar yang valid.") from exc
    finally:
        upload.seek(0)
    return extension
