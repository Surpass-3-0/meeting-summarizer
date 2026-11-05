"""Starts the tool's server in the background (no console window). Log: data/server.log"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
os.environ.setdefault("HF_HUB_OFFLINE", "1")  # the model is cached; skip the online check
os.environ.setdefault("PYTHONIOENCODING", "utf-8")

log = open(ROOT / "data" / "server.log", "a", encoding="utf-8", buffering=1)
sys.stdout = sys.stderr = log

import uvicorn  # noqa: E402

from app.config import PORT  # noqa: E402

uvicorn.run("app.server:app", host="127.0.0.1", port=PORT, log_level="warning")
