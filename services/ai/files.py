"""MIME helpers for uploads and generated files."""

AUDIO_MIME = {
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".m4a": "audio/mp4",
    ".mp4": "audio/mp4",
    ".ogg": "audio/ogg",
    ".webm": "audio/webm",
    ".flac": "audio/flac",
    ".aac": "audio/aac",
}

IMAGE_MIME = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".bmp": "image/bmp",
}


def audio_mime_for(path):
    from pathlib import Path

    return AUDIO_MIME.get(Path(path).suffix.lower(), "audio/mpeg")


def image_mime_for(path):
    from pathlib import Path

    return IMAGE_MIME.get(Path(path).suffix.lower(), "image/jpeg")
