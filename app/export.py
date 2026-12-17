"""Build the Surpass Word file with the skill's own build_summary.js, so the tool and the skill
always produce the same document.

Everything of one meeting sits in one folder of the central summaries folder:
  <SUMMARIES>/<client or project>/<YYYY-MM-DD> - <topic>/
      סיכום ... .docx + .pdf     the summary
      מקורות/                    the full record of the conversation and the transcript (see sources.py)
      גרסאות קודמות/             an earlier file that was corrected by hand or written in another style"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
from datetime import datetime
from pathlib import Path

from . import jobs
from .config import NODE_MODULES, SKILL_DIR, SUMMARIES, settings

SOURCES_DIR = "מקורות"
OLD_DIR = "גרסאות קודמות"
MAX_TOPIC = 50  # characters, so the longest path in a meeting's folder stays under Windows' 260

_locks: dict[str, threading.RLock] = {}
_place_lock = threading.RLock()  # choosing (or moving) a meeting's folder
_word_lock = threading.Lock()    # one PDF export at a time: Word handles two at once badly


class ExportError(RuntimeError):
    pass


def lock(mid: str) -> threading.RLock:
    """One build at a time per meeting."""
    return _locks.setdefault(mid, threading.RLock())


def _safe(name: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", str(name))).strip(" .")


def _internal(details: dict) -> bool:
    return details.get("meeting_type") == "internal"


def style_of(details: dict, summary: dict | None = None) -> str:
    """The style the summary was written in, else the one chosen for the meeting. Unless the user chose,
    an internal meeting gets the technical one.

    formal: the Surpass client summary.  brief: the concise one, the way Or writes it.
    technical: a working summary for the team.  natural: the conversation as it went, in its own design."""
    s = (summary or {}).get("style") or details.get("summary_style")
    return s or ("technical" if _internal(details) else settings().get("default_client_style") or "formal")


def topic_of(details: dict, summary: dict | None) -> str:
    t = _safe((summary or {}).get("topic_short") or details.get("subject") or "פגישה")
    if len(t) > MAX_TOPIC:
        t = t[:MAX_TOPIC + 1].rsplit(" ", 1)[0][:MAX_TOPIC]
    return t.rstrip(" .-") or "פגישה"


def _iso_date(m: dict) -> str:
    date = (m["details"].get("date") or "").strip()
    for fmt in ("%d.%m.%Y", "%d.%m.%y", "%d/%m/%Y"):
        try:
            return datetime.strptime(date, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return (m.get("recorded_start") or m.get("created") or "")[:10] or _safe(date) or "ללא תאריך"


def date_of(m: dict) -> str:
    """The meeting's date as it is written in file names and documents: DD.MM.YYYY."""
    iso = _iso_date(m)
    try:
        return datetime.strptime(iso, "%Y-%m-%d").strftime("%d.%m.%Y")
    except ValueError:
        return iso


def group_of(details: dict) -> str:
    return _safe(details.get("folder") or details.get("client") or "כללי") or "כללי"


def file_name(m: dict, summary: dict) -> str:
    d = m["details"]
    who = "פנימית" if _internal(d) else d.get("client") or d.get("folder") or "ללא לקוח"
    kind = {"technical": "סיכום טכני", "natural": "סיכום שיחה"}.get(style_of(d, summary), f"סיכום פגישה {who}")
    return _safe(f"{kind} - {topic_of(d, summary)} - {date_of(m)}") + ".docx"


# ---------- the meeting's folder ----------

def meeting_dir(mid: str) -> Path:
    """The meeting's own folder, created on first use. It keeps its name afterwards (a renamed topic does not
    leave a second folder behind), and moves when the user files the meeting under another client or date."""
    with _place_lock:
        m = jobs.load(mid)
        d = m["details"]
        group, iso = SUMMARIES / group_of(d), _iso_date(m)
        cur = Path(m["out_dir"]) if m.get("out_dir") else None
        if cur and cur.exists():
            if cur.parent == group and cur.name.startswith(iso):
                return cur
            name = cur.name.split(" - ", 1)[-1]
            return _move_dir(mid, cur, _free(group / f"{iso} - {name}"))
        out = _free(group / f"{iso} - {topic_of(d, jobs.read_json(mid, 'summary.json'))}")
        try:
            out.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            raise ExportError(f"לא הצלחתי ליצור את תיקיית הסיכום: {e}")
        jobs.update(mid, out_dir=str(out))
        return out


