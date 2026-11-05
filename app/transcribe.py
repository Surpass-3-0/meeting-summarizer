"""Hebrew transcription with faster-whisper and the ivrit.ai model, on CPU.

The audio is decoded by app.audio and passed in as a numpy array, so the PyAV version
faster-whisper happens to like does not matter.
"""
from __future__ import annotations

import os
from typing import Callable, Iterable

import numpy as np

from .audio import SR

MODELS = {
    "ivrit-ai/whisper-large-v3-turbo-ct2": "מהיר (turbo, מומלץ)",
    "ivrit-ai/whisper-large-v3-ct2": "מדויק יותר בכ-3%, איטי פי 2, הורדה של 3.1GB בשימוש הראשון",
}
_model = None
_model_name = None


def model_cached(name: str) -> bool:
    from pathlib import Path

    return (Path.home() / ".cache" / "huggingface" / "hub" / f"models--{name.replace('/', '--')}" / "snapshots").exists()


def get_model():
    global _model, _model_name
    from .config import settings

    name = os.environ.get("MS_WHISPER_MODEL") or settings().get("whisper_model") or next(iter(MODELS))
    if _model is None or _model_name != name:
        from faster_whisper import WhisperModel

        if not model_cached(name):  # the first use of a model downloads it; run_server.pyw sets offline mode
            import huggingface_hub.constants as hf

            os.environ.pop("HF_HUB_OFFLINE", None)
            hf.HF_HUB_OFFLINE = False
        threads = int(os.environ.get("MS_CPU_THREADS", max(4, (os.cpu_count() or 8) - 2)))
        _model = WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=threads)
        _model_name = name
    return _model


def transcribe(
    audio: np.ndarray,
    hotwords: Iterable[str] = (),
    on_segment: Callable[[dict, float], None] | None = None,
) -> list[dict]:
    """Transcribe and return segments [{start, end, text}].

    hotwords: names and terms likely to come up (participants, client, product names),
    which helps whisper spell them right. on_segment(segment, progress 0..1) is called as we go.
    """
    duration = len(audio) / SR
    words = ", ".join(w.strip() for w in hotwords if w.strip())
    segments, _ = get_model().transcribe(
        audio,
        language="he",
        beam_size=int(os.environ.get("MS_BEAM", 5)),
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 500},
        condition_on_previous_text=False,  # stops one bad segment from snowballing into repeats
        hotwords=words or None,
    )
    out = []
    for s in segments:
        seg = {"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()}
        if not seg["text"]:
            continue
        out.append(seg)
        if on_segment:
            on_segment(seg, min(1.0, s.end / duration) if duration else 1.0)
    return out


if __name__ == "__main__":
    # quick benchmark: python -m app.transcribe <file> [seconds]
    import sys
    import time

    from .audio import decode_audio

    audio = decode_audio(sys.argv[1])
    if len(sys.argv) > 2:
        audio = audio[: int(float(sys.argv[2]) * SR)]
    t = time.time()
    get_model()
    print(f"model load {time.time() - t:.0f}s", flush=True)
    t = time.time()
    segs = transcribe(audio, on_segment=lambda s, p: print(f"[{s['start']:7.1f}] {s['text']}", flush=True))
    took = time.time() - t
    print(f"audio {len(audio) / SR:.0f}s, transcribed in {took:.0f}s, realtime factor {took / (len(audio) / SR):.2f}")
