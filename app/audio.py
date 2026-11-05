"""Decode the audio track of a recording and check that it actually has sound.

Snipping Tool recordings made without "system audio" either have no audio stream at all
or a silent one, and with only the microphone on we hear just one side of the call.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path

import av
import numpy as np

SR = 16000  # what whisper expects

# dBFS thresholds for a 1-second window
SILENT_PEAK_DB = -60.0  # the loudest second is quieter than this: nothing was recorded
ACTIVE_DB = -45.0       # a second louder than this has someone talking (or noise)
LOW_SPEECH_RATIO = 0.15  # less speech than this in a meeting: probably only the mic was on


@dataclass
class AudioReport:
    status: str            # "ok" | "no_stream" | "silent" | "low"
    message: str           # Hebrew, shown to the user as is
    duration_sec: float
    peak_db: float | None
    active_ratio: float | None  # share of seconds above ACTIVE_DB
    speech_ratio: float | None  # share of time VAD marked as speech
    levels: list[float]         # ~300 points of dBFS for the level chart

    def to_dict(self):
        return asdict(self)


def has_audio_stream(path: str | Path) -> bool:
    with av.open(str(path)) as c:
        return len(c.streams.audio) > 0


def decode_audio(path: str | Path) -> np.ndarray:
    """Return the audio as 16 kHz mono float32. Raises ValueError if there is no audio stream."""
    with av.open(str(path)) as c:
        if not c.streams.audio:
            raise ValueError("no audio stream")
        stream = c.streams.audio[0]
        stream.thread_type = "AUTO"
        resampler = av.AudioResampler(format="s16", layout="mono", rate=SR)
        chunks = []
        for frame in c.decode(stream):
            for out in resampler.resample(frame):
                chunks.append(out.to_ndarray().reshape(-1))
        for out in resampler.resample(None):
            chunks.append(out.to_ndarray().reshape(-1))
    if not chunks:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(chunks).astype(np.float32) / 32768.0


def second_levels(audio: np.ndarray) -> np.ndarray:
    """RMS level in dBFS for each full second."""
    n = len(audio) // SR
    if n == 0:
        return np.array([-120.0])
    frames = audio[: n * SR].reshape(n, SR)
    rms = np.sqrt(np.mean(frames ** 2, axis=1))
    return 20 * np.log10(np.maximum(rms, 1e-6))


def speech_ratio(audio: np.ndarray) -> float:
    """Share of the recording that Silero VAD (bundled with faster-whisper) marks as speech."""
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    if len(audio) == 0:
        return 0.0
    ts = get_speech_timestamps(audio, VadOptions(min_silence_duration_ms=500))
    return sum(t["end"] - t["start"] for t in ts) / len(audio)


def _downsample(levels: np.ndarray, points: int = 300) -> list[float]:
    if len(levels) <= points:
        return [round(float(x), 1) for x in levels]
    edges = np.linspace(0, len(levels), points + 1).astype(int)
    return [round(float(levels[a:b].max()), 1) for a, b in zip(edges[:-1], edges[1:])]


def check(path: str | Path, audio: np.ndarray | None = None) -> tuple[AudioReport, np.ndarray | None]:
    """Check the recording's audio. Returns the report and the decoded audio (None if there is none)."""
    if audio is None:
        try:
            audio = decode_audio(path)
        except ValueError:
            return AudioReport(
                "no_stream",
                "בהקלטה אין ערוץ שמע בכלל. כנראה שגם המיקרופון וגם שמע המערכת היו כבויים בכלי החיתוך. "
                "הסיכום ייכתב רק מההערות שלך.",
                _video_duration(path), None, None, None, [],
            ), None

    duration = len(audio) / SR
    levels = second_levels(audio)
    peak = float(levels.max())
    active = float((levels > ACTIVE_DB).mean())
    chart = _downsample(levels)

    if peak < SILENT_PEAK_DB:
        return AudioReport(
            "silent",
            "ההקלטה שקטה לגמרי. כנראה ש\"שמע מערכת\" לא הופעל בכלי החיתוך. הסיכום ייכתב רק מההערות שלך.",
            duration, peak, active, 0.0, chart,
        ), None

    speech = speech_ratio(audio)
    if speech < LOW_SPEECH_RATIO:
        return AudioReport(
            "low",
            f"יש שמע, אבל רק {round(speech * 100)}% מההקלטה הוא דיבור. ייתכן שהוקלט רק המיקרופון שלך "
            "בלי שמע המערכת, ואז חסר הצד השני של השיחה. כדאי לבדוק בנגן לפני שממשיכים.",
            duration, peak, active, speech, chart,
        ), audio

    return AudioReport(
        "ok",
        f"השמע תקין. {round(speech * 100)}% מההקלטה הוא דיבור.",
        duration, peak, active, speech, chart,
    ), audio


def _video_duration(path: str | Path) -> float:
    with av.open(str(path)) as c:
        return float(c.duration / av.time_base) if c.duration else 0.0


if __name__ == "__main__":
    import sys
    import time

    for p in sys.argv[1:]:
        t = time.time()
        report, _ = check(p)
        d = report.to_dict()
        d.pop("levels")
        print(Path(p).name, f"({time.time() - t:.0f}s)", d)
