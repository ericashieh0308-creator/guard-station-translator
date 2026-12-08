"""Visitor draft and strict translation tests with model doubles."""

from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from test_visitor_to_guard_safety import DummyTensor, load_modules


class VisitorTranscriptionTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.backend, _ = load_modules()

    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.audio_file = Path(folder) / "visitor.wav"
        self.audio_file.write_bytes(b"caller-owned audio fixture")
        visitor = self.backend.VisitorToGuard.__new__(self.backend.VisitorToGuard)
        visitor.device = "cpu"
        visitor._asr_lock = Lock()
        visitor._translation_lock = Lock()
        visitor.asr = Mock()
        visitor.asr.transcribe.return_value = (
            iter([SimpleNamespace(text="  Hola "), SimpleNamespace(text=" "), SimpleNamespace(text=" mundo ")]),
            SimpleNamespace(language="es", language_probability=0.98765),
        )
        visitor.tokenizer = Mock()
        visitor.tokenizer.return_value = DummyTensor(input_ids=SimpleNamespace(shape=(1, 8)))
        visitor.tokenizer.get_lang_id.return_value = 2
        visitor.tokenizer.batch_decode.return_value = [" Hello world. "]
        visitor.mt_model = Mock()
        visitor.mt_model.config.max_position_embeddings = 1024
        visitor.mt_model.generate.return_value = SimpleNamespace(shape=(1, 7))
        self.visitor = visitor

    def assert_error(self, code, callback, *args, **kwargs):
        with self.assertRaises(self.backend.VisitorBackendError) as error:
            callback(*args, **kwargs)
        self.assertEqual(error.exception.code, code)
        self.assertEqual(error.exception.message, str(error.exception))
        return error.exception

    def test_auto_detection_returns_draft_confidence_and_timing_without_translation(self):
        with patch.object(self.backend.time, "perf_counter", side_effect=[1.0, 1.125]):
            result = self.visitor.transcribe_visitor(self.audio_file)
        self.assertEqual(result, {
            "transcription": "Hola mundo",
            "source_language": "es",
            "language_origin": "detected",
            "language_probability": 0.98765,
            "asr_seconds": 0.125,
        })
        self.visitor.asr.transcribe.assert_called_once_with(str(self.audio_file), beam_size=5)
        self.visitor.tokenizer.assert_not_called()
        self.visitor.mt_model.generate.assert_not_called()
        self.assertEqual(self.audio_file.read_bytes(), b"caller-owned audio fixture")

    def test_all_six_manual_overrides_use_explicit_asr_language(self):
        for language in ("en", "zh", "es", "fr", "ru", "ar"):
            with self.subTest(language=language):
                self.visitor.asr.transcribe.return_value = (
                    iter([SimpleNamespace(text="Draft")]),
                    SimpleNamespace(language="es", language_probability=1.0),
                )
                result = self.visitor.transcribe_visitor(str(self.audio_file), language=language)
                self.visitor.asr.transcribe.assert_called_with(
                    str(self.audio_file), beam_size=5, language=language
                )
                self.assertEqual(result["source_language"], language)
                self.assertEqual(result["language_origin"], "manual")
                self.assertIsNone(result["language_probability"])
        self.visitor.mt_model.generate.assert_not_called()

    def test_invalid_manual_language_is_rejected_before_asr(self):
        for language in ("de", "", ["es"]):
            with self.subTest(language=language):
                self.assert_error("unsupported_language", self.visitor.transcribe_visitor,
                                  self.audio_file, language=language)
        self.visitor.asr.transcribe.assert_not_called()

    def test_unsupported_detected_language_suggests_manual_selection(self):
        self.visitor.asr.transcribe.return_value[1].language = "de"
        error = self.assert_error("unsupported_language", self.visitor.transcribe_visitor,
                                  self.audio_file)
        self.assertIn("Select a supported language", str(error))
        self.visitor.mt_model.generate.assert_not_called()

    def test_empty_transcription(self):
        self.visitor.asr.transcribe.return_value = (
            iter([SimpleNamespace(text="  ")]), SimpleNamespace(language="es")
        )
        self.assert_error("empty_transcription", self.visitor.transcribe_visitor, self.audio_file)

    def test_invalid_path_keeps_private_path_out_of_error(self):
        for path in (None, self.audio_file.parent, self.audio_file.with_name("private.wav")):
            with self.subTest(path=path):
                with self.assertRaisesRegex(FileNotFoundError, "^Select an existing visitor audio file\\.$"):
                    self.visitor.transcribe_visitor(path)
        self.visitor.asr.transcribe.assert_not_called()

    def test_asr_errors_during_setup_or_segment_iteration_are_safe(self):
        def failed_segments():
            yield SimpleNamespace(text="partial")
            raise RuntimeError("/private/stream.wav")

        self.visitor.asr.transcribe.side_effect = RuntimeError("/private/decode.wav")
        first = self.assert_error("transcription_failed", self.visitor.transcribe_visitor,
                                  self.audio_file)
        self.visitor.asr.transcribe.side_effect = None
        self.visitor.asr.transcribe.return_value = (failed_segments(), SimpleNamespace(language="es"))
        second = self.assert_error("transcription_failed", self.visitor.transcribe_visitor,
                                   self.audio_file)
        self.assertNotIn("/private/", str(first) + str(second))
        self.assertTrue(first.__suppress_context__ and second.__suppress_context__)

    def test_edited_source_text_is_translated_on_send(self):
        draft = self.visitor.transcribe_visitor(self.audio_file)
        edited = draft["transcription"] + ", por favor."
        result = self.visitor.translate_to_english(edited, draft["source_language"], strict=True)
        self.assertEqual(result, "Hello world.")
        self.assertEqual(self.visitor.tokenizer.src_lang, "es")
        self.visitor.tokenizer.assert_called_once_with(edited, return_tensors="pt", truncation=False)
        self.visitor.mt_model.generate.assert_called_once()

    def test_english_passthrough_avoids_translation_model(self):
        result = self.visitor.translate_to_english("  Hello!  ", "en", strict=True)
        self.assertEqual(result, "  Hello!  ")
        self.visitor.tokenizer.assert_not_called()
        self.visitor.mt_model.generate.assert_not_called()

    def test_strict_translation_rejects_character_and_token_limits(self):
        self.assert_error("source_too_long", self.visitor.translate_to_english,
                          "x" * (self.backend.MAX_SOURCE_CHARACTERS + 1), "es", strict=True)
        self.visitor.tokenizer.assert_not_called()

        self.visitor.tokenizer.return_value["input_ids"].shape = (1, 1025)
        self.assert_error("source_too_long", self.visitor.translate_to_english,
                          "Hola", "es", strict=True)
        self.visitor.mt_model.generate.assert_not_called()

    def test_strict_translation_rejects_generation_at_the_cap(self):
        self.visitor.mt_model.generate.return_value.shape = (1, self.backend.MAX_NEW_TOKENS + 1)
        self.assert_error("translation_too_long", self.visitor.translate_to_english,
                          "Hola", "es", strict=True)
        self.visitor.tokenizer.batch_decode.assert_not_called()

    def test_strict_translation_rejects_empty_output(self):
        self.visitor.tokenizer.batch_decode.return_value = ["  "]
        self.assert_error("empty_translation", self.visitor.translate_to_english,
                          "Hola", "es", strict=True)

    def test_process_keeps_legacy_schema_rounding_and_inference_defaults(self):
        with patch.object(self.backend.time, "perf_counter", side_effect=[1.0, 1.125, 2.0, 2.375]):
            result = self.visitor.process(str(self.audio_file))
        self.assertEqual(result, {
            "detected_language": "es",
            "language_probability": 0.988,
            "transcription": "Hola mundo",
            "english_translation": "Hello world.",
            "asr_seconds": 0.12,
            "translation_seconds": 0.38,
            "total_seconds": 0.5,
        })
        self.visitor.asr.transcribe.assert_called_once_with(str(self.audio_file), beam_size=5)
        self.visitor.tokenizer.assert_called_once_with("Hola mundo", return_tensors="pt", truncation=True)
