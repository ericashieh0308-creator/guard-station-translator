"""Standalone Visitor-to-Guard Gradio demo.

Reuse VisitorToGuard.process() for visitor audio. For typed visitor text,
provide the source language explicitly; speech auto-detects it.
This is a component demo, NOT the final two-screen bidirectional system.


Contributor: Satwika Kancharana (Visitor-to-Guard module).
"""

from __future__ import annotations

import logging
from threading import Lock

import gradio as gr
from visitor_to_guard import VisitorToGuard

LANGUAGE_OPTIONS = {
    "Arabic": "ar",
    "Mandarin Chinese": "zh",
    "English": "en",
    "French": "fr",
    "Russian": "ru",
    "Spanish": "es",
}
_pipeline = None
_pipeline_init_lock = Lock()
logger = logging.getLogger(__name__)

# Never send exception details, machine paths or tracebacks to the browser.
SAFE_ERROR = "Translation could not be completed. Please try again or type your message."


def get_pipeline():
    global _pipeline
    if _pipeline is None:
        with _pipeline_init_lock:
            if _pipeline is None:
                _pipeline = VisitorToGuard(device="auto")
    return _pipeline


def translate_audio(audio_path):
    if not audio_path:
        return "", "", "", "Please record or upload visitor audio."
    try:
        result = get_pipeline().process(audio_path)
        return (
            result["detected_language"],
            result["transcription"],
            result["english_translation"],
            f'{result["total_seconds"]:.2f} s (models already loaded)',
        )
    except Exception:
        logger.exception("Visitor-to-Guard translation failed")
        return "", "", "", SAFE_ERROR


def translate_typed(text, language_name):
    if not text or not text.strip():
        return "", "", "", "Please enter a visitor message."
    try:
        language_code = LANGUAGE_OPTIONS[language_name]
        translated = get_pipeline().translate_to_english(
            text.strip(), language_code
        )
        return language_code, text.strip(), translated, "Typed input"
    except Exception:
        logger.exception("Visitor-to-Guard translation failed")
        return "", "", "", SAFE_ERROR


def build_demo():
    with gr.Blocks(title="Guard Station — Visitor to Guard") as demo:
        gr.Markdown("# Guard Station — Visitor to Guard")
        gr.Markdown(
            "Standalone component demo: visitor speech or typed text → English for guard. "
            "Speech language is detected automatically. Typed messages need a selected language."
        )
        with gr.Tabs():
            with gr.Tab("Speak / Upload"):
                audio_input = gr.Audio(
                    sources=["microphone", "upload"],
                    type="filepath",
                    label="Visitor Audio",
                )
                audio_button = gr.Button("Translate Visitor Audio", variant="primary")
            with gr.Tab("Type"):
                source_language = gr.Dropdown(
                    choices=list(LANGUAGE_OPTIONS),
                    value="Spanish",
                    label="Visitor Input Language",
                )
                typed_input = gr.Textbox(label="Visitor Message", lines=3)
                text_button = gr.Button("Translate Typed Message", variant="primary")

        gr.Markdown("### Guard View")
        detected = gr.Textbox(label="Detected / Selected Language", interactive=False)
        transcript = gr.Textbox(label="Original Message", interactive=False, lines=2)
        english = gr.Textbox(label="English Translation", interactive=False, lines=3)
        status = gr.Textbox(label="Processing Time / Status", interactive=False)

        outputs = [detected, transcript, english, status]
        audio_button.click(translate_audio, inputs=audio_input, outputs=outputs)
        text_button.click(
            translate_typed, inputs=[typed_input, source_language], outputs=outputs
        )
    return demo


if __name__ == "__main__":
    build_demo().launch()
