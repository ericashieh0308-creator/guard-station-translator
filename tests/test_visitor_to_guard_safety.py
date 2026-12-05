"""Regression tests for Satwika Kancharana's Visitor-to-Guard component.

Run without downloading model weights:
    python -m unittest discover -s tests -p 'test_visitor_to_guard_safety.py' -v
"""
from __future__ import annotations

import contextlib
import importlib.util
import sys
import threading
import time
import types
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class DummyTensor(dict):
    def to(self, _device):
        return self


class FakeTokenizer:
    """Mutable source language; deliberate delay would expose races without the lock."""

    def __init__(self):
        self.src_lang = "en"

    def __call__(self, text, **kwargs):
        time.sleep(0.012)
        return DummyTensor(source=self.src_lang, text=text)

    def get_lang_id(self, language):
        return language

    def batch_decode(self, tokens, skip_special_tokens=True):
        return tokens


class FakeModel:
    def generate(self, **kwargs):
        return [kwargs["source"] + ":" + kwargs["text"]]


def load_modules():
    fake_torch = types.ModuleType("torch")
    fake_torch.inference_mode = contextlib.nullcontext
    fake_torch.cuda = types.SimpleNamespace(is_available=lambda: False)

    fake_whisper = types.ModuleType("faster_whisper")
    fake_whisper.WhisperModel = object

    fake_transformers = types.ModuleType("transformers")
    fake_transformers.M2M100ForConditionalGeneration = object
    fake_transformers.M2M100Tokenizer = object

    fake_gradio = types.ModuleType("gradio")

    modules = {
        "torch": fake_torch,
        "faster_whisper": fake_whisper,
        "transformers": fake_transformers,
        "gradio": fake_gradio,
    }
    with patch.dict(sys.modules, modules):
        spec = importlib.util.spec_from_file_location(
            "visitor_to_guard_safety_under_test", ROOT / "visitor_to_guard.py"
        )
        backend = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(backend)
        # Gradio module imports visitor_to_guard by name.
        with patch.dict(sys.modules, {"visitor_to_guard": backend}):
            ui_spec = importlib.util.spec_from_file_location(
                "visitor_to_guard_gradio_safety_under_test",
                ROOT / "visitor_to_guard_gradio.py",
            )
            ui = importlib.util.module_from_spec(ui_spec)
            ui_spec.loader.exec_module(ui)
    return backend, ui


class VisitorToGuardSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.backend_module, cls.ui = load_modules()

    def make_backend(self):
        pipeline = self.backend_module.VisitorToGuard.__new__(
            self.backend_module.VisitorToGuard
        )
        pipeline.device = "cpu"
        pipeline._translation_lock = threading.Lock()
        pipeline.tokenizer = FakeTokenizer()
        pipeline.mt_model = FakeModel()
        return pipeline

    def test_concurrent_requests_keep_the_correct_source_language(self):
        pipeline = self.make_backend()
        requests = [
            ("es", "hola"), ("zh", "你好"), ("fr", "bonjour"),
            ("ar", "مرحبا"), ("ru", "привет"),
        ] * 4

        start = threading.Barrier(len(requests))

        def translate(item):
            lang, message = item
            start.wait(timeout=10)
            return pipeline.translate_to_english(message, lang)

        with ThreadPoolExecutor(max_workers=len(requests)) as executor:
            results = list(executor.map(translate, requests))

        self.assertEqual(
            results, [lang + ":" + message for lang, message in requests]
        )

    def test_english_passthrough(self):
        pipeline = self.make_backend()
        self.assertEqual(pipeline.translate_to_english("Hello", "en"), "Hello")

    def test_audio_callback_does_not_leak_exception_path(self):
        private_path = "/private/nyu/student_records/visitor.wav"

        class BrokenPipeline:
            def process(self, _audio):
                raise RuntimeError("bad file " + private_path)

        with patch.object(self.ui, "get_pipeline", return_value=BrokenPipeline()):
            with self.assertLogs(self.ui.logger, level="ERROR"):
                result = self.ui.translate_audio("/tmp/audio.wav")

        self.assertEqual(result[:3], ("", "", ""))
        self.assertEqual(result[3], self.ui.SAFE_ERROR)
        self.assertNotIn(private_path, str(result))
        self.assertNotIn("RuntimeError", str(result))

    def test_typed_callback_does_not_leak_exception_path(self):
        private_path = "/private/guard_station/secrets/token.txt"

        class BrokenPipeline:
            def translate_to_english(self, _text, _language):
                raise FileNotFoundError(private_path)

        with patch.object(self.ui, "get_pipeline", return_value=BrokenPipeline()):
            with self.assertLogs(self.ui.logger, level="ERROR"):
                result = self.ui.translate_typed("Hola", "Spanish")

        self.assertEqual(result[:3], ("", "", ""))
        self.assertEqual(result[3], self.ui.SAFE_ERROR)
        self.assertNotIn(private_path, str(result))
        self.assertNotIn("FileNotFoundError", str(result))

    def test_missing_audio_is_readable(self):
        self.assertEqual(
            self.ui.translate_audio(None)[3],
            "Please record or upload visitor audio.",
        )


if __name__ == "__main__":
    unittest.main()
