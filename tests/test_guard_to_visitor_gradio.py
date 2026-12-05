from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from threading import Event
from unittest import TestCase
from unittest.mock import Mock

from guard_to_visitor import GuardBackendError, SUPPORTED_LANGUAGES
from guard_to_visitor_gradio_components import (
    DEFAULT_LANGUAGE,
    LANGUAGES,
    StationCallbacks,
    StationSession,
    Turn,
    render_history,
    render_visitor,
)


class StationTests(TestCase):
    def setUp(self):
        self.backend = Mock()
        self.backend.transcribe_english.return_value = {
            "transcription": "Welcome to NYU.", "asr_seconds": 0.43, "device": "cpu",
        }
        self.backend.translate_english.side_effect = self.translation
        self.callbacks = StationCallbacks(self.backend)
        self.session = StationSession()

    @staticmethod
    def translation(source, language):
        return {
            "source_text": source,
            "translated_text": source if language == "en" else "Mock result",
            "target_language": language,
            "translation_seconds": 1.25,
            "method": "passthrough" if language == "en" else "model",
            "device": None if language == "en" else "cpu",
        }

    def test_typed_english_and_translation_metrics(self):
        update = self.callbacks.translate("Can I help you?", "en", self.session, 0)
        self.assertEqual(update.turn, Turn("Can I help you?", "Can I help you?", "en"))
        self.assertEqual(update.timing, "1.250 s · passthrough")
        self.backend.transcribe_english.assert_not_called()

    def test_audio_callback_and_asr_metrics(self):
        update = self.callbacks.transcribe("sample.wav", self.session, 0)
        self.backend.transcribe_english.assert_called_once_with("sample.wav")
        self.assertEqual(update.draft, "Welcome to NYU.")
        self.assertEqual(update.timing, "0.430 s · cpu")
        self.backend.translate_english.assert_not_called()

    def test_edit_then_send(self):
        draft = self.callbacks.transcribe("sample.wav", self.session, 0).draft
        edited = draft + " How can I help you?"
        result = self.callbacks.translate(edited, "es", self.session, 0)
        self.backend.translate_english.assert_called_once_with(edited, "es")
        self.assertEqual(result.turn.source, edited)

    def test_language_choices_and_default(self):
        self.assertEqual(set(LANGUAGES), SUPPORTED_LANGUAGES)
        self.assertEqual(DEFAULT_LANGUAGE, "zh")
        for language in LANGUAGES:
            with self.subTest(language=language):
                result = self.callbacks.translate("Welcome.", language, self.session, 0)
                self.assertEqual(result.turn.language, language)
                self.assertIn(LANGUAGES[language], render_visitor(result.turn))

    def test_multiple_turns_preserve_order_and_language(self):
        self.callbacks.translate("First", "es", self.session, 0)
        update = self.callbacks.translate("Second", "fr", self.session, 0)
        self.assertEqual([(t.source, t.language) for t in update.history],
                         [("First", "es"), ("Second", "fr")])
        self.assertIn("1 · Spanish", render_history(update.history))
        self.assertIn("2 · French", render_history(update.history))

    def test_session_isolation(self):
        other = deepcopy(self.session)
        self.callbacks.translate("First", "en", self.session, 0)
        update = self.callbacks.translate("Other", "zh", other, 0)
        self.assertEqual([t.source for t in update.history], ["Other"])
        self.assertEqual([t.source for t in self.session.turns], ["First"])

    def test_clear_keeps_history_and_reset_starts_fresh(self):
        self.callbacks.translate("First", "en", self.session, 0)
        revision = self.callbacks.clear(self.session)
        self.assertEqual(len(self.session.turns), 1)
        self.assertIsNone(self.callbacks.translate("Stale", "en", self.session, 0))
        revision = self.callbacks.clear(self.session, reset=True)
        self.assertEqual(self.session.turns, [])
        self.assertEqual(revision, 2)
        update = self.callbacks.translate("New", DEFAULT_LANGUAGE, self.session, revision)
        self.assertEqual([t.source for t in update.history], ["New"])

    def test_reset_discards_in_flight_translation_and_asr(self):
        for operation in ("translate", "transcribe"):
            with self.subTest(operation=operation):
                session = StationSession()
                entered = Event()
                release = Event()

                def wait_for_reset(*args):
                    entered.set()
                    if not release.wait(5):
                        raise TimeoutError("Test reset did not run")
                    if operation == "translate":
                        return self.translation(*args)
                    return self.backend.transcribe_english.return_value

                if operation == "translate":
                    self.backend.translate_english.side_effect = wait_for_reset
                    args = ("Old", "ar", session, 0)
                else:
                    self.backend.transcribe_english.side_effect = wait_for_reset
                    args = ("sample.wav", session, 0)
                with ThreadPoolExecutor(max_workers=1) as pool:
                    pending = pool.submit(getattr(self.callbacks, operation), *args)
                    try:
                        self.assertTrue(entered.wait(5))
                        self.callbacks.clear(session, reset=True)
                    finally:
                        release.set()
                    self.assertIsNone(pending.result(timeout=5))
                self.assertEqual(session.turns, [])

    def test_missing_inputs_and_unsupported_language(self):
        self.assertIn("Record or upload", self.callbacks.transcribe(None, self.session, 0).status)
        for source in ("   ", None, 123):
            with self.subTest(source=source):
                update = self.callbacks.translate(source, "en", self.session, 0)
                self.assertIn("Enter an English message", update.status)
        for language in ("xx", None, ["en"]):
            with self.subTest(language=language):
                update = self.callbacks.translate("Hello", language, self.session, 0)
                self.assertIn("supported visitor language", update.status)
        self.backend.transcribe_english.assert_not_called()
        self.backend.translate_english.assert_not_called()

    def test_backend_errors_are_actionable_and_preserve_draft_and_history(self):
        self.callbacks.translate("Earlier", "en", self.session, 0)
        self.backend.transcribe_english.side_effect = GuardBackendError(
            "audio_decode_failed", "Upload a readable WAV."
        )
        audio_update = self.callbacks.transcribe("bad.wav", self.session, 0)
        self.assertIsNone(audio_update.draft)
        self.assertEqual(audio_update.status, "Upload a readable WAV.")
        self.backend.translate_english.side_effect = GuardBackendError("inference_failed", "Try again.")
        update = self.callbacks.translate("Editable draft", "ar", self.session, 0)
        self.assertEqual(update.status, "Try again.")
        self.assertIsNone(update.turn)
        self.assertEqual([t.source for t in update.history], ["Earlier"])
        self.backend.translate_english.assert_called_with("Editable draft", "ar")

    def test_html_escapes_user_text_and_renders_arabic_rtl(self):
        turn = Turn('<script>alert("text")</script>', '<img src=x onerror=x> مرحبا', "ar")
        for html in (render_visitor(turn), render_history((turn,))):
            self.assertNotIn("<img", html)
            self.assertNotIn("<script", html)
            self.assertIn("&lt;img", html)
            self.assertIn('lang="ar" dir="rtl"', html)
            self.assertIn("مرحبا", html)
        self.assertIn("&lt;script&gt;", render_history((turn,)))
