"""Meeting store: one folder per meeting under data/meetings/<id>/.

meeting.json      details, notes, status, progress, source files
transcript.json   [{start, end, text, side?}]
audio.npy         decoded 16 kHz audio, reused when re-transcribing (media, deleted on approval)
frames/           video stills every N seconds, for Claude to see who is talking (media)
draft.json        Claude's first draft (kept, to learn from the corrections)
summary.json      the current, edited summary
record.json       the full record of the conversation, written on approval (kept)
"""
from __future__ import annotations

import json
import threading
import time
from datetime import datetime
from pathlib import Path

from .config import MEETINGS

_lock = threading.RLock()
# progress lives in memory too, so polling does not hit the disk on every tick
_progress: dict[str, dict] = {}
# the full record is written next to the meeting's own work, so the summary can still be corrected meanwhile
_record: dict[str, str] = {}


def new_id(when: datetime | None = None) -> str:
    base = (when or datetime.now()).strftime("%Y-%m-%d_%H%M")
    mid, n = base, 1
    while (MEETINGS / mid).exists():
        n += 1
        mid = f"{base}_{n}"
    return mid


def folder(mid: str) -> Path:
    p = (MEETINGS / mid).resolve()
    if p.parent != MEETINGS.resolve():
        raise ValueError("bad meeting id")
    return p


def create(sources: list[dict], recorded_start: datetime | None, duration: float | None) -> dict:
    """sources: the meeting's recordings, in time order. Each is
    {kind: video|audio|live, path, start (iso), duration, offset (sec from the meeting start), status, done_until}."""
    with _lock:
        mid = new_id(recorded_start)
        folder(mid).mkdir(parents=True)
        m = {
            "id": mid,
            "created": datetime.now().isoformat(timespec="seconds"),
            "status": "new",
            "sources": sources,
            "recorded_start": recorded_start.isoformat(timespec="seconds") if recorded_start else None,
            "duration": duration,
            "details": {
                "meeting_type": "client",  # or "internal": Surpass only
                "client": "",   # as it appears in the document, e.g. חוצה ישראל
                "folder": "",   # folder under C:/Surpass where the Word file is saved
                "subject": "",
                "date": (recorded_start or datetime.now()).strftime("%d.%m.%Y"),
                "topic": "",
                "invitees": [],
                "attended": [],
                "organizer": "",
            },
            "notes": "",
            "hotwords": "",
            "audio_check": None,
            "audio_used": None,
            "questions": [],
            "chat": [],
            "docx_path": None,
            "approved_at": None,
            "purged": None,
            "error": None,
        }
        save(m)
        return m


def load(mid: str) -> dict:
    with _lock:
        m = json.loads((folder(mid) / "meeting.json").read_text("utf-8"))
        if "sources" not in m:  # meetings from before multi-recording support
            old = m.pop("source", None) or {}
            m["sources"] = [{"kind": k, "path": old[k], "start": m.get("recorded_start"), "duration": m.get("duration"),
                             "offset": 0.0, "status": "done", "done_until": m.get("duration") or 0}
                            for k in ("video", "audio") if old.get(k)]
        m["progress"] = _progress.get(mid)
        m["record_progress"] = _record.get(mid)
        return m


def save(m: dict) -> None:
    with _lock:
        data = {k: v for k, v in m.items() if k not in ("progress", "record_progress")}
        p = folder(m["id"]) / "meeting.json"
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf-8")
        _replace(tmp, p)


def _replace(tmp: Path, p: Path) -> None:
    """Swap the new file in. Windows refuses while someone (an antivirus, the indexer, a reader) has it open,
    which passes in a moment."""
    for k in range(20):
        try:
            tmp.replace(p)
            return
        except PermissionError:
            if k == 19:
                raise
            time.sleep(0.05)


def update(mid: str, **fields) -> dict:
    with _lock:
        m = load(mid)
        for k, v in fields.items():
            if isinstance(v, dict) and isinstance(m.get(k), dict):
                m[k] = {**m[k], **v}
            else:
                m[k] = v
        save(m)
        return m


def set_progress(mid: str, stage: str, pct: float | None = None, message: str = "") -> None:
    _progress[mid] = {"stage": stage, "pct": pct, "message": message, "at": time.time()}


def claim(mid: str, stage: str, message: str = "") -> bool:
    """Take the meeting for one action. False when another one is running, also for two clicks at the same moment."""
    with _lock:
        if mid in _progress:
            return False
        set_progress(mid, stage, None, message)
        return True


def set_record(mid: str, message: str | None) -> None:
    if message is None:
        _record.pop(mid, None)
    else:
        _record[mid] = message


def claim_record(mid: str, message: str) -> bool:
    with _lock:
        if mid in _record:
            return False
        _record[mid] = message
        return True


def record_busy(mid: str) -> bool:
    return mid in _record


def clear_progress(mid: str) -> None:
    _progress.pop(mid, None)


def busy(mid: str) -> bool:
    return mid in _progress


def read_json(mid: str, name: str, default=None):
    p = folder(mid) / name
    try:
        return json.loads(p.read_text("utf-8"))
    except (OSError, ValueError):
        return default


def write_json(mid: str, name: str, data) -> None:
    with _lock:  # through a temporary file: a reader, or a crash in the middle, never sees half a file
        p = folder(mid) / name
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), "utf-8")
        _replace(tmp, p)


def all_meetings() -> list[dict]:
    out = []
    for p in sorted(MEETINGS.iterdir(), reverse=True):
        if (p / "meeting.json").exists():
            try:
                out.append(load(p.name))
            except (OSError, ValueError):
                pass
    return out
