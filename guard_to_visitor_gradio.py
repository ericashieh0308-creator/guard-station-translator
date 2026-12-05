"""Launch the standalone Guard-to-Visitor Gradio application locally."""

import gradio as gr

from guard_to_visitor import GuardToVisitor
from guard_to_visitor_gradio_components import CSS, build_station


def create_app(backend=None):
    if backend is None:
        backend = GuardToVisitor(device="auto")
    with gr.Blocks(
        title="Guard Station Translator", analytics_enabled=False,
        delete_cache=(60, 900),
    ) as app:
        build_station(backend)
    return app


if __name__ == "__main__":
    create_app().launch(server_name="127.0.0.1", server_port=7860, share=False, css=CSS)
