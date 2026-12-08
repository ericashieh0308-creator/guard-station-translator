from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from threading import Event
from unittest import TestCase
from unittest.mock import Mock

from guard_to_visitor import GuardBackendError
from unified_conversation import (
    AUTO,
    FEEDBACK,
    INITIAL_LANGUAGE,
    LANGUAGES,
    Conversation,
    ConversationController,
    render_feedback,
    render_history,
)


class UnifiedConversationTests(TestCase):
    def setUp(self):
        self.guard = Mock()
        self.visitor = Mock()
        self.guard_factory = Mock(return_value=self.guard)
        self.visitor_factory = Mock(return_value=self.visitor)
        self.controller = ConversationController(
            device="cpu", guard_factory=self.guard_factory, visitor_factory=self.visitor_factory
        )
        self.session = Conversation()
        self.guard.transcribe_english.return_value = {"transcription": "Guard draft", "asr_seconds": 0.1}
        self.guard.translate_english.return_value = {
            "translated_text": "Visitor-facing result", "translation_seconds": 0.2, "method": "model",
        }
        self.visitor.transcribe_visitor.side_effect = self.visitor_result
        self.visitor.translate_to_english.return_value = "Guard-facing result"

    @staticmethod
    def visitor_result(_path, *, language):
        return {"transcription": "Visitor draft", "source_language": language or "es",
                "language_probability": None if language else 0.91, "asr_seconds": 0.2}

    def transcribe(self, speaker):
        return self.controller.transcribe(self.session, self.session.revision, speaker, "clip.wav")

    def send(self, speaker, source):
        return self.controller.send(self.session, self.session.revision, speaker, source)

    def test_initial_chinese_and_guard_edits_before_sending(self):
        self.guard_factory.assert_not_called()
        self.assertEqual(self.transcribe("guard").draft, "Guard draft")
        self.guard.translate_english.assert_not_called()
        sent = self.send("guard", "Edited guard draft")
        self.guard_factory.assert_called_once_with(device="cpu")
        self.guard.translate_english.assert_called_once_with("Edited guard draft", "zh")
        self.assertEqual(sent.view.history[0].source, "Edited guard draft")
        self.assertIsNone(sent.draft)
        self.visitor_factory.assert_not_called()

    def test_visitor_manual_transcription_sends_final_edit_in_strict_mode(self):
        self.assertEqual(self.transcribe("visitor").draft, "Visitor draft")
        self.visitor.transcribe_visitor.assert_called_once_with("clip.wav", language="zh")
        self.visitor.translate_to_english.assert_not_called()
        sent = self.send("visitor", "  修改后的内容  ")
        self.visitor.translate_to_english.assert_called_once_with("  修改后的内容  ", "zh", strict=True)
        self.assertEqual(sent.view.history[0].source, "  修改后的内容  ")
        self.visitor_factory.assert_called_once_with(device="cpu")

    def test_unresolved_auto_blocks_guard_greeting_and_typed_visitor(self):
        self.controller.select_language(self.session, AUTO)
        self.assertEqual(self.transcribe("guard").draft, "Guard draft")
        for speaker in ("guard", "visitor"):
            result = self.send(speaker, "Typed text")
            self.assertIn("Select a visitor language", result.status)
            self.assertEqual(result.view.history, ())
        self.guard.translate_english.assert_not_called()
        self.visitor_factory.assert_not_called()

    def test_auto_detection_binds_language_and_persists(self):
        old = self.controller.select_language(self.session, AUTO).revision
        detected = self.transcribe("visitor")
        self.assertEqual(detected.view.language, "es")
        self.assertGreater(detected.view.revision, old)
        self.visitor.transcribe_visitor.assert_called_once_with("clip.wav", language=None)
        self.send("guard", "Guard reply")
        self.transcribe("visitor")
        self.guard.translate_english.assert_called_once_with("Guard reply", "es")
        self.visitor.transcribe_visitor.assert_called_with("clip.wav", language="es")

    def test_low_confidence_preserves_draft_and_waits_for_manual_language(self):
        self.controller.select_language(self.session, AUTO)
        result = self.visitor_result(None, language=None) | {"language_probability": 0.35}
        self.visitor.transcribe_visitor.side_effect = None
        self.visitor.transcribe_visitor.return_value = result
        update = self.transcribe("visitor")
        self.assertIsNone(update.view.language)
        self.assertEqual(update.draft, "Visitor draft")
        self.assertIn("could not be confirmed", update.status)
        self.controller.select_language(self.session, "es")
        self.send("visitor", "Confirmed draft")
        self.visitor.translate_to_english.assert_called_once_with("Confirmed draft", "es", strict=True)

    def test_manual_switch_revalidates_visitor_draft_and_retains_old_turn_language(self):
        self.send("guard", "Old turn")
        self.transcribe("visitor")
        switched = self.controller.select_language(self.session, "fr")
        self.assertEqual(switched.language, "fr")
        self.assertEqual(switched.history[0].target_language, "zh")
        self.assertIn("another language", self.send("visitor", "Stale draft").status)
        self.visitor.translate_to_english.assert_not_called()
        self.controller.clear_draft(self.session, "visitor")
        self.send("visitor", "Bonjour")
        self.visitor.translate_to_english.assert_called_once_with("Bonjour", "fr", strict=True)

    def test_history_keeps_order_and_displays_both_languages_safely(self):
        self.controller.select_language(self.session, "ar")
        self.guard.translate_english.return_value["translated_text"] = "مرحبًا <img>"
        self.visitor.translate_to_english.return_value = "Visitor in English"
        self.send("guard", "Please <wait>")
        self.send("guard", "Second guard message")
        update = self.send("visitor", "شكراً")
        self.assertEqual([turn.speaker for turn in update.view.history], ["guard", "guard", "visitor"])
        guard_html = render_history(update.view.history, "guard")
        visitor_html = render_history(update.view.history, "visitor")
        self.assertIn("Please &lt;wait&gt;", guard_html)
        self.assertIn("Visitor in English", guard_html)
        self.assertIn("مرحبًا &lt;img&gt;", visitor_html)
        self.assertNotIn("<img>", visitor_html)
        self.assertIn('lang="ar" dir="rtl"', visitor_html)
        self.assertIn("شكراً", visitor_html)

    def test_feedback_localizes_no_then_yes_and_reset(self):
        self.assertEqual(set(FEEDBACK), set(LANGUAGES))
        self.send("guard", "First")
        no = self.controller.give_feedback(self.session, self.session.revision, False)
        self.assertIn(FEEDBACK["zh"][4], render_feedback(no))
        update = self.send("visitor", "Follow-up")
        self.assertIn(FEEDBACK["zh"][0], render_feedback(update.view))
        yes = self.controller.give_feedback(self.session, self.session.revision, True)
        self.assertIn(FEEDBACK["zh"][3], render_feedback(yes))
        self.assertIn("Start a new conversation", self.send("guard", "Another").status)
        self.assertEqual(len(self.session.history), 2)
        reset = self.controller.reset(self.session)
        self.assertEqual((reset.selection, reset.history, reset.feedback), (INITIAL_LANGUAGE, (), None))
        self.assertEqual(render_feedback(reset), "")

    def test_sessions_are_independent_even_with_shared_model_instances(self):
        other = deepcopy(self.session)
        self.send("guard", "Private turn")
        self.controller.select_language(self.session, "ru")
        independent = self.controller.send(other, other.revision, "guard", "Other turn")
        self.assertEqual([turn.source for turn in independent.view.history], ["Other turn"])
        self.assertEqual(independent.view.language, "zh")
        self.assertEqual(len(self.session.history), 1)
        self.guard_factory.assert_called_once_with(device="cpu")

    def test_negative_feedback_invalidates_old_conversation_snapshots(self):
        original = self.send("guard", "First").view
        feedback = self.controller.give_feedback(self.session, original.revision, False)
        self.assertGreater(feedback.revision, original.revision)
        self.assertIsNone(self.controller.give_feedback(self.session, original.revision, True))
        self.assertIsNone(self.controller.send(self.session, original.revision, "guard", "Stale"))
        fresh = self.send("guard", "Follow-up").view
        self.assertEqual([turn.source for turn in fresh.history], ["First", "Follow-up"])
        self.assertIsNone(fresh.feedback)

    def test_delayed_pre_reset_language_does_not_mutate_selection(self):
        submitted = self.session.revision
        reset = self.controller.reset(self.session, reset_revision=0)
        delayed = self.controller.select_language(self.session, "ar", revision=submitted)
        self.assertEqual((delayed.selection, delayed.language), (INITIAL_LANGUAGE, INITIAL_LANGUAGE))
        self.assertEqual(delayed.revision, reset.revision)
        self.assertEqual(delayed.guard_clear_revision, reset.revision)
        self.assertEqual(delayed.visitor_clear_revision, reset.revision)
        self.assertIsNone(self.controller.reset(self.session, reset_revision=0))
        self.assertIsNone(self.controller.clear_draft(self.session, "guard", revision=submitted))
        self.assertEqual(len(self.send("guard", "After reset").view.history), 1)

    def test_stale_selection_after_new_language_reconciles_without_mutation(self):
        change = self.controller.select_language(self.session, "ar", revision=0)
        older = self.controller.select_language(self.session, "es", revision=0)
        self.assertEqual(older.selection, "ar")
        self.assertEqual(older.revision, change.revision)
        self.assertIn("send your draft again", self.controller.send(
            self.session, change.revision, "guard", "Draft retained", selection="es",
        ).status)
        self.assertIn("send your draft again", self.controller.send(
            self.session, 0, "guard", "Queued under previous language", selection="zh",
        ).status)
        self.controller.reset(self.session)
        self.assertIsNone(self.controller.send(
            self.session, change.revision, "guard", "Old session", selection="ar",
        ))
        self.guard_factory.assert_not_called()

    def test_turn_snapshots_have_distinct_sequences_within_one_revision(self):
        first = self.send("guard", "Repeated text").view
        second = self.send("guard", "Repeated text").view
        self.assertEqual(first.revision, second.revision)
        self.assertLess(first.sequence, second.sequence)
        self.assertEqual([turn.source for turn in second.history], ["Repeated text"] * 2)
        self.assertEqual(len(first.history), 1)

    def test_safe_failures_keep_drafts_and_history(self):
        self.assertIn("Enter or transcribe", self.send("guard", "  ").status)
        self.guard.transcribe_english.side_effect = RuntimeError("/private/record.wav")
        failure = self.transcribe("guard")
        self.assertIsNone(failure.draft)
        self.assertNotIn("/private/", failure.status)
        self.guard.translate_english.side_effect = GuardBackendError("source_too_long", "Split the message.")
        self.assertEqual(self.send("guard", "Draft").status, "Split the message.")
        self.visitor.translate_to_english.side_effect = RuntimeError("/private/model")
        failure = self.send("visitor", "Draft")
        self.assertEqual(failure.view.history, ())
        self.assertIsNone(failure.draft)
        self.assertNotIn("/private/", failure.status)

    def test_reset_or_language_change_discards_in_flight_results(self):
        for change in ("reset", "language", "clear"):
            for action in ("send", "transcribe"):
                with self.subTest(change=change, action=action):
                    session = Conversation()
                    entered, release = Event(), Event()
                    operation = getattr(self.controller, action)
                    model_call = self.guard.translate_english if action == "send" else self.guard.transcribe_english

                    def slow(*args):
                        entered.set()
                        if not release.wait(5):
                            raise TimeoutError("Review test did not release inference")
                        return model_call.return_value

                    model_call.side_effect = slow
                    with ThreadPoolExecutor(max_workers=1) as pool:
                        pending = pool.submit(operation, session, 0, "guard", "Old")
                        try:
                            self.assertTrue(entered.wait(5))
                            if change == "reset":
                                self.controller.reset(session)
                            elif change == "language":
                                self.controller.select_language(session, "ru")
                            else:
                                self.controller.clear_draft(session, "guard")
                        finally:
                            release.set()
                        self.assertIsNone(pending.result(timeout=5))
                    self.assertEqual(session.history, [])
                    self.assertIsNone(operation(session, 0, "guard", "Queued old input"))
                    model_call.side_effect = None