def _free(p: Path, ext: str = "") -> Path:
    """p, or "p (2)" when the name is taken (another meeting on the same day and topic)."""
    out, n = p, 1
    while out.exists():
        n += 1
        out = p.with_name(f"{p.name[: len(p.name) - len(ext)]} ({n}){ext}")
    return out


PATH_FIELDS = ("docx_path", "pdf_path", "record_path", "record_pdf", "transcript_path")


def _move_dir(mid: str, src: Path, dst: Path) -> Path:
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        src.rename(dst)
    except OSError:
        raise ExportError("אי אפשר להעביר את תיקיית הסיכום, כי קובץ ממנה פתוח. צריך לסגור אותו ולנסות שוב.")
    m = jobs.load(mid)
    moved = {"out_dir": str(dst)}
    for k in PATH_FIELDS:
        p = Path(m[k]) if m.get(k) else None
        if p and src in p.parents:
            moved[k] = str(dst / p.relative_to(src))
    jobs.update(mid, **moved)
    return dst


def keep_old(out_dir: Path, files: list[Path], note: str = "") -> None:
    """Put a copy of earlier files aside before they are written over."""
    for f in files:
        if not f.exists():
            continue
        try:
            old = out_dir / OLD_DIR
            old.mkdir(exist_ok=True)
            stamp = datetime.fromtimestamp(f.stat().st_mtime).strftime("%d.%m %H-%M")
            tail = f" ({note + ', ' if note else ''}{stamp}){f.suffix}"
            room = 252 - len(str(old)) - len(tail)  # Windows' limit for a whole path is 260
            shutil.copy2(f, _free(old / (f.stem[:max(room, 20)].rstrip(" .-") + tail), f.suffix))
        except OSError as e:
            raise ExportError(f"לא הצלחתי לשמור עותק של הגרסה הקודמת: {e}")


STYLE_NAME = {"formal": "פורמלי", "technical": "טכני", "natural": "טבעי"}  # the brief style's name stays out of file names


def edited_by_hand(m: dict) -> bool:
    """The Word file was changed after the tool built it (or it was not built by this version of the tool)."""
    p = Path(m["docx_path"]) if m.get("docx_path") else None
    if not p or not p.exists():
        return False
    return not m.get("docx_mtime") or abs(p.stat().st_mtime - m["docx_mtime"]) > 2


def build(mid: str) -> Path:
    with lock(mid):
        summary = jobs.read_json(mid, "summary.json")
        if not summary:
            raise ExportError("אין עדיין סיכום לייצא.")
        folder = meeting_dir(mid)
        m = jobs.load(mid)  # after meeting_dir, which may have moved the files
        style = style_of(m["details"], summary)
        out = folder / file_name(m, summary)
        # keep the file name of an earlier export, so a renamed topic does not leave a second copy behind
        # (only for the same kind of summary: a natural one next to the Surpass one is a file of its own)
        old = Path(m["docx_path"]) if m.get("docx_path") else None
        if old and old.parent == folder and old.exists():
            if _kind(old.name) == _kind(out.name) and old.stem.endswith(date_of(m)):
                out = old
        made = dict(m.get("made") or {})  # the summaries this tool built in the folder: name -> when and in which style
        if old and old.parent == folder and old.name not in made and m.get("docx_mtime"):
            made[old.name] = {"mtime": m["docx_mtime"], "style": m.get("docx_style")}
        if out.exists():
            # written in another style, or changed outside the tool (someone corrected it in Word): never lost
            was = made.get(out.name) or {}
            hand = not was.get("mtime") or abs(out.stat().st_mtime - was["mtime"]) > 2
            if hand or (was.get("style") and was["style"] != style):
                keep_old(folder, [out, out.with_suffix(".pdf")], "תוקן ידנית" if hand else STYLE_NAME.get(was["style"], ""))
        elif out.with_suffix(".pdf").exists():  # the Word file was renamed or removed outside the tool, the PDF was not
            keep_old(folder, [out.with_suffix(".pdf")])
        write_docx(mid, "spec.json", summary_spec(m, summary, out), natural=style == "natural")
        made[out.name] = {"mtime": out.stat().st_mtime, "style": style}
        # the same summary under an earlier date or in another style: only the current one stays in view
        # (a natural summary next to a Surpass one is a document of its own, so those two stay side by side)
        earlier = [folder / n for n in {*made, *([old.name] if old and old.parent == folder else [])} if n != out.name]
        for f in earlier:
            if _natural(f) == _natural(out):
                put_aside(folder, [f, f.with_suffix(".pdf")])
        jobs.update(mid, docx_path=str(out), docx_sig=signature(summary), docx_style=style,
                    docx_mtime=out.stat().st_mtime, made={n: x for n, x in made.items() if (folder / n).exists()})
        pdf, err = to_pdf(out)
        jobs.update(mid, pdf_path=str(pdf) if pdf else None, pdf_error=err)
        return out


