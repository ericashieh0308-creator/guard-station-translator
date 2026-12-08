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
# A sequence orders snapshots even when their invalidation revision is equal.
# Clear markers carry Reset/Clear Draft effects in every later snapshot.
APPLY_SNAPSHOT = """
(snapshot, currentSequence, guardClear, visitorClear, outputCount) => {
    if (!snapshot || snapshot[0] <= currentSequence) {
        return [...Array.from({ length: outputCount }, () => ({ __type__: "update" })), null];
    }
    const panelOffset = snapshot.length - 6;
    for (const [start, clear, previous] of [
        [panelOffset, snapshot[3], guardClear],
        [panelOffset + 3, snapshot[4], visitorClear]
    ]) {
        if (clear <= previous) continue;
        if (snapshot[start]?.__type__ === "update") snapshot[start] = null;
        if (snapshot[start + 1]?.__type__ === "update") snapshot[start + 1] = "";
        if (snapshot[start + 2]?.__type__ === "update") snapshot[start + 2] = "";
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


def _view_values(view: View, *, speaker=None, draft=None, status=None):
    if view.language is None or not view.history or view.feedback is not None:
        feedback_buttons = (gr.update(visible=False), gr.update(visible=False))
    else:
        _, yes, no, _, _ = FEEDBACK[view.language]
        feedback_buttons = (gr.update(value=yes, visible=True), gr.update(value=no, visible=True))
    return [
        view.sequence,
        view.revision,
        view.reset_revision,
        view.guard_clear_revision,
        view.visitor_clear_revision,
        view.selection,
        _language_status(view),
        render_history(view.history, "guard"),
        render_history(view.history, "visitor"),
        render_feedback(view),
        *feedback_buttons,
        gr.skip(), draft if speaker == "guard" and draft is not None else gr.skip(),
        status if speaker == "guard" else gr.skip(),
        gr.skip(), draft if speaker == "visitor" and draft is not None else gr.skip(),
        status if speaker == "visitor" else gr.skip(),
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
        sequence = gr.Number(value=0, precision=0, visible=False)
        revision = gr.Number(value=0, precision=0, visible=False)
        reset_revision = gr.Number(value=0, precision=0, visible=False)
        guard_clear = gr.Number(value=0, precision=0, visible=False)
        visitor_clear = gr.Number(value=0, precision=0, visible=False)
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
        view_outputs = [
            sequence, revision, reset_revision, guard_clear, visitor_clear, language, language_status,
            guard_panel[0], visitor_panel[0], feedback, yes, no,
            guard_panel[1], guard_panel[3], guard_panel[6], visitor_panel[1], visitor_panel[3], visitor_panel[6],
        ]

        def bind(event, callback, inputs, **options):
            packet = gr.JSON(visible=False)
            request = event(callback, inputs, packet, **options)
            request.then(
                fn=None,
                js=f"(snapshot, seq, guard, visitor) => ({APPLY_SNAPSHOT})(snapshot, seq, guard, visitor, {len(view_outputs)})",
                inputs=[packet, sequence, guard_clear, visitor_clear],
                outputs=[*view_outputs, packet], queue=False,
            )

        def bind_panel(speaker, panel):
            _, audio, transcribe, draft, send, clear, _, _ = panel

            def infer(value, state, submitted_revision, selection, action):
                update = action(state, submitted_revision, speaker, value, selection=selection)
                if update is None:
                    return None
                return _view_values(update.view, speaker=speaker, draft=update.draft, status=update.status)

            def transcribe_audio(path, state, submitted_revision, selection):
                return infer(path, state, submitted_revision, selection, controller.transcribe)

            def send_text(text, state, submitted_revision, selection):
                return infer(text, state, submitted_revision, selection, controller.send)

            def clear_draft(state, submitted_revision):
                view = controller.clear_draft(state, speaker, revision=submitted_revision)
                return _view_values(view) if view is not None else None

            bind(
                transcribe.click, transcribe_audio, [audio, session, revision, language],
                concurrency_id="unified_inference", api_name=f"transcribe_{speaker}",
            )
            bind(
                send.click, send_text, [draft, session, revision, language],
                concurrency_id="unified_inference", api_name=f"send_{speaker}",
                trigger_mode="multiple", show_progress="full", show_progress_on=send,
            )
            bind(clear.click, clear_draft, [session, revision], queue=False)

        bind_panel("guard", guard_panel)
        bind_panel("visitor", visitor_panel)

        def change_language(selection, state, submitted_revision):
            return _view_values(controller.select_language(state, selection, revision=submitted_revision))

        def reset_session(state, submitted_reset_revision):
            view = controller.reset(state, reset_revision=submitted_reset_revision)
            return _view_values(view) if view is not None else None

        def answer(state, submitted_revision, answered):
            view = controller.give_feedback(state, submitted_revision, answered)
            return _view_values(view) if view is not None else None

        def answered_yes(state, submitted_revision):
            return answer(state, submitted_revision, True)

        def answered_no(state, submitted_revision):
            return answer(state, submitted_revision, False)

        bind(language.input, change_language, [language, session, revision], queue=False)
        bind(reset.click, reset_session, [session, reset_revision], queue=False)
        bind(yes.click, answered_yes, [session, revision], queue=False)
        bind(no.click, answered_no, [session, revision], queue=False)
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
