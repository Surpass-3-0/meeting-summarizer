"""Watch the Snipping Tool folder: check every new recording's audio as soon as it is saved and
pop a Windows notification, so a silent recording is noticed right after the meeting, not days later.
Also warns once if the backup recorder hears nothing from the other side of the call."""
from __future__ import annotations

import json
import threading
import time
from datetime import datetime
from pathlib import Path

from . import audio
from .config import CHECKS, PORT, RECORDINGS_DIR
from .recorder import recorder

POLL_SEC = 8
TOAST_IF_NEWER_THAN_SEC = 15 * 60


def _cache_path(p: Path) -> Path:
    st = p.stat()
    return CHECKS / f"{p.stem}_{st.st_size}.json"


def cached_check(p: Path) -> dict | None:
    try:
        return json.loads(_cache_path(p).read_text("utf-8"))
    except (OSError, ValueError):
        return None


def check_recording(p: Path) -> dict:
    report, _ = audio.check(p)
    d = report.to_dict()
    _cache_path(p).write_text(json.dumps(d, ensure_ascii=False), "utf-8")
    return d


def list_recordings() -> list[dict]:
    if not RECORDINGS_DIR.exists():
        return []
    out = []
    for p in sorted(RECORDINGS_DIR.glob("*.mp4"), key=lambda x: x.stat().st_mtime, reverse=True):
        st = p.stat()
        c = cached_check(p)
        end = datetime.fromtimestamp(st.st_mtime)
        dur = c["duration_sec"] if c else None
        out.append({
            "path": str(p),
            "name": p.name,
            "size": st.st_size,
            "end": end.isoformat(timespec="seconds"),
            "start": datetime.fromtimestamp(st.st_mtime - dur).isoformat(timespec="seconds") if dur else None,
            "duration": dur,
            "check": {k: c[k] for k in ("status", "message", "speech_ratio")} if c else None,
        })
    return out


def toast(title: str, body: str, url: str | None = None) -> None:
    try:
        from win11toast import notify

        notify(title, body, on_click=url or f"http://127.0.0.1:{PORT}/", app_id="מסכם פגישות")
    except Exception as e:  # notifications are a nice-to-have; never break the watcher
        print("toast failed:", e)


class Watcher(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.sizes: dict[str, int] = {}
        self.sys_warned_for: str | None = None

    def run(self):
        while True:
            try:
                self.tick()
            except Exception as e:
                print("watcher:", e)
            time.sleep(POLL_SEC)

    def tick(self):
        self._recorder_warning()
        if not RECORDINGS_DIR.exists():
            return
        for p in RECORDINGS_DIR.glob("*.mp4"):
            size = p.stat().st_size
            if cached_check(p):
                continue
            # wait until the file stops growing (Snipping Tool is still writing it)
            if self.sizes.get(p.name) != size or size == 0:
                self.sizes[p.name] = size
                continue
            try:
                d = check_recording(p)
            except Exception as e:  # file still locked or broken
                print("check failed", p.name, e)
                continue
            if time.time() - p.stat().st_mtime < TOAST_IF_NEWER_THAN_SEC:
                url = f"http://127.0.0.1:{PORT}/#rec={p.name}"
                mins = round(d["duration_sec"] / 60)
                if d["status"] == "ok":
                    toast("ההקלטה נשמרה והשמע תקין", f"{mins} דקות. לחיצה פותחת את המסכם.", url)
                else:
                    toast("שים לב: בעיה בשמע של ההקלטה", d["message"], url)

    def _recorder_warning(self):
        s = recorder.status()
        if s.get("running") and s.get("sys_warning") and self.sys_warned_for != s["started"]:
            self.sys_warned_for = s["started"]
            toast("הקלטת הגיבוי לא שומעת את השיחה",
                  f"כבר {s['sys_quiet_sec'] // 60} דקות לא נשמע שמע מאף התקן שמע במחשב. "
                  "ההקלטה ממשיכה. אם בשיחה מדברים ואתה שומע אותם, בדוק שהשיחה לא מושתקת.")


watcher = Watcher()
