"""Gradio app: Create voice -> preview/save -> Presets -> Generate.

Run:  mimic ui     (or: python -m mimic.ui.app)
"""

from __future__ import annotations

import gradio as gr

from mimic import paths
from mimic.pipeline import QUALITY_PRESETS, build_voice, generate
from mimic.presets.store import PresetStore

STORE = PresetStore()
_engine = None


def get_engine():
    """Load the engine once; the model itself loads on first use."""
    global _engine
    if _engine is None:
        from mimic.engines.omnivoice import OmniVoiceEngine

        _engine = OmniVoiceEngine()
    return _engine


def _script_text() -> str:
    if paths.SCRIPT.exists():
        return paths.SCRIPT.read_text()
    return "Read a few paragraphs out loud for about two and a half minutes."


def _choices() -> list[tuple[str, str]]:
    return [(ref.name, ref.id) for ref in STORE.list()]


def _table() -> list[list]:
    rows = []
    for ref in STORE.list():
        m = STORE.meta(ref.id)
        norm = m.get("similarity_normalized")
        rows.append([
            ref.name,
            f"{norm * 100:.0f}%" if norm is not None else "n/a",
            f"{m['wer']:.1%}" if m.get("wer") is not None else "n/a",
            m.get("created", ""),
            ref.id,
        ])
    return rows


def refresh_all():
    choices = _choices()
    first = choices[0][1] if choices else None
    return _table(), gr.Dropdown(choices=choices, value=first), gr.Dropdown(choices=choices, value=first)


# ---- Create tab -------------------------------------------------------------------------


def on_create(recording, name, quality, progress=gr.Progress()):
    if not recording:
        raise gr.Error("Record or upload your audio first.")
    if not (name or "").strip():
        raise gr.Error("Give the voice a name.")
    try:
        result = build_voice(
            recording,
            name.strip(),
            get_engine(),
            STORE,
            quality,
            progress=lambda frac, msg: progress(frac, desc=msg),
        )
    except (ValueError, RuntimeError) as exc:
        raise gr.Error(str(exc)) from exc
    return str(result.preview_path), result.summary(), result.preset.id


def on_speak(draft_id, text, progress=gr.Progress()):
    if not draft_id:
        raise gr.Error("Create a voice first.")
    if not (text or "").strip():
        raise gr.Error("Type something for the voice to say.")
    progress(0.1, desc="Generating")
    return str(generate(draft_id, text.strip(), get_engine(), STORE))


def on_save(draft_id):
    if not draft_id:
        raise gr.Error("Nothing to save. Create a voice first.")
    STORE.mark_saved(draft_id)
    table, gen_dd, del_dd = refresh_all()
    return "Saved. Find it in the Presets and Generate tabs.", None, table, gen_dd, del_dd


def on_discard(draft_id):
    if not draft_id:
        raise gr.Error("Nothing to discard.")
    STORE.delete(draft_id)
    return "Discarded.", None


# ---- Presets / Generate tabs --------------------------------------------------------------


def on_delete(preset_id):
    if not preset_id:
        raise gr.Error("Pick a voice to delete.")
    STORE.delete(preset_id)
    return refresh_all()


def on_generate(preset_id, text, speed, progress=gr.Progress()):
    if not preset_id:
        raise gr.Error("Pick a saved voice first (create and save one in the first tab).")
    if not (text or "").strip():
        raise gr.Error("Type the text to speak.")
    progress(0.1, desc="Generating")
    return str(generate(preset_id, text.strip(), get_engine(), STORE, speed=speed))


# ---- Layout -------------------------------------------------------------------------------


def build() -> gr.Blocks:
    with gr.Blocks(title="mimic") as demo:
        gr.Markdown("# mimic\nClone your own voice. Everything runs locally.")
        draft_id = gr.State(None)

        with gr.Tab("1. Create voice"):
            gr.Markdown("Read the script below out loud (about 2-3 minutes), or upload a recording.")
            gr.Textbox(value=_script_text(), label="Script", lines=14, interactive=False)
            recording = gr.Audio(sources=["microphone", "upload"], type="filepath", label="Your recording")
            with gr.Row():
                name = gr.Textbox(label="Voice name", placeholder="e.g. My voice", scale=2)
                quality = gr.Radio(
                    choices=[(f"{k} ({v['max_candidates']} candidates, {v['n_probes']} test sentences)", k)
                             for k, v in QUALITY_PRESETS.items()],
                    value="quick",
                    label="Search effort",
                    scale=3,
                )
            create = gr.Button("Create voice", variant="primary")

            gr.Markdown("---\n### Preview")
            summary = gr.Markdown("The result will appear here. The first run downloads models and takes a while.")
            preview = gr.Audio(label="Preview", interactive=False)
            with gr.Row():
                test_text = gr.Textbox(label="Try your own sentence", placeholder="Type something to hear it in this voice", scale=4)
                speak = gr.Button("Speak", scale=1)
            test_audio = gr.Audio(label="Your sentence", interactive=False)
            with gr.Row():
                save_btn = gr.Button("Save as preset", variant="primary")
                discard_btn = gr.Button("Discard")
            save_status = gr.Markdown()

        with gr.Tab("2. Presets"):
            table = gr.Dataframe(
                headers=["Name", "Match", "WER", "Created", "ID"],
                value=_table(),
                interactive=False,
            )
            with gr.Row():
                del_dd = gr.Dropdown(label="Voice", choices=_choices())
                delete_btn = gr.Button("Delete")
                refresh_btn = gr.Button("Refresh")

        with gr.Tab("3. Generate"):
            gen_dd = gr.Dropdown(label="Voice", choices=_choices())
            gen_text = gr.Textbox(label="Text to speak", lines=6)
            speed = gr.Slider(0.7, 1.3, value=1.0, step=0.05, label="Speed")
            go = gr.Button("Generate", variant="primary")
            out = gr.Audio(label="Result", interactive=False)

        create.click(on_create, [recording, name, quality], [preview, summary, draft_id])
        speak.click(on_speak, [draft_id, test_text], [test_audio])
        save_btn.click(on_save, [draft_id], [save_status, draft_id, table, gen_dd, del_dd])
        discard_btn.click(on_discard, [draft_id], [save_status, draft_id])
        delete_btn.click(on_delete, [del_dd], [table, gen_dd, del_dd])
        refresh_btn.click(refresh_all, None, [table, gen_dd, del_dd])
        go.click(on_generate, [gen_dd, gen_text, speed], [out])
        demo.load(refresh_all, None, [table, gen_dd, del_dd])

    return demo


def main() -> None:
    build().launch()


if __name__ == "__main__":
    main()
