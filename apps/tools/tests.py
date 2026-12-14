import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

from apps.tools.views import _run_stt_tool


class AudioTranslationTests(SimpleTestCase):
    @patch("apps.tools.views.translation.translate_text", return_value="こんにちは")
    @patch("apps.tools.views.speech.transcribe_audio", return_value="Halo, hello.")
    @patch("apps.tools.views._temp_upload")
    @patch("apps.tools.views.validate_audio", return_value="mp3")
    def test_audio_transcript_is_translated_to_selected_target(
        self, _validate_audio, temp_upload, _transcribe, translate
    ):
        upload = SimpleNamespace(name="sample.mp3")
        request = SimpleNamespace(
            FILES={"audio": upload},
            POST={"language": "id", "target_language": "ja"},
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            audio_path = Path(temp_dir) / "sample.mp3"
            audio_path.write_bytes(b"audio")
            temp_upload.return_value = str(audio_path)

            result = _run_stt_tool({"slug": "audio-to-text"}, request)

        self.assertEqual(result["output_text"], "こんにちは")
        translate.assert_called_once_with(
            "Halo, hello.", source="id", target="ja"
        )
        self.assertEqual(result["metadata"]["target_language"], "ja")

    @patch("apps.tools.views.translation.translate_text", return_value="Halo semuanya.")
    @patch("apps.tools.views.speech.transcribe_audio", return_value="Halo everyone.")
    @patch("apps.tools.views._temp_upload")
    @patch("apps.tools.views.validate_audio", return_value="mp3")
    def test_same_source_and_target_still_normalizes_mixed_transcript(
        self, _validate_audio, temp_upload, _transcribe, translate
    ):
        upload = SimpleNamespace(name="sample.mp3")
        request = SimpleNamespace(
            FILES={"audio": upload},
            POST={"language": "id", "target_language": "id"},
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            audio_path = Path(temp_dir) / "sample.mp3"
            audio_path.write_bytes(b"audio")
            temp_upload.return_value = str(audio_path)

            result = _run_stt_tool({"slug": "audio-to-text"}, request)

        self.assertEqual(result["output_text"], "Halo semuanya.")
        translate.assert_called_once_with(
            "Halo everyone.", source="auto", target="id"
        )
