"""The check before a meeting: is the microphone heard, is the call audio captured, and is everything
else the summary needs in place (Claude Code signed in, the transcription model, the Word builder).

Nothing here is saved to disk: the 5-second test recording lives in memory until the next test."""
from __future__ import annotations

import io
import shutil
import threading
import time
import warnings
import wave

import numpy as np

from .config import DATA, NODE_MODULES, SKILL_DIR, settings
from .recorder import DEAD_DB, RATE, SILENT_DB, _com_init, _db, find_microphone, recorder, sc

BLOCK = RATE // 10
IDLE_STOP_SEC = 8  # the page stopped asking (closed, another page): release the devices


class _Level(threading.Thread):
    """Reads one device and keeps its latest level; nothing is written anywhere."""

    def __init__(self, find, stop: threading.Event):
        super().__init__(daemon=True)
        self.find, self.stop_event = find, stop
        self.level, self.peak, self.name, self.error = -120.0, -120.0, "", None

    def run(self):
        warnings.simplefilter("ignore")
        _com_init()
        while not self.stop_event.is_set():
            try:
                dev = self.find()
                if dev is None:
                    self.level, self.name = -120.0, ""
                    self.stop_event.wait(1)
                    continue
                with dev.recorder(samplerate=RATE, channels=1, blocksize=BLOCK) as rec:
                    self.name, self.error = dev.name, None
                    while not self.stop_event.is_set():
                        self.level = _db(rec.record(numframes=BLOCK).reshape(-1))
                        self.peak = max(self.level, self.peak - 1.5)  # a peak that falls slowly, easier to read
            except Exception as e:
                self.error, self.level = str(e), -120.0
                self.stop_event.wait(1)


class Monitor:
    """Live levels for the check page: the microphone the recording would use, and the system audio of
    every output device. Runs only while the page keeps asking, and never next to a real recording."""

    def __init__(self):
        self._lock = threading.Lock()
        self._stop: threading.Event | None = None
        self._mic: _Level | None = None
        self._mic_id = None
        self._loops: dict[str, _Level] = {}
        self._asked = 0.0

    def _start(self):
        self._stop = threading.Event()
        self._mic_id = recorder.mic_id
        mic_id = self._mic_id
        self._mic = _Level(lambda: find_microphone(mic_id), self._stop)
        self._mic.start()
        self._loops = {}
        for spk in sc.all_speakers():
            name = spk.name
            ch = _Level(lambda name=name: next((m for m in sc.all_microphones(include_loopback=True)
                                                if m.isloopback and m.name == name), None), self._stop)
            self._loops[name] = ch
            ch.start()
        threading.Thread(target=self._watch, args=(self._stop,), daemon=True).start()

    def stop(self):
        with self._lock:
            if self._stop:
                self._stop.set()
            self._stop, self._mic, self._loops = None, None, {}

    def _watch(self, stop: threading.Event):
        while not stop.wait(1):
            if time.time() - self._asked > IDLE_STOP_SEC or recorder.running:
                self.stop()
                return

    def levels(self) -> dict:
        if recorder.running:
            self.stop()
            return {"recording": True}
        _com_init()
        with self._lock:
            self._asked = time.time()
            if self._stop is not None and self._mic_id != recorder.mic_id:  # the user picked another microphone
                self._stop.set()
                self._stop = None
            if self._stop is None:
                self._start()
            mic, loops = self._mic, list(self._loops.values())
        loud = max(loops, key=lambda ch: ch.peak, default=None)
        return {
            "recording": False,
            "mic": {"name": mic.name, "db": round(mic.level, 1), "peak": round(mic.peak, 1), "error": mic.error},
            "system": {"name": loud.name if loud and loud.peak > SILENT_DB else "",
                       "db": round(loud.level if loud else -120.0, 1), "peak": round(loud.peak if loud else -120.0, 1)},
        }


monitor = Monitor()

_last_test: bytes | None = None  # the last test recording as a wav, for playback


def mic_test(seconds: float = 5.0) -> dict:
    """Record a few seconds from the microphone the meeting would use, keep it for playback, and run it
    through the same transcription as a meeting: if the words come back, the whole path works."""
    global _last_test
    if recorder.running:
        raise RuntimeError("יש הקלטה פעילה. הבדיקה זמינה רק כשלא מקליטים.")
    _com_init()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dev = find_microphone(recorder.mic_id)
        with dev.recorder(samplerate=RATE, channels=1) as r:
            data = r.record(numframes=int(RATE * seconds)).reshape(-1)
    db = _db(data)
    n = len(data) // 3 * 3
    audio = data[:n].reshape(-1, 3).mean(axis=1).astype(np.float32)  # 48k -> 16k, as the recorder does
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
    _last_test = buf.getvalue()
    text = ""
    if db > DEAD_DB:
        from .transcribe import transcribe

        text = " ".join(s["text"] for s in transcribe(audio))
    return {"device": dev.name, "db": round(db, 1), "dead": db <= DEAD_DB, "quiet": db <= -55, "text": text}


def last_test_wav() -> bytes | None:
    return _last_test


def tone_test() -> dict:
    """Play a short soft tone on Windows' default speaker and listen to that speaker's system audio at the
    same time: proves the tool captures what the computer plays (the other side of the call)."""
    if recorder.running:
        raise RuntimeError("יש הקלטה פעילה. הבדיקה זמינה רק כשלא מקליטים.")
    _com_init()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        spk = sc.default_speaker()
        loop = next((m for m in sc.all_microphones(include_loopback=True) if m.isloopback and m.name == spk.name), None)
        t = np.arange(int(RATE * 1.2)) / RATE
        env = np.minimum(1, np.minimum(t, t[-1] - t) / 0.08)  # fade in and out, no clicks
        tone = (0.15 * np.sin(2 * np.pi * 660 * t) * env).astype(np.float32)
        heard = -120.0
        if loop is not None:
            with loop.recorder(samplerate=RATE, channels=1) as rec:
                player = threading.Thread(target=lambda: _play(spk, tone), daemon=True)
                player.start()
                got = rec.record(numframes=int(RATE * 1.6)).reshape(-1)
                player.join(3)
            heard = _db(got)
        else:
            _play(spk, tone)
    return {"speaker": spk.name, "heard_db": round(heard, 1), "ok": heard > SILENT_DB}


def _play(spk, tone: np.ndarray) -> None:
    _com_init()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        spk.play(tone, samplerate=RATE, channels=1)


def system() -> dict:
    """Everything outside the audio that a meeting summary depends on."""
    from .claude_engine import logged_in
    from .transcribe import MODELS, model_cached

    model = settings().get("whisper_model") or next(iter(MODELS))
    free = shutil.disk_usage(DATA).free
    return {
        "claude": logged_in(),
        "model": model_cached(model),
        "word": (SKILL_DIR / "scripts" / "build_summary.js").exists() and bool(shutil.which("node"))
                and (NODE_MODULES / "docx").exists(),
        "disk_gb": round(free / 1e9, 1),
        "disk_ok": free > 2e9,  # an hour of recording is about 250MB; frames and decoded audio add more
    }
