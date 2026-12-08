"""Session state and model orchestration for the unified guard station."""

from dataclasses import dataclass
from html import escape
from threading import Lock
from typing import Literal

from guard_to_visitor import GuardBackendError, GuardToVisitor
from guard_to_visitor_gradio_components import LANGUAGES

Speaker = Literal["guard", "visitor"]
INITIAL_LANGUAGE = "zh"
AUTO = "auto"
# Provisional threshold, pending calibration with short and noisy recordings.
MIN_LANGUAGE_PROBABILITY = 0.70
SELECT_LANGUAGE = "Select a visitor language or transcribe visitor speech in Auto first."

FEEDBACK = {
    "en": ("Did you get your answer?", "Yes", "No", "Conversation complete.", "You can continue the conversation."),
    "zh": ("您的问题得到解答了吗？", "是", "否", "对话已结束。", "您可以继续对话。"),
    "es": ("¿Recibió la respuesta que necesitaba?", "Sí", "No", "Conversación finalizada.", "Puede continuar la conversación."),
    "fr": ("Avez-vous obtenu votre réponse ?", "Oui", "Non", "Conversation terminée.", "Vous pouvez poursuivre la conversation."),
    "ru": ("Вы получили ответ на свой вопрос?", "Да", "Нет", "Разговор завершён.", "Вы можете продолжить разговор."),
    "ar": ("هل حصلت على إجابة عن سؤالك؟", "نعم", "لا", "انتهت المحادثة.", "يمكنك متابعة المحادثة."),
}

VISITOR_ERRORS = {
    "unsupported_language": "Choose a supported visitor language and try again.",
    "empty_transcription": "No speech was recognized. Record again or type your message.",
    "empty_source_text": "Enter or transcribe a visitor message.",
    "transcription_failed": "Could not read this recording. Try another file or type your message.",
    "source_too_long": "Split the visitor message into shorter turns.",
    "translation_too_long": "The translation reached its length limit. Split the message into shorter turns.",
    "empty_translation": "Translation returned no text. Try again.",
}


@dataclass(frozen=True)
class Turn:
    speaker: Speaker
    source: str
    translation: str
    source_language: str
    target_language: str


class Conversation:
    """One browser session. The lock covers state transitions, never inference."""

    def __init__(self):
        self.lock = Lock()
        self.revision = 0
        self.sequence = 0
        self.reset_revision = 0
        self.guard_clear_revision = 0
        self.visitor_clear_revision = 0
        self.selection = INITIAL_LANGUAGE
        self.detected_language: str | None = None
        self.visitor_draft_language: str | None = None
        self.history: list[Turn] = []
        self.feedback: bool | None = None

    @property
    def language(self) -> str | None:
        return self.detected_language if self.selection == AUTO else self.selection

    def __deepcopy__(self, memo):
        with self.lock:
            clone = Conversation()
            memo[id(self)] = clone
            clone.revision = self.revision
            clone.sequence = self.sequence
            clone.reset_revision = self.reset_revision
            clone.guard_clear_revision = self.guard_clear_revision
            clone.visitor_clear_revision = self.visitor_clear_revision
            clone.selection = self.selection
            clone.detected_language = self.detected_language
            clone.visitor_draft_language = self.visitor_draft_language
            clone.history = self.history.copy()
            clone.feedback = self.feedback
            return clone


@dataclass(frozen=True)
class View:
    sequence: int
    revision: int
    reset_revision: int
    guard_clear_revision: int
    visitor_clear_revision: int
    selection: str
    language: str | None
    history: tuple[Turn, ...]
    feedback: bool | None


@dataclass(frozen=True)
class Update:
    view: View
    status: str
    draft: str | None = None


def _view(session: Conversation) -> View:
    # Called under the session lock. Several successful turns can share a revision.
    session.sequence += 1
    return View(
        session.sequence, session.revision, session.reset_revision,
        session.guard_clear_revision, session.visitor_clear_revision,
        session.selection, session.language, tuple(session.history), session.feedback,
    )


