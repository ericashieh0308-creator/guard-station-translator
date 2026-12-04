"""Reusable Guard-to-Visitor callbacks and Gradio Blocks components."""

from dataclasses import dataclass
from html import escape
from threading import Lock

from guard_to_visitor import GuardBackendError, SUPPORTED_LANGUAGES

LANGUAGES = {
    "en": "English",
    "zh": "Chinese",
    "es": "Spanish",
    "fr": "French",
    "ru": "Russian",
    "ar": "Arabic",
}
DEFAULT_LANGUAGE = "zh"

CSS = """
.gradio-container { max-width: 1200px !important; margin: auto !important; }
#station-header { border-top: 5px solid #57068c; padding: 0.8rem 0; }
#station-actions { align-items: center; }
.station-language { font-size: 0.9rem; font-weight: 650; margin: 0 0 0.5rem; }
.station-message { font-size: clamp(1.5rem, 3vw, 2.6rem); line-height: 1.4;
    white-space: pre-wrap; overflow-wrap: anywhere; margin: 0; }
.station-turn { border-block-start: 1px solid var(--border-color-primary);
    padding: 0.8rem 0; }
.station-turn p { white-space: pre-wrap; overflow-wrap: anywhere; }
.station-turn h3 { margin: 0 0 0.45rem; }
"""


@dataclass(frozen=True)
class Turn:
    source: str
    translation: str
    language: str


class StationSession:
    """Session-local history and a revision that invalidates pre-reset requests."""

    def __init__(self):
        self.revision = 0
        self.turns: list[Turn] = []
        self.lock = Lock()

    def __deepcopy__(self, memo):
        # Gradio deep-copies the empty State default when attaching a new session.
        with self.lock:
            copy = StationSession()
            copy.revision = self.revision
            copy.turns = self.turns.copy()
            memo[id(self)] = copy
            return copy


@dataclass(frozen=True)
class TranscriptionUpdate:
    status: str
    draft: str | None = None
    timing: str | None = None


@dataclass(frozen=True)
class TranslationUpdate:
    status: str
    turn: Turn | None = None
    history: tuple[Turn, ...] = ()
    timing: str | None = None


class StationCallbacks:
    """Return None when a request belongs to a cleared or reset draft."""

    def __init__(self, backend):
        self.backend = backend

    @staticmethod
    def clear(session: StationSession, *, reset: bool = False) -> int:
        with session.lock:
            session.revision += 1
            if reset:
                session.turns.clear()
            return session.revision

    def transcribe(self, audio_path, session: StationSession, revision: int):
        with session.lock:
            if revision != session.revision:
                return None

        if not audio_path:
            update = TranscriptionUpdate("Record or upload audio before transcribing.")
        else:
            try:
                result = self.backend.transcribe_english(audio_path)
                update = TranscriptionUpdate(
                    "Transcription ready. Review or edit the English draft.",
                    result["transcription"],
                    f'{result["asr_seconds"]:.3f} s · {result["device"]}',
                )
            except GuardBackendError as error:
                update = TranscriptionUpdate(error.message)

        with session.lock:
            return update if revision == session.revision else None

    def translate(self, source, language, session: StationSession, revision: int):
        with session.lock:
            if revision != session.revision:
                return None

        turn = None
        timing = None
        if not isinstance(source, str) or not source.strip():
            status = "Enter an English message or transcribe audio before sending."
        elif not isinstance(language, str) or language not in SUPPORTED_LANGUAGES:
            status = "Select a supported visitor language."
        else:
            try:
                result = self.backend.translate_english(source, language)
                turn = Turn(result["source_text"], result["translated_text"], result["target_language"])
                status = f"Sent in {LANGUAGES[turn.language]}."
                timing = f'{result["translation_seconds"]:.3f} s · {result["method"]}'
                if result["device"]:
                    timing += f' · {result["device"]}'
            except GuardBackendError as error:
                status = error.message

        with session.lock:
            if revision != session.revision:
                return None
            if turn:
                session.turns.append(turn)
            return TranslationUpdate(status, turn, tuple(session.turns), timing)


