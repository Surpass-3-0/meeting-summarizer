"""Paths and settings. Everything the tool stores lives under DATA, except the original
Snipping Tool recordings (RECORDINGS_DIR) and the summaries themselves (SUMMARIES: one folder per client or
project, and in it one folder per meeting)."""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# MS_DATA, MS_SUMMARIES and MS_PORT point a test copy of the tool at its own data, so it never touches the real one
DATA = Path(os.environ.get("MS_DATA") or ROOT / "data")
MEETINGS = DATA / "meetings"
BACKUPS = DATA / "recordings"      # audio recorded by the tool itself
CHECKS = DATA / "checks"           # cached audio checks of Snipping Tool recordings
LESSONS = DATA / "lessons.md"                       # lessons for the formal (client) summaries
LESSONS_TECH = DATA / "lessons_technical.md"        # lessons for the technical (team) summaries
LESSONS_NATURAL = DATA / "lessons_natural.md"       # lessons for the natural (how the conversation went) summaries
LESSONS_BRIEF = DATA / "lessons_brief.md"           # lessons for the concise summaries, the way Or writes them
BRIEF_EXAMPLES = DATA / "examples" / "brief"        # summaries Or wrote himself, as text: what "the way Or writes" means
GLOSSARY = DATA / "glossary.json"  # names and terms whisper gets wrong, learned from Claude's transcript reviews
SETTINGS_FILE = DATA / "settings.json"

HOME = Path.home()
RECORDINGS_DIR = HOME / "Videos" / "Screen Recordings"
SKILL_DIR = HOME / ".claude" / "skills" / "meeting-summary"


def _clients_root() -> Path:
    """The Surpass folder with the client and project folders. Since 21/12/2026 it lives in OneDrive
    (OneDrive - Surpass 3.0\\Surpass); C:/Surpass where there is no such folder. MS_CLIENTS_ROOT overrides."""
    if os.environ.get("MS_CLIENTS_ROOT"):
        return Path(os.environ["MS_CLIENTS_ROOT"])
    onedrive = os.environ.get("OneDriveCommercial")
    if onedrive and (Path(onedrive) / "Surpass").is_dir():
        return Path(onedrive) / "Surpass"
    return Path("C:/Surpass")


CLIENTS_ROOT = _clients_root()
SUMMARIES = Path(os.environ.get("MS_SUMMARIES") or CLIENTS_ROOT / "סיכומי פגישות")
NODE_MODULES = ROOT / "node_modules"

PORT = int(os.environ.get("MS_PORT", 8765))

DEFAULTS = {
    "user_name": "עמית",
    "default_client": "חוצה ישראל",
    "frame_interval_sec": 15,
    "auto_draft": True,
    "whisper_model": "ivrit-ai/whisper-large-v3-turbo-ct2",  # or ivrit-ai/whisper-large-v3-ct2: ~3% better, 2x slower, 3.1GB
    "claude_model": "",  # empty: Claude Code's default
    "default_client_style": "formal",  # the style a client meeting starts with: "formal" or "brief"
    "auto_record": True,  # on approval, write the full record of the conversation into the meeting's sources folder
    "reviewer_name": "אור",
    "reviewer_email": "orl@surpass.co.il",
    "last_capture": None,  # the meeting type and monitors chosen last time
    "mic_id": None,  # the microphone to record from; None = Windows' default
    "live_transcribe": False,  # transcribe while recording; off: after "סיימתי" it waits for the user's OK, so the computer stays free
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
    """The folders a summary can be filed under: those that already exist in the central summaries folder,
    and the project folders under C:/Surpass."""
    skip = {"כלים", "כללי", "מדריכים", SUMMARIES.name}
    names = {p.name for p in CLIENTS_ROOT.iterdir() if p.is_dir() and p.name not in skip}
    if SUMMARIES.exists():
        names |= {p.name for p in SUMMARIES.iterdir() if p.is_dir()}
    return sorted(n for n in names if not n.startswith("."))
