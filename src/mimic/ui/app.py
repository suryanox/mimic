"""Gradio app: Create a voice, manage saved voices, speak text with them.

Run:  make run     (or: python -m mimic.ui.app)

Gradio 6: theme and css go to launch(), not gr.Blocks().
"""

from __future__ import annotations

import html
from pathlib import Path

import gradio as gr

from mimic import paths
from mimic.pipeline import BuildResult, build_voice, generate
from mimic.presets.store import PresetStore
from mimic.ui.theme import ACCENT, THEME
from mimic.voice_build.search_policy import SearchPolicy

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


# ---- Content helpers ----------------------------------------------------------------------

HEADER = (
    '<div class="mimic-header">'
    '<div class="brand-row"><div class="brand-mark">m</div><span class="eyebrow">PRIVATE VOICE STUDIO</span>'
    '<span class="local-pill"><span></span> Runs locally</span></div>'
    '<div class="hero-copy"><h1>Make your voice heard.</h1>'
    '<p>Create a voice you can use again and again. Your recordings stay on this computer.</p></div>'
    '</div>'
)


def _script_text() -> str:
    if paths.SCRIPT.exists():
        return paths.SCRIPT.read_text()
    return "Read a few paragraphs out loud for about two and a half minutes."


def _script_html() -> str:
    head, sep, body = _script_text().partition("---")
    if not sep:
        head, body = "", head
    intro = f'<div class="intro">{html.escape(" ".join(head.split()))}</div>' if head.strip() else ""
    lines = "".join(
        f'<p class="line">{html.escape(" ".join(p.split()))}</p>'
        for p in body.split("\n\n")
        if p.strip()
    )
    return (
        '<div class="script-shell"><div class="script-heading">'
        '<div><span class="eyebrow">STEP 01 · RECORD</span><h2>Read this aloud</h2></div>'
        '<span class="duration">about 2–3 min</span></div>'
        f'<div class="script-panel">{intro}{lines}</div></div>'
    )


def _verdict(norm: float) -> tuple[str, str]:
    if norm >= 0.90:
        return "Very close to your real voice.", "#2E7D5B"
    if norm >= 0.80:
        return "Close. Small differences remain.", ACCENT
    return "Noticeable gap. Try again in a quieter room, or with a longer recording.", "#B7791F"


def _result_html(r: BuildResult) -> str:
    s = r.scores
    norm = s.extra.get("similarity_normalized")
    parts = [f'<div class="result"><div class="name">{html.escape(r.preset.name)}</div>']
    if norm is not None:
        message, color = _verdict(norm)
        pct = max(0.0, min(norm, 1.0)) * 100
        parts.append(
            f'<div class="head"><span class="pct">{norm * 100:.0f}<small>%</small></span>'
            f'<span class="msg">{message}</span></div>'
            f'<div class="track"><div class="fill" style="width:{pct:.0f}%;background:{color}"></div></div>'
            '<div class="ends"><span>No match</span><span>Same as your own voice</span></div>'
        )
    else:
        parts.append('<div class="head"><span class="msg">Match percentage is unavailable for this recording.</span></div>')

    stats = [("Speaker similarity", f"{s.similarity:.3f}"), ("Word errors", f"{s.wer:.1%}")]
    if s.naturalness is not None:
        stats.append(("Naturalness", f"{s.naturalness:.2f} / 5"))
    stats.append(("Clips tested", str(r.n_candidates)))
    parts.append(
        '<dl class="stats">'
        + "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in stats)
        + "</dl>"
    )
    parts += [f'<div class="note">{html.escape(w)}</div>' for w in r.warnings]
    parts.append("</div>")
    return "".join(parts)


def _effort_info() -> str:
    q = SearchPolicy.for_quality("quick")
    t = SearchPolicy.for_quality("thorough")
    return (
        f"Quick tests {q.max_candidates} clips with {q.n_probes} sentences each. "
        f"Thorough tests {t.max_candidates} clips with {t.n_probes} each and takes about twice as long."
    )


def _choices() -> list[tuple[str, str]]:
    return [(ref.name, ref.id) for ref in STORE.list()]


def _voices_html() -> str:
    refs = STORE.list()
    if not refs:
        return '<div class="empty">No saved voices yet. Create one in the Create tab.</div>'
    rows = []
    for ref in refs:
        m = STORE.meta(ref.id)
        norm = m.get("similarity_normalized")
        match = f"{norm * 100:.0f}%" if norm is not None else "n/a"
        wer = f"{m['wer']:.1%}" if m.get("wer") is not None else "n/a"
        created = m.get("created", "").replace("T", " ")[:16]
        rows.append(
            f"<tr><td>{html.escape(ref.name)}</td><td>{match}</td><td>{wer}</td><td>{created}</td></tr>"
        )
    return (
        '<table class="voices"><thead><tr><th>Voice</th><th>Match</th><th>Word errors</th>'
        "<th>Created</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
    )


def refresh_all():
    choices = _choices()
    first = choices[0][1] if choices else None
    return (
        _voices_html(),
        gr.Dropdown(choices=choices, value=first),
        gr.Dropdown(choices=choices, value=first),
    )


# ---- Handlers -----------------------------------------------------------------------------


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
    return gr.Column(visible=True), _result_html(result), str(result.preview_path), result.preset.id, ""


def on_speak(draft_id, text, progress=gr.Progress()):
    if not draft_id:
        raise gr.Error("Create a voice first.")
    if not (text or "").strip():
        raise gr.Error("Type a sentence for the voice to say.")
    progress(0.1, desc="Generating")
    return gr.Audio(value=str(generate(draft_id, text.strip(), get_engine(), STORE)), visible=True)


