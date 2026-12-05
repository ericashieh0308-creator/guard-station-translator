"""Launch the unified NYU guard station as a local Gradio app."""

import argparse

import gradio as gr

from unified_conversation import (
    AUTO,
    FEEDBACK,
    INITIAL_LANGUAGE,
    LANGUAGES,
    Conversation,
    ConversationController,
    View,
    render_feedback,
    render_history,
)

TITLE = "NYU Guard Station Translator — Multilingual Communication Assistant"
# A response can finish on the server before a reset but reach the browser later.
# Apply snapshots in revision order before touching visible fields.
APPLY_SNAPSHOT = """
(snapshot, currentRevision, outputCount) => {
    if (!snapshot || snapshot[0] < currentRevision) {
        return [...Array.from({ length: outputCount }, () => ({ __type__: "update" })), null];
    }
    return [...snapshot, null];
}
"""
CSS = """
.gradio-container { max-width: 1280px !important; margin: auto !important; }
#station-banner { border-radius: 18px; padding: 1.35rem 1.6rem; background: #57068c; }
#station-banner h1 { color: white; font-size: clamp(1.5rem, 3vw, 2.4rem); margin: 0; }
#station-context { align-items: center; margin-block: .5rem; }
.station-panel { padding: 1rem; border: 1px solid var(--border-color-primary);
                 border-radius: 16px; background: var(--background-fill-primary); min-width: 0; }
.station-panel h2 { margin-block: 0 .2rem; }
.station-history, .station-empty { min-height: 10rem; margin: 0; }
.station-history { max-height: 19rem; overflow-y: auto; list-style: none; padding: .25rem; }
.station-empty { display: grid; place-items: center; text-align: center;
                 background: var(--background-fill-secondary); border-radius: 12px;
                 color: var(--body-text-color-subdued); padding: .75rem; }
.station-history .turn { max-width: 90%; width: fit-content; margin: 0 0 .5rem;
                         padding: .55rem .75rem; border-radius: 12px;
                         background: var(--background-fill-secondary); }
.station-history .turn-guard { border-inline-start: 3px solid #7c3ba8; }
.station-history .turn-visitor { margin-inline-start: auto; border-inline-end: 3px solid #b398c5; }
.station-history .turn-label { font-size: .78rem; font-weight: 700; }
.station-history p { margin: .15rem 0 0; white-space: pre-wrap; overflow-wrap: anywhere; }
#station-feedback p { margin: 0; font-weight: 650; }
#station-feedback { padding: .3rem 0; }
@media (max-width: 620px) {
    #station-banner { padding: 1rem; }
    .station-panel { padding: .7rem; }
}
"""


def _language_status(view: View) -> str:
    if view.language is None:
        return "Auto · awaiting visitor speech"
    suffix = "detected" if view.selection == AUTO else "manual"
    return f"{LANGUAGES[view.language]} · {suffix}"


def _view_values(view: View):
    if view.language is None or not view.history or view.feedback is not None:
        feedback_buttons = (gr.update(visible=False), gr.update(visible=False))
    else:
        _, yes, no, _, _ = FEEDBACK[view.language]
        feedback_buttons = (gr.update(value=yes, visible=True), gr.update(value=no, visible=True))
    return [
        view.revision,
        _language_status(view),
        render_history(view.history, "guard"),
        render_history(view.history, "visitor"),
        render_feedback(view),
        *feedback_buttons,
    ]


def _build_panel(speaker: str):
    guard = speaker == "guard"
    title = "Guard Station" if guard else "Visitor Station"
    with gr.Column(min_width=295, elem_classes="station-panel"):
        gr.Markdown(f"## {title}")
        history = gr.HTML(render_history((), speaker), label=f"{title} conversation")
        audio = gr.Audio(
            label=f"{'Guard' if guard else 'Visitor'} audio",
            type="filepath",
            sources=["microphone", "upload"],
        )
        transcribe = gr.Button("Transcribe Audio")
        draft = gr.Textbox(
            label="English source" if guard else "Visitor source",
            lines=3,
            placeholder="Type a message or edit the transcription",
        )
        with gr.Row():
            send = gr.Button("Send to Visitor" if guard else "Send to Guard", variant="primary")
            clear = gr.Button("Clear Draft")
        status = gr.Textbox(
            label="Guard status" if guard else "Visitor status", interactive=False
        )
        if not guard:
            feedback = gr.HTML("", elem_id="station-feedback")
            with gr.Row():
                yes = gr.Button("Yes", visible=False)
                no = gr.Button("No", visible=False)
            return history, audio, transcribe, draft, send, clear, status, (feedback, yes, no)
    return history, audio, transcribe, draft, send, clear, status, None


