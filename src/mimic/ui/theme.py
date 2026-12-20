"""Gradio theme for mimic: fog background, white surfaces, one ultramarine accent."""

import gradio as gr

INK = "#1C2230"
MUTED = "#5B6475"
LINE = "#D5DAE1"
FOG = "#EDEFF2"
ACCENT = "#2F4BFF"

_ULTRAMARINE = gr.themes.Color(
    c50="#EEF1FF", c100="#E0E5FF", c200="#C7D0FF", c300="#A3B1FF", c400="#7A89FF",
    c500="#5566FF", c600=ACCENT, c700="#2638D6", c800="#212FAA", c900="#1F2A85",
    c950="#141B57", name="ultramarine",
)

_COLORS = {
    "body_background_fill": FOG,
    "background_fill_primary": "#FFFFFF",
    "background_fill_secondary": FOG,
    "block_background_fill": "#FFFFFF",
    "block_border_color": LINE,
    "block_title_text_color": INK,
    "block_label_text_color": MUTED,
    "input_background_fill": "#FFFFFF",
    "input_border_color": LINE,
    "border_color_primary": LINE,
    "body_text_color": INK,
    "body_text_color_subdued": MUTED,
    "button_primary_background_fill": ACCENT,
    "button_primary_background_fill_hover": "#2638D6",
    "button_primary_text_color": "#FFFFFF",
    "button_secondary_background_fill": "#FFFFFF",
    "button_secondary_background_fill_hover": "#F4F6F9",
    "button_secondary_text_color": INK,
    "button_secondary_border_color": LINE,
}

# The same colors are applied in dark mode so the page does not flip unexpectedly.
THEME = gr.themes.Base(
    primary_hue=_ULTRAMARINE,
    neutral_hue=gr.themes.colors.slate,
    font=[gr.themes.GoogleFont("Instrument Sans"), "ui-sans-serif", "system-ui", "sans-serif"],
    radius_size=gr.themes.sizes.radius_sm,
).set(
    **_COLORS,
    **{f"{k}_dark": v for k, v in _COLORS.items()},
    block_shadow="none",
    block_border_width="1px",
)
