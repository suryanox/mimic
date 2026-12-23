"""Gradio app: one page to speak with a saved voice, or create a new one.

Run:  make run     (or: python -m mimic.ui.app)

Gradio 6: theme and css go to launch(), not gr.Blocks().
"""

from __future__ import annotations

import html
import threading
import time
from pathlib import Path

import gradio as gr

from mimic import paths
from mimic.pipeline import BuildResult, build_voice, generate
from mimic.presets.store import PresetStore
from mimic.ui.theme import THEME

STORE = PresetStore()
CSS = (Path(__file__).parent / "style.css").read_text()
_engine = None


def get_engine():
    """Load the engine once; the model itself loads on first use."""
    global _engine
    if _engine is None:
        from mimic.engines.omnivoice import OmniVoiceEngine

        _engine = OmniVoiceEngine()
    return _engine


# ---- Progress ----------------------------------------------------------------------------


def _status(message: str, started: float, fraction: float | None) -> str:
    width = "100" if fraction is None else f"{fraction * 100:.0f}"
    pulse = " pulse" if fraction is None else ""
    percent = "" if fraction is None else f"{width}% · "
    return (
        f'<div class="status"><div class="row"><span>{html.escape(message)}</span>'
        f"<span>{percent}{time.time() - started:.0f}s</span></div>"
        f'<div class="track"><div class="fill{pulse}" style="width:{width}%"></div></div></div>'
    )


def _run(work, message: str, fraction: float | None = None):
    """Run `work(report)` in a thread, yielding status HTML until it finishes.

    Yields (status, None) while running, then ("", result).
    """
    state = {"message": message, "fraction": fraction}
    out: dict = {}

    def report(frac: float, msg: str) -> None:
        state.update(message=msg, fraction=frac)

    def target() -> None:
        try:
            out["result"] = work(report)
        except Exception as exc:  # noqa: BLE001 - shown to the user below
            out["error"] = exc

    started = time.time()
    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    while thread.is_alive():
        yield _status(state["message"], started, state["fraction"]), None
        thread.join(0.5)
    if "error" in out:
        raise gr.Error(str(out["error"])) from out["error"]
    yield "", out["result"]


# ---- Views -------------------------------------------------------------------------------


def _script() -> str:
    if paths.SCRIPT.exists():
        return paths.SCRIPT.read_text()
    return "Read a few paragraphs out loud for about two and a half minutes."


def _result_html(r: BuildResult) -> str:
    norm = r.scores.extra.get("similarity_normalized")
    match = f"{norm * 100:.0f}% match" if norm is not None else "Match unavailable"
    notes = "".join(f'<div class="note">{html.escape(w)}</div>' for w in r.warnings)
    return (
        f'<div class="result"><b>{match}</b> · {r.scores.wer:.0%} word errors · '
        f"{r.n_candidates} clips tested{notes}</div>"
    )


def _voices(selected: str | None = None):
    choices = [(ref.name, ref.id) for ref in STORE.list()]
    value = selected or (choices[0][1] if choices else None)
    return gr.Dropdown(choices=choices, value=value)


def on_load():
    return _voices(), gr.Accordion(open=not STORE.list())


# ---- Handlers ----------------------------------------------------------------------------


def on_generate(preset_id, text, speed):
    if not preset_id:
        raise gr.Error("Create and save a voice first.")
    if not (text or "").strip():
        raise gr.Error("Type something to say.")

    def work(_report):
        return generate(preset_id, text.strip(), get_engine(), STORE, speed=speed)

    for status, path in _run(work, "Generating speech"):
        audio = gr.skip() if path is None else gr.Audio(value=str(path), visible=True)
        yield status, audio


def on_create(recording, name, quality):
    if not recording:
        raise gr.Error("Record or upload your audio first.")
    if not (name or "").strip():
        raise gr.Error("Give the voice a name.")

    def work(report):
        return build_voice(recording, name.strip(), get_engine(), STORE, quality, progress=report)

    for status, r in _run(work, "Starting", 0.0):
        if r is None:
            yield status, gr.Column(visible=False), "", None, None
        else:
            yield status, gr.Column(visible=True), _result_html(r), str(r.preview_path), r.preset.id


def on_save(draft_id):
    if not draft_id:
        raise gr.Error("There is no voice to save.")
    STORE.mark_saved(draft_id)
    gr.Info("Voice saved. It is selected at the top.")
    return _voices(draft_id), None, gr.Column(visible=False)


def on_discard(draft_id):
    if draft_id:
        STORE.delete(draft_id)
    return None, gr.Column(visible=False)


def on_delete(preset_id):
    if not preset_id:  # cancelled, or nothing selected
        return gr.skip()
    STORE.delete(preset_id)
    return _voices()


# ---- Layout ------------------------------------------------------------------------------


def build() -> gr.Blocks:
    with gr.Blocks(title="mimic") as demo:
        draft_id = gr.State(None)
        gr.HTML('<h1 class="brand">Mimic</h1>')

        voice = gr.Dropdown(label="Voice", choices=[])
        text = gr.Textbox(label="Text", lines=6, placeholder="What should the voice say?")
        speed = gr.Slider(0.7, 1.3, value=1.0, step=0.05, label="Speed")
        go = gr.Button("Generate speech", variant="primary", size="lg")
        speak_status = gr.HTML()
        out = gr.Audio(label="Result", interactive=False, visible=False)

        with gr.Accordion("New voice", open=False) as new_voice:
            with gr.Accordion("Script to read (2–3 minutes)", open=True):
                gr.Markdown(_script())
            recording = gr.Audio(
                sources=["microphone", "upload"], type="filepath", label="Recording"
            )
            name = gr.Textbox(label="Voice name", placeholder="My voice")
            quality = gr.Radio(
                choices=[("Quick", "quick"), ("Thorough (slower)", "thorough")],
                value="quick",
                label="Search effort",
            )
            create = gr.Button("Create voice", variant="primary")
            create_status = gr.HTML()
            with gr.Column(visible=False) as result_col:
                result_html = gr.HTML()
                preview = gr.Audio(label="Preview", interactive=False)
                with gr.Row():
                    save_btn = gr.Button("Save voice", variant="primary")
                    discard_btn = gr.Button("Discard")

        with gr.Accordion("Manage voices", open=False):
            delete_btn = gr.Button("Delete selected voice", variant="stop")

        # One model, so model work shares a single queue.
        go.click(
            on_generate,
            [voice, text, speed],
            [speak_status, out],
            show_progress="hidden",
            concurrency_id="model",
        )
        create.click(
            on_create,
            [recording, name, quality],
            [create_status, result_col, result_html, preview, draft_id],
            show_progress="hidden",
            concurrency_id="model",
        )
        save_btn.click(on_save, [draft_id], [voice, draft_id, result_col])
        discard_btn.click(on_discard, [draft_id], [draft_id, result_col])
        delete_btn.click(
            on_delete,
            [voice],
            [voice],
            js="(id) => confirm('Delete the selected voice?') ? id : null",
        )
        demo.load(on_load, None, [voice, new_voice])

    return demo


def main() -> None:
    build().launch(theme=THEME, css=CSS)


if __name__ == "__main__":
    main()
