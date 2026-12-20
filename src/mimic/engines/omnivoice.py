"""OmniVoice adapter (first engine), via its PyTorch API.

Device: CUDA if available, else Apple MPS, else CPU. fp16 on CUDA, fp32 elsewhere (safer on MPS).
API reference: https://github.com/k2-fsa/OmniVoice (Python API section).
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np

from mimic.audio.io import save
from mimic.engines.base import Prompt
from mimic.types import Audio


def _pick_device(torch) -> str:
    if torch.cuda.is_available():
        return "cuda:0"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


class OmniVoiceEngine:
    name = "omnivoice"
    sample_rate = 24_000

    def __init__(self, model_id: str = "k2-fsa/OmniVoice", device: str | None = None) -> None:
        self.model_id = model_id
        self.device = device
        self._model = None

    def _load(self):
        if self._model is None:
            import torch
            from omnivoice import OmniVoice

            device = self.device or _pick_device(torch)
            dtype = torch.float16 if device.startswith("cuda") else torch.float32
            self._model = OmniVoice.from_pretrained(self.model_id, device_map=device, dtype=dtype)
        return self._model

    def prepare_prompt(self, ref_audio: Audio, ref_text: str) -> Prompt:
        model = self._load()
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "ref.wav"
            save(ref_audio, wav)
            payload = model.create_voice_clone_prompt(ref_audio=str(wav), ref_text=ref_text)
        return Prompt(self.name, payload, ref_text, ref_audio.duration)

    def synthesize(
        self, prompt: Prompt, text: str, speed: float = 1.0, fast: bool = False
    ) -> Audio:
        model = self._load()
        out = model.generate(
            text=text,
            voice_clone_prompt=prompt.payload,
            speed=speed,
            num_step=16 if fast else 32,
        )
        wav = out[0]
        if hasattr(wav, "detach"):
            wav = wav.detach().cpu().numpy()
        return Audio(np.asarray(wav, dtype=np.float32).reshape(-1), self.sample_rate)

    def save_prompt(self, prompt: Prompt, path: Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        prompt.payload.save(str(path))
        path.with_suffix(".json").write_text(
            json.dumps({"ref_text": prompt.ref_text, "ref_duration": prompt.ref_duration})
        )

    def load_prompt(self, path: Path) -> Prompt:
        from omnivoice import VoiceClonePrompt

        path = Path(path)
        payload = VoiceClonePrompt.load(str(path))
        side = path.with_suffix(".json")
        info = json.loads(side.read_text()) if side.exists() else {}
        return Prompt(self.name, payload, info.get("ref_text", ""), info.get("ref_duration", 0.0))