def _natural(f: Path) -> bool:
    return _kind(f.name) == "סיכום שיחה"


def put_aside(out_dir: Path, files: list[Path]) -> None:
    """Move earlier files to the folder of earlier versions. A file that is open stays where it is."""
    for f in files:
        try:
            if f.exists():
                (out_dir / OLD_DIR).mkdir(exist_ok=True)
                f.rename(_free(out_dir / OLD_DIR / f.name, f.suffix))
        except OSError as e:
            print("could not put aside", f.name, e)


def _kind(name: str) -> str:
    return re.match(r"(?:סיכום (?:פגישה|טכני|שיחה))?", name)[0]


def summary_spec(m: dict, summary: dict, out: Path) -> dict:
    d = m["details"]
    style = style_of(d, summary)
    date = date_of(m)
    who = "Surpass" if _internal(d) else d.get("client") or d.get("folder") or "Surpass"
    subtitle = summary.get("subtitle") or f"{d.get('subject') or 'פגישה'} | {who}"
    footer = (f"סיכום שיחה  ·  {subtitle}  ·  {date}" if style == "natural"
              else f"סיכום טכני | {d.get('subject') or 'Surpass'} | {date}" if style == "technical"
              else f"סיכום פגישה פנימית | Surpass | {date}" if _internal(d)
              else f"סיכום פגישה | {who} | {date}")
    meta = [[str(r[0]), str(r[1])] for r in summary.get("meta") or []
            if isinstance(r, list) and len(r) == 2 and (r[0] or r[1])]
    sections = [clean_section(s, style) for s in summary.get("sections") or [] if isinstance(s, dict)]
    spec = {
        "output": str(out).replace("\\", "/"),
        "title": {"technical": "סיכום פגישה טכני", "natural": "סיכום שיחה"}.get(style, "סיכום פגישה"),
        "subtitle": subtitle,
        "footer": footer,
        "meta": meta or [["תאריך", date]],
        "sections": [s for s in sections if s["title"] or s["items"]],
    }
    if style == "brief":
        spec["numbered"] = False
    return spec