def on_save(draft_id):
    if not draft_id:
        raise gr.Error("There is no voice to save. Create one first.")
    name = STORE.meta(draft_id)["name"]
    STORE.mark_saved(draft_id)
    voices, gen_dd, del_dd = refresh_all()
    return f"Saved “{name}”. Use it in the Speak tab.", None, voices, gen_dd, del_dd


def on_discard(draft_id):
    if not draft_id:
        raise gr.Error("There is no voice to discard.")
    STORE.delete(draft_id)
    return "Discarded.", None, gr.Column(visible=False)


def on_delete(preset_id):
    if not preset_id:
        raise gr.Error("Pick a voice to delete.")
    STORE.delete(preset_id)
    return refresh_all()


def on_generate(preset_id, text, speed, progress=gr.Progress()):
    if not preset_id:
        raise gr.Error("Pick a saved voice first. Create and save one in the Create tab.")
    if not (text or "").strip():
        raise gr.Error("Type the text to speak.")
    progress(0.1, desc="Generating")
    path = generate(preset_id, text.strip(), get_engine(), STORE, speed=speed)
    return gr.Audio(value=str(path), visible=True)


# ---- Layout -------------------------------------------------------------------------------


def build() -> gr.Blocks:
    with gr.Blocks(title="mimic") as demo:
        gr.HTML(HEADER, elem_classes="flush")
        draft_id = gr.State(None)

        with gr.Tabs():
            with gr.Tab("Create"):
                with gr.Row(equal_height=False):
                    with gr.Column(scale=6):
                        gr.HTML(_script_html(), elem_classes="flush")
                    with gr.Column(scale=5, elem_classes="controls"):
                        gr.HTML(
                            '<div class="step-heading"><span class="step-number">02</span>'
                            '<div><div class="section-title">Shape your voice</div>'
                            '<div class="hint">Read the script at a relaxed pace, pausing between '
                            "sentences. Or upload a recording of about two to three minutes.</div></div></div>"
                        )
                        with gr.Group():
                            recording = gr.Audio(
                                sources=["microphone", "upload"],
                                type="filepath",
                                label="Recording",
                                elem_classes="recorder",
                            )
                            name = gr.Textbox(label="Voice name", placeholder="My voice")
                            quality = gr.Radio(
                                choices=[("Quick", "quick"), ("Thorough", "thorough")],
                                value="quick",
                                label="Search effort",
                                info=_effort_info(),
                            )
                        create = gr.Button("Create voice  →", variant="primary", size="lg")
                        gr.HTML(
                            '<div class="hint">The first run downloads the models and can take '
                            "several minutes.</div>"
                        )

                with gr.Column(visible=False, elem_id="results") as result_col:
                    result_html = gr.HTML(elem_classes="flush")
                    preview = gr.Audio(label="Preview", interactive=False)
                    with gr.Row():
                        test_text = gr.Textbox(
                            label="Try a sentence",
                            placeholder="Type something to hear it in this voice",
                            scale=4,
                        )
                        speak = gr.Button("Speak", scale=1)
                    test_audio = gr.Audio(label="Your sentence", interactive=False, visible=False)
                    with gr.Row():
                        save_btn = gr.Button("Save voice", variant="primary")
                        discard_btn = gr.Button("Discard", variant="stop")
                save_status = gr.Markdown()

            with gr.Tab("Voices"):
                gr.HTML('<div class="page-intro"><span class="eyebrow">YOUR LIBRARY</span>'
                        '<h2>Saved voices</h2><p>Keep the voices you like close at hand.</p></div>')
                voices = gr.HTML(_voices_html(), elem_classes="flush")
                with gr.Row():
                    del_dd = gr.Dropdown(label="Voice", choices=_choices(), scale=3)
                    delete_btn = gr.Button("Delete voice", variant="stop", scale=1)
                    refresh_btn = gr.Button("Refresh", scale=1)

            with gr.Tab("Speak"):
                gr.HTML('<div class="page-intro"><span class="eyebrow">STEP 03 · CREATE</span>'
                        '<h2>Give your voice something to say</h2><p>Choose a saved voice, write a line, and generate a clean take.</p></div>')
                with gr.Row(equal_height=False):
                    with gr.Column(scale=3):
                        gen_text = gr.Textbox(
                            label="Text",
                            lines=10,
                            placeholder="Type or paste what the voice should say",
                        )
                    with gr.Column(scale=2):
                        gen_dd = gr.Dropdown(
                            label="Voice",
                            choices=_choices(),
                            info="Voices appear here after you save them in the Create tab.",
                        )
                        speed = gr.Slider(0.7, 1.3, value=1.0, step=0.05, label="Speed")
                        go = gr.Button("Generate speech", variant="primary", size="lg")
                out = gr.Audio(label="Result", interactive=False, visible=False)

        create.click(
            on_create,
            [recording, name, quality],
            [result_col, result_html, preview, draft_id, save_status],
        ).then(lambda: gr.Audio(value=None, visible=False), None, [test_audio])
        speak.click(on_speak, [draft_id, test_text], [test_audio])
        save_btn.click(
            on_save, [draft_id], [save_status, draft_id, voices, gen_dd, del_dd]
        )
        discard_btn.click(on_discard, [draft_id], [save_status, draft_id, result_col])
        delete_btn.click(on_delete, [del_dd], [voices, gen_dd, del_dd])
        refresh_btn.click(refresh_all, None, [voices, gen_dd, del_dd])
        go.click(on_generate, [gen_dd, gen_text, speed], [out])
        demo.load(refresh_all, None, [voices, gen_dd, del_dd])

    return demo


def main() -> None:
    build().launch(theme=THEME, css=CSS)


if __name__ == "__main__":
    main()
