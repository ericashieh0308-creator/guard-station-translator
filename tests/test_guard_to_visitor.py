import json
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

from approved_translations import TRANSLATION_LIBRARY
from guard_to_visitor import MAX_NEW_TOKENS, MAX_SOURCE_CHARACTERS, GuardBackendError, GuardToVisitor


DEMO_MESSAGES = (
    "Hello, welcome to NYU. How may I help you today?",
    "May I see your photo ID and appointment confirmation?",
    "Please check in at the front desk and wait for further instructions.",
    "Your appointment has been confirmed. Please take the elevator to the third floor.",
)


class GuardToVisitorTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(directory) / "caller provided.wav"
        self.path.write_bytes(b"caller-owned fixture")
        self.torch = Mock()
        self.torch.cuda.is_available.return_value = False
        self.torch.inference_mode.side_effect = nullcontext
        self.whisper = Mock()
        self.audio = self.whisper.load_audio.return_value
        self.audio.any.return_value = True
        self.asr = self.whisper.load_model.return_value
        self.asr.eval.return_value = self.asr
        self.asr.transcribe.return_value = {"text": " Welcome to NYU. "}
        self.transformers = Mock()
        self.tokenizer = self.transformers.M2M100Tokenizer.from_pretrained.return_value
        self.tokenizer.get_lang_id.side_effect = {"zh": 1, "es": 2, "fr": 3, "ru": 4, "ar": 5}.__getitem__
        self.inputs = MagicMock()
        self.inputs.keys.return_value = ["input_ids"]
        self.inputs["input_ids"].shape = (1, 12)
        self.inputs.to.return_value = self.inputs
        self.tokenizer.return_value = self.inputs
        self.tokenizer.batch_decode.return_value = ["يرجى الانتظار هنا."]
        self.model = self.transformers.M2M100ForConditionalGeneration.from_pretrained.return_value
        self.model.to.return_value = self.model
        self.model.eval.return_value = self.model
        self.model.config.max_position_embeddings = 1024
        self.model.generate.return_value.shape = (1, 12)
        self.enterContext(patch.dict(sys.modules, {
            "torch": self.torch, "whisper": self.whisper, "transformers": self.transformers,
        }))
        self.backend = GuardToVisitor()

    def assert_error(self, code, operation, *args):
        with self.assertRaises(GuardBackendError) as caught:
            operation(*args)
        self.assertEqual(caught.exception.code, code)
        self.assertEqual(str(caught.exception), caught.exception.message)
        self.assertNotIn(str(self.path), str(caught.exception))
        return caught.exception

    def test_import_and_construction_do_not_import_models(self):
        check = """
import sys
import guard_to_visitor
guard_to_visitor.GuardToVisitor()
guard_to_visitor.GuardToVisitor('cpu')
assert not {'whisper', 'transformers', 'torch'} & sys.modules.keys()
"""
        subprocess.run([sys.executable, "-B", "-c", check], check=True)

    def test_transcribes_supplied_path_and_reuses_whisper(self):
        self.whisper.load_model.assert_not_called()
        with patch("guard_to_visitor.perf_counter", side_effect=[2.0, 2.75]):
            result = self.backend.transcribe_english(self.path)
        self.assertEqual(result, {
            "transcription": "Welcome to NYU.",
            "source_language": "en",
            "asr_seconds": 0.75,
            "device": "cpu",
        })
        self.assertEqual(result, json.loads(json.dumps(result)))
        self.backend.transcribe_english(str(self.path))
        self.whisper.load_model.assert_called_once_with("tiny", device="cpu")
        self.asr.eval.assert_called_once()
        self.whisper.load_audio.assert_called_with(str(self.path))
        self.asr.transcribe.assert_called_with(self.audio, language="en", task="transcribe", fp16=False)
        self.transformers.M2M100Tokenizer.from_pretrained.assert_not_called()
        self.assertEqual(self.path.read_bytes(), b"caller-owned fixture")

    def test_typed_text_uses_translation_only_and_preserves_arabic(self):
        with patch("guard_to_visitor.perf_counter", side_effect=[1.0, 2.0, 2.25]):
            result = self.backend.translate_english("Please wait here.", "ar")
        self.assertEqual(result, {
            "source_text": "Please wait here.",
            "translated_text": "يرجى الانتظار هنا.",
            "source_language": "en",
            "target_language": "ar",
            "method": "model",
            "translation_seconds": 0.25,
            "device": "cpu",
        })
        self.assertEqual(result, json.loads(json.dumps(result, ensure_ascii=False)))
        self.whisper.load_audio.assert_not_called()
        self.whisper.load_model.assert_not_called()
        self.model.to.assert_called_once_with("cpu")
        self.inputs.to.assert_called_once_with("cpu")
        self.model.eval.assert_called_once()
        self.torch.inference_mode.assert_called_once()

    def test_all_languages_and_translation_reuse(self):
        for language in ("en", "zh", "es", "fr", "ru", "ar"):
            with self.subTest(language=language):
                result = self.backend.translate_english("A new message.", language)
                self.assertEqual(result["target_language"], language)
                if language != "en":
                    self.assertEqual(result["method"], "model")
                    self.assertEqual(self.model.generate.call_args.kwargs["forced_bos_token_id"],
                                     self.tokenizer.get_lang_id(language))
        self.transformers.M2M100ForConditionalGeneration.from_pretrained.assert_called_once_with(
            "facebook/m2m100_418M"
        )
        self.transformers.M2M100Tokenizer.from_pretrained.assert_called_once_with("facebook/m2m100_418M")
        self.assertEqual(self.tokenizer.src_lang, "en")

    def test_demo_messages_flow_through_both_input_paths(self):
        for message in DEMO_MESSAGES:
            with self.subTest(message=message):
                typed = self.backend.translate_english(message, "zh")
                self.assertEqual(typed["source_text"], message)
                self.tokenizer.assert_called_with(message, return_tensors="pt", truncation=False)
                self.asr.transcribe.return_value = {"text": message}
                draft = self.backend.transcribe_english(self.path)["transcription"]
                edited = draft + " Thank you."
                voice = self.backend.translate_english(edited, "zh")
                self.assertEqual(voice["source_text"], edited)
                self.tokenizer.assert_called_with(edited, return_tensors="pt", truncation=False)

    def test_english_passthrough_loads_no_models(self):
        source = "  NYU’s front desk.  "
        result = self.backend.translate_english(source, "en")
        self.assertEqual(result["translated_text"], source)
        self.assertEqual(result["method"], "passthrough")
        self.assertIsNone(result["device"])
        self.assertGreaterEqual(result["translation_seconds"], 0)
        self.whisper.load_model.assert_not_called()
        self.transformers.M2M100Tokenizer.from_pretrained.assert_not_called()

    def test_approved_match_uses_library_and_unapproved_candidate_uses_model(self):
        source = "Please check in at the front desk."
        with patch.dict("approved_translations.TRANSLATION_APPROVAL", {source: {"zh": True}}):
            approved = self.backend.translate_english(source, "zh")
            self.assertEqual(approved["method"], "approved_phrase")
            self.assertEqual(approved["translated_text"], TRANSLATION_LIBRARY[source]["zh"])
            self.assertIsNone(approved["device"])
            self.transformers.M2M100Tokenizer.from_pretrained.assert_not_called()
            self.assertEqual(self.backend.translate_english(source + " ", "zh")["method"], "model")
        self.assertEqual(self.backend.translate_english(source, "zh")["method"], "model")
        self.tokenizer.assert_called_with(source, return_tensors="pt", truncation=False)

    def test_invalid_audio_is_rejected_before_model_load(self):
        for path in (None, "", self.path.parent, self.path.with_suffix(".missing")):
            with self.subTest(path=path):
                self.assert_error("invalid_audio_path", self.backend.transcribe_english, path)
        self.whisper.load_model.assert_not_called()

    def test_decode_failure_has_safe_message(self):
        self.whisper.load_audio.side_effect = RuntimeError(f"FFmpeg failed on {self.path}")
        error = self.assert_error("audio_decode_failed", self.backend.transcribe_english, self.path)
        self.assertTrue(error.__suppress_context__)
        self.whisper.load_model.assert_not_called()

    def test_silent_audio_and_empty_transcription(self):
        self.audio.any.return_value = False
        self.assert_error("no_speech", self.backend.transcribe_english, self.path)
        self.whisper.load_model.assert_not_called()
        self.audio.any.return_value = True
        self.asr.transcribe.return_value = {"text": "  "}
        self.assert_error("no_speech", self.backend.transcribe_english, self.path)

    def test_invalid_translation_inputs(self):
        for source in ("", "  ", None):
            self.assert_error("empty_source_text", self.backend.translate_english, source, "zh")
        for language in ("de", "ZH", None, []):
            self.assert_error("unsupported_language", self.backend.translate_english, "Hello", language)
        self.assert_error("source_too_long", self.backend.translate_english,
                          "x" * (MAX_SOURCE_CHARACTERS + 1), "zh")
        self.transformers.M2M100Tokenizer.from_pretrained.assert_not_called()

    def test_model_limits_reject_instead_of_truncating(self):
        self.inputs["input_ids"].shape = (1, 1025)
        self.assert_error("source_too_long", self.backend.translate_english, "Hello", "zh")
        self.model.generate.assert_not_called()
        self.inputs["input_ids"].shape = (1, 12)
        self.model.generate.return_value.shape = (1, MAX_NEW_TOKENS + 1)
        self.assert_error("translation_too_long", self.backend.translate_english, "Hello", "zh")
        self.tokenizer.batch_decode.assert_not_called()

    def test_cuda_validation_and_timing(self):
        self.assert_error("invalid_device", GuardToVisitor, "gpu")
        self.assert_error("device_unavailable", GuardToVisitor, "cuda")
        self.torch.cuda.is_available.return_value = True
        backend = GuardToVisitor("cuda")
        self.assertEqual(backend.translate_english("Hello", "zh")["device"], "cuda")
        self.assertEqual(backend.transcribe_english(self.path)["device"], "cuda")
        self.model.to.assert_called_with("cuda")
        self.inputs.to.assert_called_with("cuda")
        self.assertEqual(self.torch.cuda.synchronize.call_count, 4)
        self.torch.cuda.synchronize.assert_called_with("cuda")

    def test_model_loading_failures_can_be_retried(self):
        self.whisper.load_model.side_effect = RuntimeError(str(self.path))
        self.assert_error("model_load_failed", self.backend.transcribe_english, self.path)
        self.whisper.load_model.side_effect = None
        self.backend.transcribe_english(self.path)
        self.transformers.M2M100ForConditionalGeneration.from_pretrained.side_effect = RuntimeError("secret")
        error = self.assert_error("model_load_failed", self.backend.translate_english, "Hello", "zh")
        self.assertNotIn("secret", str(error))
        self.transformers.M2M100ForConditionalGeneration.from_pretrained.side_effect = None
        self.backend.translate_english("Hello", "zh")

    def test_inference_failures_and_empty_translation(self):
        self.asr.transcribe.side_effect = RuntimeError(str(self.path))
        self.assert_error("inference_failed", self.backend.transcribe_english, self.path)
        generation = self.model.generate.return_value
        self.model.generate.side_effect = [RuntimeError("private input"), generation]
        error = self.assert_error("inference_failed", self.backend.translate_english, "Hello", "zh")
        self.assertNotIn("private input", str(error))
        self.tokenizer.batch_decode.return_value = ["  "]
        self.assert_error("empty_translation", self.backend.translate_english, "Hello", "zh")

    def test_concurrent_requests_serialize_tokenizer_and_inference(self):
        first_inference = Event()
        second_started = Event()
        second_tokenized = Event()
        release = Event()
        generation = self.model.generate.return_value

        def generate(**kwargs):
            if kwargs["forced_bos_token_id"] == 1:
                first_inference.set()
                if not release.wait(timeout=5):
                    raise RuntimeError("Timed out waiting for the test")
            return generation

        def tokenize(text, **kwargs):
            if text == "Second":
                second_tokenized.set()
            return self.inputs

        def translate_second():
            second_started.set()
            return self.backend.translate_english("Second", "ar")

        self.model.generate.side_effect = generate
        self.tokenizer.side_effect = tokenize
        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(self.backend.translate_english, "First", "zh")
            try:
                self.assertTrue(first_inference.wait(timeout=5))
                second = executor.submit(translate_second)
                self.assertTrue(second_started.wait(timeout=5))
                self.assertFalse(second_tokenized.wait(timeout=0.2))
            finally:
                release.set()
            self.assertEqual(first.result(timeout=5)["target_language"], "zh")
            self.assertEqual(second.result(timeout=5)["target_language"], "ar")
        self.transformers.M2M100Tokenizer.from_pretrained.assert_called_once()