def write_docx(mid: str, spec_name: str, spec: dict, natural: bool = False) -> None:
    jobs.write_json(mid, spec_name, spec)
    # the natural summary has its own pastel design (the tool's builder); the others are on the Surpass template
    builder = Path(__file__).parent / "build_natural.js" if natural else SKILL_DIR / "scripts" / "build_summary.js"
    try:
        r = subprocess.run(
            ["node", str(builder), str(jobs.folder(mid) / spec_name)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
            env={**os.environ, "NODE_PATH": str(NODE_MODULES)},
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        raise ExportError(f"בניית המסמך נכשלה: {e}")
    if r.returncode != 0:
        if "EBUSY" in r.stderr or "EPERM" in r.stderr:
            raise ExportError("הקובץ פתוח ב-Word. צריך לסגור אותו ולנסות שוב.")
        raise ExportError(f"בניית המסמך נכשלה: {r.stderr[-600:]}")


_NUM = re.compile(r"^\s*\d+\s*[.)]\s*")


def clean_section(section: dict, style: str = "formal") -> dict:
    """What the builder can draw: no number in the title (it numbers the sections itself, so a title Claude already
    numbered would read "2. 1. ..."), and nothing empty or half-filled left over from editing."""
    out = {**section, "title": _NUM.sub("", str(section.get("title") or "")), "items": []}
    for it in section.get("items") or []:
        it = _clean_item(it, style)
        if it is not None:
            out["items"].append(it)
    return out


def _text(v) -> str:
    return str(v if v is not None else "").strip()


def _clean_item(it, style: str):
    if isinstance(it, str):
        return it if it.strip() else None
    if not isinstance(it, dict):
        return None
    if "nested" in it:
        items = [x for x in (_clean_item(n, style) for n in it["nested"] or []) if x is not None]
        items = [x if isinstance(x, str) or {"owner", "bold", "by"} & set(x) else _text(next(iter(x.values()), "")) for x in items]
        return {"nested": items} if items else None
    if "tasks" in it:
        rows = [[_text(c) for c in (list(r) + ["", "", ""])[:3]] for r in it["tasks"] or [] if isinstance(r, list)]
        rows = [r for r in rows if any(r)]
        return {"tasks": rows} if rows else None
    if "table" in it:
        return _clean_table(it)
    if "by" in it:  # a step: the task and then, in bold, who it is on
        by, text = _text(it.get("by")), _text(it.get("text"))
        if style == "natural" or not (by and text):
            return " - ".join(x for x in (text, by) if x) or None
        return {"text": text, "by": by}
    if "owner" in it:
        owner, text = _text(it.get("owner")), _text(it.get("text"))
        return {"owner": owner, "text": text} if owner else text or None
    if "image" in it:
        return it
    for k in ("sub", "p", "bold"):
        if k in it:
            return {k: _text(it[k])} if _text(it[k]) else None
    for k in ("quote", "callout", "text"):  # drawn as such only in the natural design
        if k in it:
            if not _text(it[k]):
                return None
            return it if style == "natural" and k != "text" else _text(it[k])
    return None


CONTENT_W = 9026  # the width of the text on the page, in the builder's units


def _clean_table(it: dict):
    """Every row with the same number of cells and widths that add up to the page, or the builder fails."""
    t = it["table"] if isinstance(it["table"], dict) else {}
    rows = [r for r in t.get("rows") or [] if isinstance(r, list) and r]
    if not rows:
        return None
    n = max(len(r) for r in rows)
    rows = [[_text(c) for c in r] + [""] * (n - len(r)) for r in rows]
    w = t.get("widths") or []
    if len(w) != n or not all(isinstance(x, (int, float)) and x > 0 for x in w):
        w = [1] * n
    total = sum(w)
    w = [round(x * CONTENT_W / total) for x in w]
    w[-1] += CONTENT_W - sum(w)
    return {"table": {**t, "widths": w, "rows": rows}}


def to_pdf(docx: Path) -> tuple[Path | None, str | None]:
    """Export the Word file to a PDF next to it, through Word itself (the skill's script), so the company
    fonts are embedded. The summary goes out as a PDF; a failure here leaves the Word file as it is."""
    pdf = docx.with_suffix(".pdf")
    with _word_lock:
        before = pdf.stat().st_mtime if pdf.exists() else 0  # an older PDF left in place is not a success
        try:
            r = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                 str(SKILL_DIR / "scripts" / "export_pdf.ps1"), "-Docx", str(docx), "-Pdf", str(pdf)],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except (OSError, subprocess.TimeoutExpired) as e:
            return None, f"יצירת ה-PDF נכשלה: {e}"
    if r.returncode != 0 or not pdf.exists() or pdf.stat().st_mtime <= before:
        detail = (r.stderr or r.stdout).strip()
        if "being used" in detail or "בשימוש" in detail or "locked" in detail.lower():
            return None, "קובץ ה-PDF פתוח בתוכנה אחרת. צריך לסגור אותו וללחוץ שוב על עדכון הקובץ."
        return None, f"יצירת ה-PDF נכשלה: {detail[-400:]}"
    return pdf, None


def signature(summary: dict | None) -> str:
    """What the Word file was built from, to tell when the summary changed after it."""
    s = {k: v for k, v in (summary or {}).items() if k != "style"}
    return hashlib.sha1(json.dumps(s, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
