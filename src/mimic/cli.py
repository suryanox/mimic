"""Command-line entry point."""

from __future__ import annotations

import argparse
from pathlib import Path


def _cmd_eval(args: argparse.Namespace) -> None:
    from mimic.audio.io import load
    from mimic.eval.calibration import calibrate, load_impostors
    from mimic.eval.report import evaluate
    from mimic.types import Clip

    held_out = [Clip(audio=load(p), text="") for p in args.real]
    impostors = load_impostors(args.impostors) if args.impostors else None
    calibration = calibrate(held_out, impostors) if len(held_out) >= 2 else None

    scores = evaluate(load(args.generated), args.text, held_out, calibration)

    print(f"similarity      {scores.similarity:.3f}")
    if calibration:
        floor = "n/a" if calibration.floor is None else f"{calibration.floor:.3f}"
        print(f"  ceiling       {calibration.ceiling:.3f}   floor {floor}")
        print(f"  normalized    {scores.extra['similarity_normalized']:.3f}")
    print(f"WER             {scores.wer:.3f}")
    print(f"naturalness     {scores.naturalness:.2f} (UTMOS)")


def _cmd_segment(args: argparse.Namespace) -> None:
    from mimic.audio.io import load, save
    from mimic.audio.quality import check
    from mimic.audio.segment import segment

    audio = load(args.recording)
    report = check(audio)
    print(f"duration {report.duration_s:.0f}s  snr~{report.snr_db:.0f}dB  rms {report.rms_dbfs:.0f}dBFS")
    for w in report.warnings:
        print(f"  warning: {w}")

    clips = segment(audio, transcribe=not args.no_transcribe)
    out = Path(args.out) if args.out else None
    for i, c in enumerate(clips):
        tag = "held-out" if c.held_out else "prompt  "
        print(f"{i:02d} {tag} {c.start:6.1f}-{c.end:6.1f}s  {c.text}")
        if out:
            save(c.audio, out / f"{i:02d}_{'heldout' if c.held_out else 'prompt'}.wav")
            (out / f"{i:02d}.txt").write_text(c.text)


def _cmd_ui(_: argparse.Namespace) -> None:
    from mimic.ui.app import main as ui_main

    ui_main()


def main() -> None:
    parser = argparse.ArgumentParser(prog="mimic", description="Voice cloning from your own voice.")
    sub = parser.add_subparsers(dest="command")

    ev = sub.add_parser("eval", help="score a generated clip against real recordings")
    ev.add_argument("generated", help="generated wav")
    ev.add_argument("--text", required=True, help="the text the clip was supposed to say")
    ev.add_argument("--real", nargs="+", required=True, help="real wavs of the speaker (held out)")
    ev.add_argument("--impostors", help="directory of other speakers' wavs (enables the floor)")
    ev.set_defaults(func=_cmd_eval)

    sg = sub.add_parser("segment", help="quality-check and split a recording into clips")
    sg.add_argument("recording", help="the full recording wav")
    sg.add_argument("--out", help="directory to write clips and transcripts")
    sg.add_argument("--no-transcribe", action="store_true", help="skip Whisper")
    sg.set_defaults(func=_cmd_segment)

    ui = sub.add_parser("ui", help="launch the Gradio app")
    ui.set_defaults(func=_cmd_ui)

    args = parser.parse_args()
    if getattr(args, "func", None):
        args.func(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
