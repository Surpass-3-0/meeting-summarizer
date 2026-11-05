"""Build the Surpass Word file with the skill's own build_summary.js, so the tool and the skill
always produce the same document."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

from . import jobs
from .config import CLIENTS_ROOT, NODE_MODULES, SKILL_DIR


class ExportError(RuntimeError):
    pass


def _safe(name: str) -> str:
    return re.sub(r'[<>:"/\\|?*]', "-", name).strip()


def _internal(details: dict) -> bool:
    return details.get("meeting_type") == "internal"


def _technical(details: dict) -> bool:
    style = details.get("summary_style") or ("technical" if _internal(details) else "formal")
    return style == "technical"


def output_path(details: dict, summary: dict) -> Path:
    who = "פנימית" if _internal(details) else details.get("client") or "ללא לקוח"
    folder = _safe(details.get("folder") or details.get("client") or "כללי")
    topic = summary.get("topic_short") or details.get("subject") or "פגישה"
    kind = "סיכום טכני" if _technical(details) else f"סיכום פגישה {who}"
    name = _safe(f"{kind} - {topic} - {details.get('date')}") + ".docx"
    return CLIENTS_ROOT / folder / "סיכומי פגישות" / name


def build(mid: str) -> Path:
    m = jobs.load(mid)
    summary = jobs.read_json(mid, "summary.json")
    if not summary:
        raise ExportError("אין עדיין סיכום לייצא.")
    d = m["details"]
    out = output_path(d, summary)
    # keep the file name of an earlier export, so a renamed topic does not leave a second copy behind
    if m.get("docx_path") and Path(m["docx_path"]).parent == out.parent:
        out = Path(m["docx_path"])
    out.parent.mkdir(parents=True, exist_ok=True)
    technical = _technical(d)
    spec = {
        "output": str(out).replace("\\", "/"),
        "title": "סיכום פגישה טכני" if technical else "סיכום פגישה",
        "subtitle": summary.get("subtitle") or f"{d.get('subject')} | {'Surpass' if _internal(d) else d.get('client')}",
        "footer": f"סיכום טכני | {d.get('subject') or 'Surpass'} | {d.get('date')}" if technical
        else f"סיכום פגישה פנימית | Surpass | {d.get('date')}" if _internal(d)
        else f"סיכום פגישה | {d.get('client')} | {d.get('date')}",
        "meta": summary.get("meta") or [],
        "sections": summary.get("sections") or [],
    }
    spec_path = jobs.folder(mid) / "spec.json"
    spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2), "utf-8")
    r = subprocess.run(
        ["node", str(SKILL_DIR / "scripts" / "build_summary.js"), str(spec_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env={**os.environ, "NODE_PATH": str(NODE_MODULES)},
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if r.returncode != 0:
        if "EBUSY" in r.stderr or "EPERM" in r.stderr:
            raise ExportError("הקובץ פתוח ב-Word. צריך לסגור אותו ולנסות שוב.")
        raise ExportError(f"בניית המסמך נכשלה: {r.stderr[-600:]}")
    jobs.update(mid, docx_path=str(out), docx_sig=signature(summary))
    return out


def signature(summary: dict | None) -> str:
    """What the Word file was built from, to tell when the summary changed after it."""
    return hashlib.sha1(json.dumps(summary or {}, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
