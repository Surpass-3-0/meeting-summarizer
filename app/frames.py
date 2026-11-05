"""Stills for Claude to see who is on the call, who is talking and what is shown: keyframes from a
Snipping Tool video, or screenshots of the monitors the user picked during a live meeting.

Names: f_HH-MM-SS.jpg by time in the meeting; with several monitors, f_HH-MM-SS_s2.jpg for the second one."""
from __future__ import annotations

import ctypes
import re
from ctypes import wintypes
from pathlib import Path
from typing import Callable

import av

WIDTH = 1280
SCREEN_WIDTH = 1600  # per monitor; readable for Claude and still small

# monitor rectangles must be in real pixels, the same ones ImageGrab uses
try:
    ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))  # per-monitor aware v2
except (AttributeError, OSError):
    pass


def frame_name(t: float, screen: int | None = None) -> str:
    t = int(t)
    suffix = f"_s{screen}" if screen and screen > 1 else ""
    return f"f_{t // 3600:02d}-{t % 3600 // 60:02d}-{t % 60:02d}{suffix}.jpg"


def frame_time(name: str) -> tuple[int, str]:
    """(seconds, suffix) from a frame file name."""
    m = re.match(r"f_(\d\d)-(\d\d)-(\d\d)(.*)\.jpg$", name)
    return (int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]), m[4]) if m else (0, "")


class _MONITORINFOEXW(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD), ("szDevice", wintypes.WCHAR * 32)]


def list_screens() -> list[dict]:
    """The monitors, primary first: [{id, n, name, primary, x, y, width, height}]. id is Windows' device
    name (\\\\.\\DISPLAY1), so a choice survives a monitor being added or removed."""
    out = []
    proc = ctypes.WINFUNCTYPE(ctypes.c_int, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    def cb(hmon, _hdc, _rect, _data):
        info = _MONITORINFOEXW()
        info.cbSize = ctypes.sizeof(info)
        ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(info))
        r = info.rcMonitor
        out.append({"id": info.szDevice, "primary": bool(info.dwFlags & 1),
                    "x": r.left, "y": r.top, "width": r.right - r.left, "height": r.bottom - r.top})
        return 1

    ctypes.windll.user32.EnumDisplayMonitors(None, None, proc(cb), 0)
    out.sort(key=lambda s: (not s["primary"], s["x"], s["y"]))
    for i, s in enumerate(out, 1):
        s["n"] = i
        s["name"] = f"מסך {i}" + (" (ראשי)" if s["primary"] else "")
    return out


def _grab(screen: dict):
    from PIL import ImageGrab

    x, y = screen["x"], screen["y"]
    img = ImageGrab.grab(bbox=(x, y, x + screen["width"], y + screen["height"]), all_screens=True)
    if img.width > SCREEN_WIDTH:
        img = img.resize((SCREEN_WIDTH, round(img.height * SCREEN_WIDTH / img.width)))
    return img.convert("RGB")


def grab_screens(out_dir: Path, t: float, screen_ids: list[str]) -> list[str]:
    """A screenshot of each chosen monitor, named by its time in the meeting."""
    if not screen_ids:
        return []
    names = []
    for s in list_screens():
        if s["id"] not in screen_ids:
            continue
        try:
            img = _grab(s)
        except OSError:  # screen locked, secure desktop
            continue
        out_dir.mkdir(parents=True, exist_ok=True)
        name = frame_name(t, s["n"] if len(screen_ids) > 1 else None)
        img.save(out_dir / name, quality=72)
        names.append(name)
    return names


def thumbnail(screen_id: str) -> bytes | None:
    """A small preview of a monitor, so the user can tell which one is which."""
    import io

    s = next((s for s in list_screens() if s["id"] == screen_id), None)
    if not s:
        return None
    img = _grab(s)
    img.thumbnail((360, 240))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=70)
    return buf.getvalue()


def extract(video: str | Path, out_dir: Path, every: float = 15,
            on_progress: Callable[[float], None] | None = None, offset: float = 0.0) -> list[str]:
    """Decode only keyframes (fast) and keep the first one at or after each N-second mark.
    offset: where this video starts in the meeting, so several recordings share one timeline."""
    out_dir.mkdir(parents=True, exist_ok=True)
    names = []
    with av.open(str(video)) as c:
        if not c.streams.video:
            return []
        stream = c.streams.video[0]
        stream.codec_context.skip_frame = "NONKEY"
        duration = float(c.duration / av.time_base) if c.duration else 0
        next_t = 0.0
        for frame in c.decode(stream):
            if frame.time is None or frame.time < next_t:
                continue
            h = round(frame.height * WIDTH / frame.width / 2) * 2
            img = frame.reformat(width=WIDTH, height=h).to_image()
            name = frame_name(frame.time + offset)
            img.save(out_dir / name, quality=72)
            names.append(name)
            next_t = (int(frame.time // every) + 1) * every
            if on_progress and duration:
                on_progress(min(1.0, frame.time / duration))
    return names