def render_visitor(turn: Turn | None = None) -> str:
    if turn is None:
        return '<p role="status">Translated messages will appear here.</p>'
    direction = "rtl" if turn.language == "ar" else "auto"
    return (
        '<div role="status">'
        f'<p class="station-language">{escape(LANGUAGES[turn.language])}</p>'
        f'<p class="station-message" lang="{escape(turn.language)}" dir="{direction}">'
        f'{escape(turn.translation)}</p></div>'
    )


def render_history(turns: tuple[Turn, ...] = ()) -> str:
    if not turns:
        return "<p>No messages sent.</p>"
    items = []
    for number, turn in enumerate(turns, 1):
        direction = "rtl" if turn.language == "ar" else "auto"
        items.append(
            '<li class="station-turn">'
            f'<h3>Turn {number} · {escape(LANGUAGES[turn.language])}</h3>'
            f'<p lang="en"><strong>English</strong><br>{escape(turn.source)}</p>'
            f'<p lang="{escape(turn.language)}" dir="{direction}">{escape(turn.translation)}</p>'
            '</li>'
        )
    return "<ol>" + "".join(items) + "</ol>"


def build_station(backend):
    """Build the guard-only interface inside the caller's active Blocks context."""
    import gradio as gr

    callbacks = StationCallbacks(backend)
    session = gr.State(StationSession())
    # Unlike gr.State, this input carries the browser revision from submission time.
    revision = gr.Number(value=0, precision=0, visible=False)
    gr.Markdown("# Guard Station Translator", elem_id="station-header")

    with gr.Row():
        with gr.Column(min_width=300):
            gr.Markdown("## Guard station")
            language = gr.Dropdown(
                label="Visitor language",
                choices=[(label, code) for code, label in LANGUAGES.items()],
                value=DEFAULT_LANGUAGE,
            )
            audio = gr.Audio(label="Record or upload English audio", sources=["microphone", "upload"], type="filepath")
            transcribe = gr.Button("Transcribe Audio")
            draft = gr.Textbox(label="English draft", lines=4, placeholder="Type English here or edit your transcription.")
            with gr.Row(elem_id="station-actions"):
                send = gr.Button("Translate & Send", variant="primary")
                clear = gr.Button("Clear Draft")
            asr_status = gr.Textbox(label="Audio status", interactive=False)
            asr_time = gr.Textbox(label="ASR processing", interactive=False)
        with gr.Column(min_width=300):
            gr.Markdown("## Visitor display")
            visitor = gr.HTML(render_visitor())
            translation_status = gr.Textbox(label="Translation status", interactive=False)
            translation_time = gr.Textbox(label="Translation processing", interactive=False)
    gr.Markdown("## Conversation history")
    history = gr.HTML(render_history())
    reset = gr.Button("Reset Session")

    def transcribe_audio(audio_path, state, submitted_revision):
        update = callbacks.transcribe(audio_path, state, submitted_revision)
        if update is None:
            return gr.skip(), gr.skip(), gr.skip()
        return (
            update.draft if update.draft is not None else gr.skip(),
            update.status,
            update.timing or "",
        )

    def send_translation(source, code, state, submitted_revision):
        update = callbacks.translate(source, code, state, submitted_revision)
        if update is None:
            return gr.skip(), gr.skip(), gr.skip(), gr.skip()
        if update.turn is None:
            return gr.skip(), gr.skip(), update.status, gr.skip()
        return render_visitor(update.turn), render_history(update.history), update.status, update.timing

    def clear_draft(state):
        return callbacks.clear(state), None, "", "", "", ""

    def reset_session(state):
        return (
            callbacks.clear(state, reset=True), None, "", "", "", "",
            DEFAULT_LANGUAGE, render_visitor(), render_history(), "",
        )

    transcribe.click(
        transcribe_audio, [audio, session, revision], [draft, asr_status, asr_time],
        api_name="transcribe_audio", concurrency_id="guard_inference",
    )
    send.click(
        send_translation, [draft, language, session, revision],
        [visitor, history, translation_status, translation_time],
        api_name="send_translation", concurrency_id="guard_inference",
    )
    clear.click(
        clear_draft, [session], [revision, audio, draft, asr_status, asr_time, translation_status],
        queue=False, api_name="clear_draft",
    )
    reset.click(
        reset_session, [session],
        [revision, audio, draft, asr_status, asr_time, translation_status,
         language, visitor, history, translation_time],
        queue=False, api_name="reset_session",
    )
