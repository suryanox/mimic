"""Gradio app: Record -> Preview -> Presets -> Generate.

Run with:  python -m mimic.ui.app   (or `mimic ui` once the CLI is wired)
"""

from __future__ import annotations

import gradio as gr


def build() -> gr.Blocks:
    with gr.Blocks(title="mimic") as demo:
        gr.Markdown("# mimic\nClone your own voice.")

        with gr.Tab("Record"):
            gr.Markdown("Read the script below out loud, then submit.")
            script = gr.Textbox(label="Script", lines=12, interactive=False)  # TODO: load from scripts/
            mic = gr.Audio(sources=["microphone"], type="filepath", label="Your recording")
            name = gr.Textbox(label="Preset name")
            create = gr.Button("Create voice")
            status = gr.Markdown()
            _ = (script, mic, name, create, status)  # TODO: wire to selection pipeline

        with gr.Tab("Preview"):
            gr.Markdown("Listen to the clone and check how close it is.")
            sample = gr.Audio(label="Clone sample", interactive=False)
            score = gr.Markdown()
            save = gr.Button("Save as preset")
            _ = (sample, score, save)

        with gr.Tab("Presets"):
            presets = gr.Dataframe(headers=["Name", "Engine", "Similarity"], interactive=False)
            delete = gr.Button("Delete selected")
            _ = (presets, delete)

        with gr.Tab("Generate"):
            preset = gr.Dropdown(label="Preset", choices=[])
            text = gr.Textbox(label="Text to speak", lines=6)
            go = gr.Button("Generate")
            out = gr.Audio(label="Result", interactive=False)
            _ = (preset, text, go, out)

    return demo


def main() -> None:
    build().launch()


if __name__ == "__main__":
    main()