class ConversationController:
    """Reuse model instances per app and keep their work outside the session lock."""

    def __init__(self, *, device="auto", guard_factory=None, visitor_factory=None):
        self.device = device
        self._guard_factory = guard_factory if guard_factory is not None else GuardToVisitor
        self._visitor_factory = visitor_factory if visitor_factory is not None else self._new_visitor
        self._guard = None
        self._visitor = None
        # One worker-wide lock bounds resource use and protects first-use initialization.
        self._inference_lock = Lock()

    @staticmethod
    def _new_visitor(*, device):
        from visitor_to_guard import VisitorToGuard
        return VisitorToGuard(device=device)

    def _guard_backend(self):
        if self._guard is None:
            self._guard = self._guard_factory(device=self.device)
        return self._guard

    def _visitor_backend(self):
        if self._visitor is None:
            self._visitor = self._visitor_factory(device=self.device)
        return self._visitor

    @staticmethod
    def select_language(session: Conversation, selection: str, *, revision: int | None = None) -> View:
        with session.lock:
            if revision is not None and revision != session.revision:
                # Reconcile the browser dropdown without applying the old choice.
                return _view(session)
            if isinstance(selection, str) and (selection == AUTO or selection in LANGUAGES) and selection != session.selection:
                session.selection = selection
                session.detected_language = None
                session.revision += 1
            return _view(session)

    @staticmethod
    def clear_draft(session: Conversation, speaker: Speaker, *, revision: int | None = None) -> View | None:
        with session.lock:
            if revision is not None and revision != session.revision:
                return None
            session.revision += 1
            if speaker == "visitor":
                session.visitor_draft_language = None
                session.visitor_clear_revision = session.revision
            else:
                session.guard_clear_revision = session.revision
            return _view(session)

    @staticmethod
    def reset(session: Conversation, *, reset_revision: int | None = None) -> View | None:
        with session.lock:
            if reset_revision is not None and reset_revision != session.reset_revision:
                return None
            session.revision += 1
            session.reset_revision = session.revision
            session.guard_clear_revision = session.revision
            session.visitor_clear_revision = session.revision
            session.selection = INITIAL_LANGUAGE
            session.detected_language = None
            session.visitor_draft_language = None
            session.history.clear()
            session.feedback = None
            return _view(session)

    @staticmethod
    def give_feedback(session: Conversation, revision: int, answered: bool) -> View | None:
        with session.lock:
            if revision != session.revision or session.feedback is True or not session.history or not session.language:
                return None
            session.feedback = answered
            session.revision += 1
            return _view(session)

    @staticmethod
    def _failure(session, revision, message):
        with session.lock:
            if session.revision != revision:
                return None
            return Update(_view(session), message)

    @staticmethod
    def _error_message(error, fallback):
        if isinstance(error, GuardBackendError):
            return error.message
        return VISITOR_ERRORS.get(getattr(error, "code", None), fallback)

    def transcribe(
        self, session: Conversation, revision: int, speaker: Speaker, audio_path, *, selection: str | None = None,
    ) -> Update | None:
        with session.lock:
            if revision != session.revision:
                return None
            if selection is not None and selection != session.selection:
                return Update(_view(session), "The language selection changed. Check the selector, then transcribe again.")
            if session.feedback is True:
                return Update(_view(session), "Start a new conversation before transcribing.")
            language = session.language
        if not audio_path:
            return self._failure(session, revision, "Record or upload audio first.")

        try:
            with self._inference_lock:
                with session.lock:
                    if revision != session.revision:
                        return None
                if speaker == "guard":
                    result = self._guard_backend().transcribe_english(audio_path)
                else:
                    result = self._visitor_backend().transcribe_visitor(audio_path, language=language)
        except Exception as error:
            message = self._error_message(error, "Could not transcribe the audio. Try another recording or type your message.")
            return self._failure(session, revision, message)

        with session.lock:
            if revision != session.revision:
                return None
            draft = result["transcription"]
            if not draft.strip():
                return Update(_view(session), "No speech was recognized. Record again or type your message.")
            if speaker == "visitor":
                source = result["source_language"]
                session.visitor_draft_language = source
                if language is None:
                    probability = result["language_probability"]
                    if source not in LANGUAGES or probability is None or not MIN_LANGUAGE_PROBABILITY <= probability <= 1:
                        return Update(_view(session), "The language could not be confirmed. Select the visitor language before sending.", draft)
                    session.detected_language = source
                    session.revision += 1
            return Update(
                _view(session), f'Transcription ready · ASR {result["asr_seconds"]:.3f} s. Edit the draft, then send.', draft
            )

    def send(
        self, session: Conversation, revision: int, speaker: Speaker, text: str, *, selection: str | None = None,
    ) -> Update | None:
        with session.lock:
            cleared = session.guard_clear_revision if speaker == "guard" else session.visitor_clear_revision
            if revision >= cleared and selection is not None and selection != session.selection:
                return Update(_view(session), "The language selection changed. Check the selector, then send your draft again.")
            if revision != session.revision:
                return None
            if session.feedback is True:
                return Update(_view(session), "Start a new conversation before sending.")
            if not isinstance(text, str) or not text.strip():
                return Update(_view(session), "Enter or transcribe a message first.")
            language = session.language
            if language is None:
                return Update(_view(session), SELECT_LANGUAGE)
            if speaker == "visitor" and session.visitor_draft_language not in (None, language):
                return Update(_view(session), "This draft was transcribed in another language. Transcribe again or clear it before typing in the new language.")

        submitted = text
        try:
            with self._inference_lock:
                with session.lock:
                    if revision != session.revision:
                        return None
                if speaker == "guard":
                    result = self._guard_backend().translate_english(submitted, language)
                    turn = Turn(speaker, submitted, result["translated_text"], "en", language)
                    status = f'Sent · translation {result["translation_seconds"]:.3f} s · {result["method"]}'
                else:
                    translated = self._visitor_backend().translate_to_english(submitted, language, strict=True)
                    turn = Turn(speaker, submitted, translated, language, "en")
                    status = "Sent to guard."
        except Exception as error:
            message = self._error_message(error, "Could not translate the message. Try again or use a shorter draft.")
            return self._failure(session, revision, message)

        with session.lock:
            if revision != session.revision:
                return None
            if not turn.translation.strip():
                return Update(_view(session), "Translation returned no text. Try again.")
            session.history.append(turn)
            if session.feedback is False:
                session.feedback = None
            return Update(_view(session), status)


def render_history(history: tuple[Turn, ...], panel: Speaker) -> str:
    if not history:
        return '<p class="station-empty">Messages appear here as the conversation starts.</p>'
    items = []
    for turn in history:
        original = turn.speaker == panel
        text = turn.source if original else turn.translation
        language = turn.source_language if original else turn.target_language
        label = "Guard" if turn.speaker == "guard" else "Visitor"
        direction = "rtl" if language == "ar" else "auto"
        items.append(
            f'<li class="turn turn-{turn.speaker}">'
            f'<span class="turn-label">{label} · {escape(LANGUAGES[language])}</span>'
            f'<p lang="{escape(language)}" dir="{direction}">{escape(text)}</p></li>'
        )
    return '<ol class="station-history">' + "".join(items) + "</ol>"


def render_feedback(view: View) -> str:
    if view.language is None or not view.history:
        return ""
    prompt, _, _, complete, continue_message = FEEDBACK[view.language]
    message = {True: complete, False: continue_message, None: prompt}[view.feedback]
    direction = "rtl" if view.language == "ar" else "auto"
    return f'<p lang="{escape(view.language)}" dir="{direction}" role="status">{escape(message)}</p>'
