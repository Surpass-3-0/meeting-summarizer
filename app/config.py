"""Paths and settings. Everything the tool stores lives under DATA, except the original
Snipping Tool recordings (RECORDINGS_DIR) and the final Word files (client folders under CLIENTS_ROOT)."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
MEETINGS = DATA / "meetings"
BACKUPS = DATA / "recordings"      # audio recorded by the tool itself
CHECKS = DATA / "checks"           # cached audio checks of Snipping Tool recordings
LESSONS = DATA / "lessons.md"                       # lessons for the formal (client) summaries
LESSONS_TECH = DATA / "lessons_technical.md"        # lessons for the technical (team) summaries
GLOSSARY = DATA / "glossary.json"  # names and terms whisper gets wrong, learned from Claude's transcript reviews
SETTINGS_FILE = DATA / "settings.json"

HOME = Path.home()
RECORDINGS_DIR = HOME / "Videos" / "Screen Recordings"
SKILL_DIR = HOME / ".claude" / "skills" / "meeting-summary"
CLIENTS_ROOT = Path("C:/Surpass")
NODE_MODULES = ROOT / "node_modules"

PORT = 8765

DEFAULTS = {
    "user_name": "עמית",
    "default_client": "חוצה ישראל",
    "frame_interval_sec": 15,
    "auto_draft": True,
    "whisper_model": "ivrit-ai/whisper-large-v3-turbo-ct2",  # or ivrit-ai/whisper-large-v3-ct2: ~3% better, 2x slower, 3.1GB
    "claude_model": "",  # empty: Claude Code's default
    "reviewer_name": "אור",
    "reviewer_email": "orl@surpass.co.il",
    "last_capture": None,  # the meeting type and monitors chosen last time
    "mic_id": None,  # the microphone to record from; None = Windows' default
}

for d in (MEETINGS, BACKUPS, CHECKS):
    d.mkdir(parents=True, exist_ok=True)


def settings() -> dict:
    try:
        return {**DEFAULTS, **json.loads(SETTINGS_FILE.read_text("utf-8"))}
    except (OSError, ValueError):
        return dict(DEFAULTS)


def save_settings(values: dict) -> dict:
    merged = {**settings(), **{k: v for k, v in values.items() if k in DEFAULTS}}
    SETTINGS_FILE.write_text(json.dumps(merged, ensure_ascii=False, indent=2), "utf-8")
    return merged


def clients() -> list[str]:
    """Client folders under C:/Surpass that already have (or can hold) a meeting-summaries folder."""
    skip = {"כלים", "כללי", "מדריכים"}
    return sorted(p.name for p in CLIENTS_ROOT.iterdir() if p.is_dir() and p.name not in skip)
