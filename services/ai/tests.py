import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from services.ai import groq


class GroqTranscriptionTests(SimpleTestCase):
    @patch("services.ai.groq._api_keys", return_value=["test-key"])
    @patch("services.ai.groq.requests.post")
    def test_mandarin_language_uses_whisper_iso_code(self, post, _api_keys):
        post.return_value = Mock(status_code=200, text="你好")
        with tempfile.TemporaryDirectory() as temp_dir:
            audio_path = Path(temp_dir) / "audio.mp3"
            audio_path.write_bytes(b"audio")
            transcript = groq.transcribe(audio_path, language="zh-CN")

        self.assertEqual(transcript, "你好")
        self.assertEqual(post.call_args.kwargs["data"]["language"], "zh")

    @patch("services.ai.groq._api_keys", return_value=["test-key"])
    @patch("services.ai.groq.requests.post")
    def test_auto_language_is_not_sent_as_a_whisper_code(self, post, _api_keys):
        post.return_value = Mock(status_code=200, text="Hello")
        with tempfile.TemporaryDirectory() as temp_dir:
            audio_path = Path(temp_dir) / "audio.mp3"
            audio_path.write_bytes(b"audio")
            transcript = groq.transcribe(audio_path, language="auto")

        self.assertEqual(transcript, "Hello")
        self.assertNotIn("language", post.call_args.kwargs["data"])
