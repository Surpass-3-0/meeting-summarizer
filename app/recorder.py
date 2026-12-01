"""Backup audio recorder: system audio (WASAPI loopback, i.e. the other side of the call) and the
microphone, each on its own channel, with live levels so a missing side is noticed during the meeting.

Output: data/recordings/<YYYY-MM-DD_HHMMSS>.wav, 16 kHz stereo, channel 0 = mic, channel 1 = system audio
of all output devices mixed.
"""
from __future__ import annotations

import threading
import time
import warnings
import wave
from datetime import datetime
from pathlib import Path

import numpy as np

# import once, in the main thread at startup: soundcard initializes COM itself on import and fails
# if this thread already did so
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    import soundcard as sc

from .config import BACKUPS

RATE = 48000
OUT_RATE = 16000
BLOCK = RATE // 10          # 100 ms
SILENT_DB = -50.0
SYSTEM_SILENCE_WARN_SEC = 90
DEAD_DB = -80.0             # below this a microphone is muted or not the one in use, not just quiet
MIC_DEAD_WARN_SEC = 20
MIC_SWITCH_SEC = 10         # a dead microphone for this long: look for one that hears the room and switch
MIC_RECHECK_SEC = 30        # when no other microphone was alive, look again after this long


def _com_init() -> None:
    """soundcard talks to WASAPI over COM, which has to be initialized in every thread that uses it
    (the web server answers each request on a different thread)."""
    import ctypes

    ctypes.windll.ole32.CoInitializeEx(None, 0)  # COINIT_MULTITHREADED; harmless if already done


def _db(x: np.ndarray) -> float:
    return float(20 * np.log10(max(np.sqrt(np.mean(x ** 2)) if len(x) else 0.0, 1e-6)))


