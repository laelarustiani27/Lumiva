"""YouTube-to-Text service: subtitle API primary with yt-dlp + Whisper fallback."""

import logging
import re
import shutil
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import llm, speech
from .exceptions import AIProviderError, AIValidationError
from .files import audio_mime_for

logger = logging.getLogger("lumiva.ai")

VIDEO_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{11}$")


def extract_video_id(url):
    raw = (url or "").strip()
    if not raw:
        raise AIValidationError("Masukkan link YouTube terlebih dahulu.")
    if VIDEO_ID_RE.match(raw):
        return raw

    parsed = urlparse(raw)
    host = (parsed.netloc or "").lower().removeprefix("www.")
    if host in {"youtu.be"}:
        vid = parsed.path.strip("/").split("/")[0]
        if VIDEO_ID_RE.match(vid):
            return vid
    if host in {"youtube.com", "m.youtube.com", "music.youtube.com", "youtube-nocookie.com"}:
        if parsed.path == "/watch":
            vid = (parse_qs(parsed.query).get("v") or [""])[0]
            if VIDEO_ID_RE.match(vid):
                return vid
        parts = [p for p in parsed.path.split("/") if p]
        if len(parts) >= 2 and parts[0] in {"shorts", "embed", "live", "v"}:
            if VIDEO_ID_RE.match(parts[1]):
                return parts[1]

    raise AIValidationError("Link YouTube tidak valid. Contoh: https://www.youtube.com/watch?v=...")


def _snippet_text(snippet):
    if isinstance(snippet, dict):
        return (snippet.get("text") or "").strip()
    return (getattr(snippet, "text", "") or "").strip()


def _fetch_subtitles(video_id, language="auto"):
    from youtube_transcript_api import YouTubeTranscriptApi

    api = YouTubeTranscriptApi()
    preferred = []
    if language and language != "auto":
        preferred.append(language)
    for code in ("id", "en"):
        if code not in preferred:
            preferred.append(code)

    transcript_list = api.list(video_id)
    chosen = None
    try:
        chosen = transcript_list.find_transcript(preferred)
    except Exception:  # noqa: BLE001
        for item in transcript_list:
            chosen = item
            break

    if chosen is None:
        return None, ""

    fetched = chosen.fetch()
    lines = [_snippet_text(s) for s in fetched if _snippet_text(s)]
    text = " ".join(lines).strip()
    if not text:
        return None, ""
    return text, getattr(chosen, "language_code", "") or ""


def _transcribe_audio_download(url, language="auto"):
    import yt_dlp

    tmp_dir = tempfile.mkdtemp(prefix="lumiva_yt_")
    try:
        out_tpl = str(Path(tmp_dir) / "audio.%(ext)s")
        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": out_tpl,
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "96",
                }
            ],
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        audio_files = list(Path(tmp_dir).glob("audio.*"))
        if not audio_files:
            raise AIProviderError("Audio dari video YouTube gagal diunduh.")
        audio_path = audio_files[0]
        if audio_path.stat().st_size > 25 * 1024 * 1024:
            raise AIValidationError(
                "Audio video terlalu besar (> 25 MB) untuk transkripsi langsung."
            )
        text = speech.transcribe_audio(
            str(audio_path),
            mime_type=audio_mime_for(str(audio_path)),
            language_hint=None if language == "auto" else language,
        )
        return text
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def transcribe_youtube(url, language="auto", mode="transcript"):
    video_id = extract_video_id(url)
    canonical_url = f"https://www.youtube.com/watch?v={video_id}"

    transcript = ""
    detected_lang = ""
    source = ""

    try:
        sub_text, sub_lang = _fetch_subtitles(video_id, language=language)
        if sub_text:
            transcript = sub_text
            detected_lang = sub_lang
            source = "youtube_subtitles"
    except Exception as exc:  # noqa: BLE001
        logger.info("YouTube subtitle fetch skipped/failed for %s: %s", video_id, exc)

    if not transcript:
        try:
            transcript = _transcribe_audio_download(canonical_url, language=language)
            source = "whisper_audio"
        except AIValidationError:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.warning("YouTube audio transcription failed for %s: %s", video_id, exc)
            raise AIProviderError(
                "Gagal mengambil transkrip dari video YouTube ini. "
                "Pastikan video bersifat publik dan tidak dibatasi."
            ) from exc

    output_text = transcript
    if mode == "summary":
        trimmed = transcript[:12000]
        prompt = (
            "Berikut adalah transkrip dari sebuah video YouTube. "
            "Buatlah ringkasan yang rapi, terstruktur dengan poin-poin utama, "
            "dan tetap akurat sesuai isi transkrip tanpa mengarang informasi.\n\n"
            f"--- TRANSKRIP ---\n{trimmed}"
        )
        summary = llm.complete_text(prompt, temperature=0.4, max_tokens=1800)
        output_text = f"### Ringkasan Video\n\n{summary}\n\n### Transkrip Lengkap\n\n{transcript}"

    return {
        "video_id": video_id,
        "url": canonical_url,
        "source": source,
        "language": detected_lang or language,
        "transcript": transcript,
        "output_text": output_text,
    }