def create_app(controller: ConversationController | None = None, *, device: str = "auto"):
    if controller is None:
        controller = ConversationController(device=device)
    with gr.Blocks(title=TITLE, analytics_enabled=False, delete_cache=(60, 900)) as app:
        session = gr.State(Conversation())
        # Browser value captures the revision of a request at queue submission.
        revision = gr.Number(value=0, precision=0, visible=False)
        gr.Markdown(f"# {TITLE}", elem_id="station-banner")

        with gr.Row(elem_id="station-context"):
            language = gr.Dropdown(
                choices=[("Auto", AUTO), *[(name, code) for code, name in LANGUAGES.items()]],
                value=INITIAL_LANGUAGE,
                label="Visitor language",
            )
            language_status = gr.Textbox(value="Chinese · manual", label="Active language", interactive=False)
            reset = gr.Button("Reset Session")

        with gr.Row():
            guard_panel = _build_panel("guard")
            visitor_panel = _build_panel("visitor")
        feedback, yes, no = visitor_panel[-1]
        view_outputs = [revision, language_status, guard_panel[0], visitor_panel[0], feedback, yes, no]

        def bind(event, callback, inputs, outputs, **options):
            packet = gr.JSON(visible=False)
            request = event(callback, inputs, packet, **options)
            request.then(
                fn=None,
                js=f"(snapshot, rev) => ({APPLY_SNAPSHOT})(snapshot, rev, {len(outputs)})",
                inputs=[packet, revision],
                outputs=[*outputs, packet], queue=False,
            )

        def bind_panel(speaker, panel):
            _, audio, transcribe, draft, send, clear, status, _ = panel

            def infer(value, state, submitted_revision, selection, action):
                with state.lock:
                    if selection != state.selection:
                        return None
                update = action(state, submitted_revision, speaker, value)
                if update is None:
                    return None
                new_draft = update.draft if update.draft is not None else gr.skip()
                return [*_view_values(update.view), new_draft, update.status]

            def transcribe_audio(path, state, submitted_revision, selection):
                return infer(path, state, submitted_revision, selection, controller.transcribe)

            def send_text(text, state, submitted_revision, selection):
                return infer(text, state, submitted_revision, selection, controller.send)

            def clear_draft(state):
                return [*_view_values(controller.clear_draft(state, speaker)), None, "", ""]

            bind(
                transcribe.click, transcribe_audio, [audio, session, revision, language], [*view_outputs, draft, status],
                concurrency_id="unified_inference", api_name=f"transcribe_{speaker}",
            )
            bind(
                send.click, send_text, [draft, session, revision, language], [*view_outputs, draft, status],
                concurrency_id="unified_inference", api_name=f"send_{speaker}",
            )
            bind(clear.click, clear_draft, session, [*view_outputs, audio, draft, status], queue=False)

        bind_panel("guard", guard_panel)
        bind_panel("visitor", visitor_panel)

        def change_language(selection, state):
            return _view_values(controller.select_language(state, selection))

        def reset_session(state):
            return [*_view_values(controller.reset(state)), INITIAL_LANGUAGE, None, "", "", None, "", ""]

        def answer(state, submitted_revision, answered):
            view = controller.give_feedback(state, submitted_revision, answered)
            return _view_values(view) if view is not None else None

        def answered_yes(state, submitted_revision):
            return answer(state, submitted_revision, True)

        def answered_no(state, submitted_revision):
            return answer(state, submitted_revision, False)

        bind(language.input, change_language, [language, session], view_outputs, queue=False)
        bind(
            reset.click, reset_session, session,
            [*view_outputs, language, guard_panel[1], guard_panel[3], guard_panel[6],
             visitor_panel[1], visitor_panel[3], visitor_panel[6]],
            queue=False,
        )
        bind(yes.click, answered_yes, [session, revision], view_outputs, queue=False)
        bind(no.click, answered_no, [session, revision], view_outputs, queue=False)
    return app


def main():
    parser = argparse.ArgumentParser(description=TITLE)
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    parser.add_argument("--port", type=int, default=7860)
    options = parser.parse_args()
    create_app(device=options.device).launch(
        server_name="127.0.0.1",
        server_port=options.port,
        share=False,
        show_error=False,
        max_file_size="20mb",
        theme=gr.themes.Soft(primary_hue="purple"),
        css=CSS,
    )


if __name__ == "__main__":
    main()