class _Channel(threading.Thread):
    """Records one device into a mono 16 kHz wav whose sample 0 is the recording's start (t0).

    The device is looked up again whenever it fails: a headset that switches to hands-free mode, a
    device unplugged mid-meeting, Dolby grabbing the endpoint. Time it could not record becomes silence,
    so every channel stays aligned with the clock and the recording never just stops."""

    def __init__(self, label: str, find_device, path: Path, t0: float, stop: threading.Event):
        super().__init__(daemon=True)
        self.label, self.find_device, self.path, self.t0, self.stop_event = label, find_device, path, t0, stop
        self.level = -120.0
        self.last_loud = 0.0
        self.error: str | None = None
        self.live = False
        self.device_name = ""
        self.device_id = ""
        self.last_alive = time.time()  # last time the level was above DEAD_DB
        self.reconnect = threading.Event()  # look the device up again now (the user picked another one)

    def run(self):
        warnings.simplefilter("ignore")  # soundcard warns on every loopback gap
        _com_init()
        with wave.open(str(self.path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(OUT_RATE)
            written = 0

            def pad_to_now(before: int = 0):
                nonlocal written
                behind = int((time.time() - self.t0) * OUT_RATE) - before - written
                if behind > OUT_RATE // 2:  # more than half a second missing: fill it with silence
                    w.writeframes(np.zeros(behind, dtype="<i2").tobytes())
                    written += behind

            while not self.stop_event.is_set():
                device = None
                try:
                    device = self.find_device()
                except Exception as e:
                    self.error = str(e)
                self.reconnect.clear()
                if device is None:
                    self.live, self.level, self.device_name, self.device_id = False, -120.0, "", ""
                    pad_to_now()
                    self.stop_event.wait(1)
                    continue
                try:
                    with device.recorder(samplerate=RATE, channels=1, blocksize=BLOCK) as rec:
                        self.error, self.live, self.device_name, self.device_id = None, True, device.name, device.id
                        self.last_alive = time.time()
                        while not self.stop_event.is_set() and not self.reconnect.is_set():
                            data = rec.record(numframes=BLOCK).reshape(-1)
                            self.level = _db(data)
                            if self.level > SILENT_DB:
                                self.last_loud = time.time()
                            if self.level > DEAD_DB:
                                self.last_alive = time.time()
                            # 48k -> 16k: averaging each 3 samples is a good enough low-pass for speech
                            n = len(data) // 3 * 3
                            down = data[:n].reshape(-1, 3).mean(axis=1)
                            pad_to_now(before=len(down))
                            w.writeframes((np.clip(down, -1, 1) * 32767).astype("<i2").tobytes())
                            written += len(down)
                except Exception as e:  # device gone or switched; look it up again in a second
                    self.error, self.live, self.level = str(e), False, -120.0
                    self.stop_event.wait(1)


def find_microphone(mic_id: str | None):
    """The chosen microphone, or Windows' default when none is chosen or the chosen one is unplugged."""
    if mic_id:
        m = next((m for m in sc.all_microphones(include_loopback=False) if m.id == mic_id), None)
        if m is not None:
            return m
    return sc.default_microphone()


def list_microphones(measure: float = 0.0) -> list[dict]:
    """Every input device, Windows' default first marked, with its level over `measure` seconds if asked
    (a muted or unused microphone reads around -90 dB, one that hears the room -50 or louder)."""
    _com_init()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        default = sc.default_microphone()
        out = []
        for m in sc.all_microphones(include_loopback=False):
            db = None
            if measure:
                try:
                    with m.recorder(samplerate=RATE, channels=1) as r:
                        db = round(_db(r.record(numframes=int(RATE * measure)).reshape(-1)), 1)
                except Exception:
                    db = None
            out.append({"id": m.id, "name": m.name, "default": m.id == default.id, "db": db})
    return out


def _loopback_finder(speaker_name: str):
    def find():
        return next((m for m in sc.all_microphones(include_loopback=True)
                     if m.isloopback and m.name == speaker_name), None)
    return find


class Recorder:
    """The microphone on one channel; the system audio of every output device (speakers, headset,
    Bluetooth, USB) mixed on the other. Teams plays the call to the communications device, which is often
    not Windows' default speaker, so listening to all of them is the only way not to miss it."""

    SCAN_SEC = 3

    def __init__(self):
        self._lock = threading.Lock()
        self._stop: threading.Event | None = None
        self._mic: _Channel | None = None
        self._loops: dict[str, _Channel] = {}
        self.started: datetime | None = None
        self.t0 = 0.0
        self.base: Path | None = None
        self.meeting_id: str | None = None
        self.expect_call = True  # an in-person meeting has no call audio, so silence there is no problem
        self.mic_id: str | None = None  # None = Windows' default microphone
        self.switched: dict | None = None  # the last automatic switch away from a dead microphone
        self._next_mic_check = 0.0

    @property
    def running(self) -> bool:
        return self._stop is not None

    def start(self, meeting_id: str | None = None) -> dict:
        _com_init()
        with self._lock:
            if self.running:
                return self.status()
            self.meeting_id = meeting_id
            self.started = datetime.now()
            self.t0 = time.time()
            self.base = BACKUPS / self.started.strftime("%Y-%m-%d_%H%M%S")
            self._stop = threading.Event()
            self._loops = {}
            self.switched, self._next_mic_check = None, 0.0
            self._mic = _Channel("mic", lambda: find_microphone(self.mic_id), self.base.with_suffix(".mic.wav"), self.t0, self._stop)
            self._mic.start()
            self._scan()
            threading.Thread(target=self._scanner, args=(self._stop,), daemon=True).start()
            return self.status()

    def set_mic(self, mic_id: str | None) -> None:
        """Use another microphone, also in the middle of a recording: the channel reconnects to it and the
        moment of the switch stays aligned with the clock."""
        self.mic_id = mic_id or None
        self._next_mic_check = 0.0
        if self.running and self._mic:
            self._mic.reconnect.set()

    def _watch_mic(self):
        """A microphone that reads dead silence (muted, or not the one in the room: a new webcam can take
        over as Windows' default) is switched to the loudest other microphone that hears something, so the
        recording works whichever microphone is connected. The switch is for this recording only."""
        ch, now = self._mic, time.time()
        if ch is None or not ch.live or now - ch.last_alive < MIC_SWITCH_SEC or now < self._next_mic_check:
            return
        self._next_mic_check = now + MIC_RECHECK_SEC
        alive = [m for m in list_microphones(0.5)
                 if m["id"] != ch.device_id and m["db"] is not None and m["db"] > DEAD_DB]
        if not alive or self._mic is not ch or not self.running:
            return
        best = max(alive, key=lambda m: m["db"])
        self.switched = {"from": ch.device_name, "to": best["name"], "at": round(now - self.t0)}
        self.set_mic(best["id"])

    def _scan(self):
        """Start a loopback channel for every output device we are not recording yet."""
        for spk in sc.all_speakers():
            if spk.name not in self._loops:
                ch = _Channel(spk.name, _loopback_finder(spk.name),
                              self.base.with_suffix(f".sys{len(self._loops)}.wav"), self.t0, self._stop)
                self._loops[spk.name] = ch
                ch.start()

    def _scanner(self, stop: threading.Event):
        _com_init()
        while not stop.wait(self.SCAN_SEC):
            try:
                with self._lock:
                    if self._stop is not stop:
                        continue
                    self._scan()
                self._watch_mic()  # outside the lock: measuring the microphones takes a second or two
            except Exception as e:  # never let device enumeration kill the recording
                print("recorder scan:", e)

    def stop(self) -> Path | None:
        """Stop and merge into one stereo file (mic, all system audio mixed). Returns its path."""
        with self._lock:
            if not self.running:
                return None
            self._stop.set()
            for ch in [self._mic, *self._loops.values()]:
                ch.join(5)
            out = self.base.with_suffix(".wav")
            try:
                _merge(self._mic.path, [ch.path for ch in self._loops.values()], out)
            finally:  # also when the merge failed (disk full): the recording did stop, and the channels are on disk
                self._stop, self._mic, self._loops, self.meeting_id = None, None, {}, None
            return out

    def final_path(self) -> Path | None:
        return self.base.with_suffix(".wav") if self.running else None

    def read_live(self, start: int) -> tuple[np.ndarray, np.ndarray]:
        """(mic, system) at 16 kHz from sample `start` up to what every channel has written so far,
        read from the files while they are still being recorded."""
        with self._lock:
            if not self.running:
                return np.zeros(0, np.float32), np.zeros(0, np.float32)
            mic_path, loop_paths = self._mic.path, [ch.path for ch in self._loops.values()]
        mic = _read_growing(mic_path, start)
        loops = [_read_growing(p, start) for p in loop_paths]
        n = len(mic)
        sysa = np.zeros(n, np.float32)
        for x in loops:
            x = x[:n]
            sysa[: len(x)] += x
        return mic, np.clip(sysa, -1, 1)

    def status(self) -> dict:
        if not self.running:
            return {"running": False}
        now = time.time()
        loops = list(self._loops.values())
        last_loud = max([ch.last_loud for ch in loops] + [self.t0])
        sys_quiet = now - last_loud
        loud = max(loops, key=lambda ch: ch.level, default=None)
        return {
            "running": True,
            "meeting_id": self.meeting_id,
            "started": self.started.isoformat(timespec="seconds"),
            "elapsed": now - self.t0,
            "mic_db": round(self._mic.level, 1),
            "mic_id": self.mic_id,
            "mic_warning": self._mic.live and now - self._mic.last_alive > MIC_DEAD_WARN_SEC,
            "mic_switched": self.switched,
            "sys_db": round(loud.level if loud else -120.0, 1),
            "sys_quiet_sec": round(sys_quiet),
            "sys_warning": self.expect_call and sys_quiet > SYSTEM_SILENCE_WARN_SEC,
            "expect_call": self.expect_call,
            "devices": {
                "mic": (self._mic.device_name or "המיקרופון") + ("" if self._mic.live else " (מתחבר מחדש)"),
                "system": loud.label if loud and loud.level > SILENT_DB else ", ".join(ch.label for ch in loops if ch.live),
                "outputs": [{"name": ch.label, "live": ch.live, "db": round(ch.level, 1)} for ch in loops],
            },
            "errors": [] if self._mic.live or not self._mic.error else [f"המיקרופון: {self._mic.error}"],
        }


def _read_growing(path: Path, start: int) -> np.ndarray:
    """Samples from `start` on, out of a mono 16-bit wav that is still being written (header is 44 bytes)."""
    try:
        with open(path, "rb") as f:
            f.seek(44 + start * 2)
            raw = f.read()
    except OSError:
        return np.zeros(0, np.float32)
    return np.frombuffer(raw[: len(raw) // 2 * 2], dtype="<i2").astype(np.float32) / 32768.0


def _merge(mic_path: Path, sys_paths: list[Path], out: Path) -> None:
    def read(p: Path) -> np.ndarray:
        try:
            with wave.open(str(p), "rb") as w:
                return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
        except (OSError, EOFError, wave.Error):
            return np.zeros(0, dtype="<i2")

    mic = read(mic_path)
    loops = [read(p) for p in sys_paths]
    # every channel starts at t0 and gaps are filled with silence; device clocks still drift a little,
    # so pad the shorter ones at the end
    n = max([len(mic)] + [len(x) for x in loops])
    mixed = np.zeros(n, dtype=np.int32)
    for x in loops:
        mixed[: len(x)] += x
    stereo = np.zeros((n, 2), dtype="<i2")
    stereo[: len(mic), 0] = mic
    stereo[:, 1] = np.clip(mixed, -32768, 32767)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(OUT_RATE)
        w.writeframes(stereo.tobytes())
    for p in [mic_path, *sys_paths]:
        p.unlink(missing_ok=True)


def rescue(final: Path) -> bool:
    """A recording that was cut off (crash, shutdown) left its channels unmerged: merge them into its file.
    Returns whether the file is there."""
    if final.exists():
        return True
    base = final.with_suffix("")
    mic, loops = base.with_suffix(".mic.wav"), sorted(final.parent.glob(base.name + ".sys*.wav"))
    if not mic.exists() and not loops:
        return False
    try:
        _merge(mic, loops, final)
    except (OSError, ValueError, MemoryError) as e:
        print("rescue of", final.name, "failed:", e)
    return final.exists()


def read_backup(path: str | Path) -> tuple[np.ndarray, np.ndarray]:
    """Return (mic, system) as float32 at 16 kHz."""
    with wave.open(str(path), "rb") as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").reshape(-1, w.getnchannels())
    data = data.astype(np.float32) / 32768.0
    if data.shape[1] == 1:
        return data[:, 0], np.zeros(len(data), dtype=np.float32)
    return data[:, 0], data[:, 1]


def list_backups() -> list[dict]:
    out = []
    for p in sorted(BACKUPS.glob("*.wav"), reverse=True):
        if p.name.count(".") > 1:  # .mic.wav / .sys.wav of a recording in progress
            continue
        try:
            start = datetime.strptime(p.stem, "%Y-%m-%d_%H%M%S")
        except ValueError:
            continue
        try:
            with wave.open(str(p), "rb") as w:
                dur = w.getnframes() / w.getframerate()
        except (OSError, EOFError, wave.Error, ZeroDivisionError):
            dur = 0.0  # a damaged or half-written file must not take the whole list (and the home page) down
        out.append({"path": str(p), "name": p.name, "start": start.isoformat(timespec="seconds"),
                    "duration": dur, "size": p.stat().st_size})
    return out


recorder = Recorder()
