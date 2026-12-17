"""Local web server for the tool: http://127.0.0.1:8765"""
from __future__ import annotations

import os
import subprocess
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Body, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import checkup, docx_review, frames, glossary, jobs, pipeline, transcribe
from .claude_engine import lessons_file, logged_in
from .config import (BACKUPS, CLIENTS_ROOT, DATA, GLOSSARY, HOME, MEETINGS, PORT, RECORDINGS_DIR, ROOT, SUMMARIES, clients,
                     save_settings, settings)
from .export import ExportError, build, edited_by_hand, style_of
from .export import signature as export_signature
from .recorder import list_backups, list_microphones, recorder
from .watcher import check_recording, list_recordings, watcher

WEB = ROOT / "web"
HF_CACHE = HOME / ".cache" / "huggingface" / "hub"


@asynccontextmanager
async def lifespan(_app):
    _lower_priority()
    recorder.mic_id = settings().get("mic_id")  # the microphone the user picked, None = Windows' default
    if not os.environ.get("MS_NO_WATCH"):  # a test copy leaves the recordings folder to the real tool
        watcher.start()
    pipeline.recover_interrupted()
    yield
    if recorder.running:
        recorder.stop()  # the meeting is processed from the saved file at the next start


def _lower_priority():
    """Below-normal priority: transcription uses every core, and Teams must stay smooth during a call."""
    import ctypes

    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)


def _used() -> dict[str, str]:
    """recording path -> id of the meeting it belongs to"""
    return {s["path"]: m["id"] for m in jobs.all_meetings() for s in m["sources"]}


app = FastAPI(lifespan=lifespan)


@app.exception_handler(pipeline.Busy)
async def _is_busy(_request, e):
    return JSONResponse({"detail": str(e)}, status_code=409)


app.mount("/static", StaticFiles(directory=WEB), name="static")

LOCAL_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
LOCAL_ORIGINS = {f"http://{h}" for h in LOCAL_HOSTS}


@app.middleware("http")
async def only_this_page(request, call_next):
    """The server listens on 127.0.0.1 only, but a web page open in the browser can still send requests to it.
    Accept only the tool's own page: a foreign Host header (DNS rebinding) or a request sent by another site
    (approve, delete, open a file...) is refused. Opening the tool from a toast or a bookmark still works."""
    if request.headers.get("host") not in LOCAL_HOSTS:
        return Response("forbidden", status_code=403)
    origin = request.headers.get("origin")
    site = request.headers.get("sec-fetch-site")
    navigation = request.method == "GET" and request.headers.get("sec-fetch-mode") == "navigate"
    if (origin and origin not in LOCAL_ORIGINS) or (site in ("cross-site", "same-site") and not navigation):
        return Response("forbidden", status_code=403)
    response = await call_next(request)
    if request.url.path.startswith("/static/") or request.url.path == "/":
        # check for a newer version on every load (a cheap ETag check), so an update shows without Ctrl+F5
        response.headers["Cache-Control"] = "no-cache"
    return response


def _meeting(mid: str) -> dict:
    try:
        return jobs.load(mid)
    except (OSError, ValueError):
        raise HTTPException(404, "הפגישה לא נמצאה")


def _busy(mid: str):
    if jobs.busy(mid):
        raise pipeline.Busy(pipeline.BUSY)


@app.get("/")
def index():
    # version the asset URLs by file time, so the browser never runs an old app.js after an update
    html = (WEB / "index.html").read_text("utf-8")
    for name in ("app.js", "style.css"):
        html = html.replace(f"/static/{name}", f"/static/{name}?v={int((WEB / name).stat().st_mtime)}")
    return HTMLResponse(html, headers={"Cache-Control": "no-store"})


# ---------- overview ----------

@app.get("/api/state")
def state():
    meetings = jobs.all_meetings()
    used = _used()
    recs = list_recordings()
    for r in recs:
        r["meeting"] = used.get(r["path"])
    backups = list_backups()
    for b in backups:
        b["meeting"] = used.get(b["path"])
    return {
        "recordings": recs,
        "backups": backups,
        "meetings": [_summary_row(m) for m in meetings],
        "recorder": recorder.status(),
        "clients": clients(),
        "settings": settings(),
        "paths": {"recordings": str(RECORDINGS_DIR), "data": str(DATA), "summaries": str(SUMMARIES)},
    }


def _summary_row(m: dict) -> dict:
    d = m["details"]
    return {"id": m["id"], "status": m["status"], "subject": d.get("subject"), "client": d.get("client"),
            "date": d.get("date"), "progress": m.get("progress"), "audio": (m.get("audio_check") or {}).get("status"),
            "error": m.get("error"), "purged": bool(m.get("purged")), "folder": d.get("folder"),
            "record": m.get("record_progress"), "start": m.get("recorded_start") or m.get("created"),
            "media_left": m["status"] == "approved" and not m.get("cleanup_skipped") and pipeline.has_media(m),
            "held": any(s["status"] == "held" for s in m["sources"])}


@app.post("/api/check")
def check(path: str = Body(..., embed=True)):
    p = Path(path)
    if p.resolve().parent != RECORDINGS_DIR.resolve() or not p.exists():
        raise HTTPException(400, "קובץ לא מוכר")
    return check_recording(p)


# ---------- meetings ----------

def _check_recording_path(p: str):
    pp = Path(p)
    if pp.resolve().parent not in (RECORDINGS_DIR.resolve(), BACKUPS.resolve()) or not pp.exists():
        raise HTTPException(400, "קובץ לא מוכר")


@app.post("/api/meetings")
def create_meeting(paths: list[str] = Body([]), notes_only: bool = Body(False)):
    for p in paths:
        _check_recording_path(p)
    if not (paths or notes_only):
        raise HTTPException(400, "צריך לבחור הקלטה")
    return pipeline.start_meeting(paths, notes_only)


@app.post("/api/live/start")
def live_start(mid: str | None = Body(None), capture: dict | None = Body(None)):
    if mid:
        _meeting(mid)
    try:
        return pipeline.start_live(mid, capture)
    except Exception as e:
        raise HTTPException(400, f"לא הצלחתי להתחיל להקליט: {e}")


@app.post("/api/live/stop")
def live_stop(mid: str = Body(..., embed=True)):
    _meeting(mid)
    try:
        return pipeline.stop_live(mid)
    except RuntimeError as e:
        raise HTTPException(400, str(e))


@app.put("/api/meetings/{mid}/capture")
def put_capture(mid: str, capture: dict = Body(..., embed=True)):
    _meeting(mid)
    return pipeline.set_capture(mid, capture)["capture"]


@app.get("/api/screens")
def screens():
    return frames.list_screens()


@app.get("/api/screens/thumb")
def screen_thumb(id: str):
    data = frames.thumbnail(id)
    if not data:
        raise HTTPException(404)
    return Response(data, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@app.post("/api/meetings/{mid}/attach")
def attach(mid: str, path: str = Body(..., embed=True)):
    _meeting(mid)
    _check_recording_path(path)
    if path in _used():
        raise HTTPException(400, "ההקלטה כבר שייכת לפגישה")
    try:
        return pipeline.attach(mid, path)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/meetings/{mid}/segment")
def fix_segment(mid: str, i: int = Body(...), text: str = Body(...)):
    _meeting(mid)
    try:
        pipeline.fix_segment(mid, i, text)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"ok": True}


@app.get("/api/meetings/{mid}")
def get_meeting(mid: str):
    m = _meeting(mid)
    m["transcript"] = jobs.read_json(mid, "transcript.json", [])
    m["transcript_fixed"] = jobs.read_json(mid, "transcript_fixed.json")
    m["summary"] = jobs.read_json(mid, "summary.json")
    m["has_draft"] = (jobs.folder(mid) / "draft.json").exists()
    m["has_prev"] = (jobs.folder(mid) / "summary_prev.json").exists()
    # the Word file is behind the summary (unknown for files exported before this was tracked)
    m["docx_stale"] = bool(m.get("docx_path") and m.get("docx_sig") and export_signature(m["summary"]) != m["docx_sig"])
    m["docx_edited"] = edited_by_hand(m) and bool(m.get("docx_mtime"))
    m["has_record"] = (jobs.folder(mid) / "record.json").exists()
    m["style"] = style_of(m["details"], m["summary"])
    for k in ("docx_path", "pdf_path", "record_path", "record_pdf", "transcript_path", "out_dir"):
        if m.get(k) and not Path(m[k]).exists():
            m[k] = None  # moved or deleted outside the tool: don't offer to open it
    fdir = jobs.folder(mid) / "frames"
    m["frames"] = sorted(p.name for p in fdir.glob("*.jpg")) if fdir.exists() else []
    m["media"] = pipeline.media_files(mid)
    m["kept"] = pipeline.kept_files(mid)
    return m


@app.patch("/api/meetings/{mid}")
def patch_meeting(mid: str, body: dict = Body(...)):
    """Save what the user changed, and only that: `details` carries just the fields that were edited."""
    _meeting(mid)
    with jobs._lock:
        m = jobs.load(mid)
        fields = {k: body[k] for k in ("details", "notes", "hotwords", "topics") if k in body}
        if fields.get("details"):  # the calendar lookup leaves these alone
            fields["touched"] = sorted(set(m.get("touched") or []) | set(fields["details"]))
        if fields:
            jobs.update(mid, **fields)
        if body.get("summary"):
            if (m["progress"] or {}).get("stage") in ("draft", "refine"):
                raise pipeline.Busy("Claude כותב עכשיו את הסיכום, אז אי אפשר לשמור בו שינויים עד שיסיים.")
            cur = jobs.read_json(mid, "summary.json") or {}
            style = body["summary"].get("style") or cur.get("style")
            jobs.write_json(mid, "summary.json", {**body["summary"], **({"style": style} if style else {})})
    return {"ok": True}


@app.post("/api/meetings/{mid}/transcribe")
def transcribe_now(mid: str):
    """The user approved the transcription of a recording that waits after "סיימתי"."""
    _meeting(mid)
    return pipeline.start_transcription(mid)


@app.post("/api/meetings/{mid}/draft")
def draft(mid: str):
    """Write the summary now, or as soon as the recordings are processed."""
    m = _meeting(mid)
    if (m["status"] not in ("recording", "processing", "new", "drafting") and not m["progress"]
            and not (m.get("notes") or "").strip() and not jobs.read_json(mid, "transcript.json")):
        raise HTTPException(400, "אין עדיין הערות או תמלול לכתוב מהם סיכום")
    return {"started": pipeline.request_draft(mid)}


@app.post("/api/meetings/{mid}/review")
def review(mid: str):
    _meeting(mid)
    if not jobs.read_json(mid, "transcript.json"):
        raise HTTPException(400, "אין תמלול לבדוק")
    pipeline.claim(mid, "review", "Claude בודק ומתקן את התמלול")
    pipeline._bg(pipeline.run_review, mid)
    return {"ok": True}


@app.post("/api/meetings/{mid}/topics")
def topics(mid: str):
    _meeting(mid)
    if not jobs.read_json(mid, "transcript.json"):
        raise HTTPException(400, "אין תמלול לחלק לנושאים")
    pipeline.claim(mid, "topics", "Claude מחלק את השיחה לנושאים")
    pipeline._bg(pipeline.run_topics, mid)
    return {"ok": True}


@app.post("/api/meetings/{mid}/refine")
def refine(mid: str, instruction: str = Body(..., embed=True)):
    _meeting(mid)
    if not jobs.read_json(mid, "summary.json"):
        raise HTTPException(400, "אין עדיין טיוטה")
    if not instruction.strip():
        raise HTTPException(400, "לא כתוב מה לתקן")
    pipeline.claim(mid, "refine", "Claude מעדכן את הסיכום")
    pipeline._bg(pipeline.run_refine, mid, instruction)
    return {"ok": True}


@app.post("/api/meetings/{mid}/refine-docx")
async def refine_docx(mid: str, file: UploadFile = File(...)):
    """Someone corrected the summary in Word: apply their tracked changes and comments."""
    _meeting(mid)
    _busy(mid)
    if not jobs.read_json(mid, "summary.json"):
        raise HTTPException(400, "אין עדיין טיוטה")
    name = Path(file.filename or "קובץ.docx").name
    if not name.lower().endswith(".docx"):
        raise HTTPException(400, "צריך קובץ Word מסוג docx")
    try:
        review = docx_review.read(await file.read())  # read in memory, nothing is saved
    except docx_review.ReviewError as e:
        raise HTTPException(400, str(e))
    who = ", ".join(sorted(set(review["authors"]) | set(review["comment_authors"])))
    shown = (f"צירפתי גרסה מתוקנת: {name}" + (f" ({who}: {review['changes']} שינויים, {review['comments']} הערות)" if who else ""))
    pipeline.claim(mid, "refine", "Claude עובר על התיקונים מהקובץ")
    pipeline._bg(pipeline.run_refine, mid, docx_review.instruction(review, name), shown)
    return {"ok": True, "shown": shown}


@app.post("/api/meetings/{mid}/undo")
def undo(mid: str):
    m = _meeting(mid)
    with jobs._lock:
        _busy(mid)
        prev = jobs.read_json(mid, "summary_prev.json")
        if not prev:
            raise HTTPException(400, "אין גרסה קודמת")
        cur = jobs.read_json(mid, "summary.json") or {}
        jobs.write_json(mid, "summary_prev.json", {**cur, "style": style_of(m["details"], cur)})
        jobs.write_json(mid, "summary.json", prev)
        if prev.get("style"):
            jobs.update(mid, details={"summary_style": prev["style"]})
    return {"ok": True}


@app.post("/api/meetings/{mid}/retry")
def retry(mid: str):
    """The step that failed, again."""
    _meeting(mid)
    try:
        pipeline.retry(mid)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"ok": True}


@app.post("/api/meetings/{mid}/dismiss-error")
def dismiss_error(mid: str):
    _meeting(mid)
    jobs.update(mid, error=None)
    return {"ok": True}


@app.post("/api/meetings/{mid}/retranscribe")
def retranscribe(mid: str):
    _meeting(mid)
    pipeline.claim(mid, "transcribe", "מתחיל תמלול מחדש")
    pipeline._bg(pipeline.retranscribe, mid)
    return {"ok": True}


@app.post("/api/meetings/{mid}/reprocess")
def reprocess(mid: str):
    _meeting(mid)
    pipeline.claim(mid, "check", "מתחיל מחדש")
    pipeline._bg(pipeline.process, mid)
    return {"ok": True}


@app.post("/api/meetings/{mid}/export")
def export_docx(mid: str):
    _meeting(mid)
    pipeline.claim(mid, "export", "בונה את קובצי ה-Word וה-PDF")
    try:
        out = build(mid)
    except ExportError as e:
        raise HTTPException(400, str(e))
    finally:
        jobs.clear_progress(mid)
    if (jobs.folder(mid) / "record.json").exists() or jobs.load(mid).get("transcript_path"):
        pipeline.start_sources(mid, record=False)  # the name, date or participants may have changed there too
    return {"path": str(out)}


@app.post("/api/meetings/{mid}/approve")
def approve(mid: str):
    m = _meeting(mid)
    if not jobs.read_json(mid, "summary.json"):
        raise HTTPException(400, "אין עדיין סיכום לאשר")
    if m["status"] in ("recording", "processing", "new"):
        raise HTTPException(400, "ההקלטה עוד בעיבוד. אפשר לאשר כשהעיבוד יסתיים.")
    pipeline.claim(mid, "approve", "בונה את קובצי ה-Word וה-PDF")
    pipeline._bg(pipeline.run_approve, mid)
    return {"ok": True}


@app.post("/api/meetings/{mid}/reopen")
def reopen(mid: str):
    """Back to editing after the approval."""
    _meeting(mid)
    pipeline.reopen(mid)
    return {"ok": True}


@app.post("/api/meetings/{mid}/record")
def record(mid: str, rewrite: bool = Body(False, embed=True)):
    """Write (or write again) the full record of the conversation into the meeting's folder."""
    _meeting(mid)
    if not jobs.read_json(mid, "summary.json"):
        raise HTTPException(400, "אין עדיין סיכום")
    if not pipeline.start_sources(mid, rewrite=rewrite):
        raise pipeline.Busy("התיעוד המלא כבר נכתב עכשיו.")
    return {"ok": True}


@app.post("/api/meetings/{mid}/cleanup-skip")
def cleanup_skip(mid: str, skip: bool = Body(True, embed=True)):
    """The user chose to keep the recordings (or changed their mind)."""
    _meeting(mid)
    jobs.update(mid, cleanup_skipped=bool(skip))
    return {"ok": True}


@app.post("/api/meetings/{mid}/email")
def email(mid: str):
    _meeting(mid)
    pipeline.claim(mid, "email", "Claude כותב טיוטה ב-Outlook")
    pipeline._bg(pipeline.run_email, mid)
    return {"ok": True}


@app.post("/api/meetings/{mid}/purge")
def purge(mid: str, paths: list[str] = Body(..., embed=True)):
    m = _meeting(mid)
    _busy(mid)
    if m["status"] in ("recording", "processing", "new"):
        raise HTTPException(409, "ההקלטה עוד בעיבוד.")
    if jobs.record_busy(mid):
        raise HTTPException(409, "התיעוד המלא עוד נכתב, והוא נעזר בקבצים האלה. אפשר למחוק כשיסתיים.")
    return pipeline.purge(mid, paths)


@app.get("/api/meetings/{mid}/media")
def media(mid: str, i: int = 0):
    m = _meeting(mid)
    if not 0 <= i < len(m["sources"]):
        raise HTTPException(404)
    s = m["sources"][i]
    if s["status"] == "recording" or not Path(s["path"]).exists():
        raise HTTPException(404, "הקובץ לא זמין")
    return FileResponse(s["path"], media_type="video/mp4" if s["kind"] == "video" else "audio/wav")


@app.get("/api/meetings/{mid}/frames/{name}")
def frame(mid: str, name: str):
    p = jobs.folder(mid) / "frames" / Path(name).name
    if not p.exists():
        raise HTTPException(404)
    return FileResponse(p, media_type="image/jpeg")


# ---------- backup recorder ----------

@app.get("/api/recorder")
def rec_status():
    return recorder.status()


@app.get("/api/check/levels")
def check_levels():
    """Live levels of the microphone and the call audio for the check page (stops when the page stops asking)."""
    return checkup.monitor.levels()


@app.post("/api/check/mic-test")
def check_mic_test():
    """Record 5 seconds from the microphone and transcribe them, as a meeting would."""
    try:
        return checkup.mic_test(5.0)
    except RuntimeError as e:
        raise HTTPException(409, str(e))


@app.get("/api/check/mic-test.wav")
def check_mic_test_wav():
    data = checkup.last_test_wav()
    if not data:
        raise HTTPException(404)
    return Response(data, media_type="audio/wav", headers={"Cache-Control": "no-store"})


@app.post("/api/check/tone")
def check_tone():
    try:
        return checkup.tone_test()
    except RuntimeError as e:
        raise HTTPException(409, str(e))


@app.get("/api/check/system")
def check_system():
    return checkup.system()


_login = {"at": 0.0, "value": None}


@app.get("/api/claude/status")
def claude_status(fresh: bool = False):
    """Whether Claude Code is signed in, so an expired login shows up before the meeting, not after it."""
    import time
    if fresh or time.time() - _login["at"] > 60:
        _login.update(at=time.time(), value=logged_in())
    return {"logged_in": _login["value"]}


@app.get("/api/mics")
def mics(measure: bool = False):
    """Input devices; with measure, each one's level over half a second (works during a recording too)."""
    return {"mics": list_microphones(0.5 if measure else 0.0), "chosen": recorder.mic_id}


@app.put("/api/recorder/mic")
def set_mic(mic_id: str | None = Body(None, embed=True)):
    """Pick the microphone (None = Windows' default). Takes effect at once, also mid-recording, and is remembered."""
    if mic_id and mic_id not in {m["id"] for m in list_microphones()}:
        raise HTTPException(400, "המיקרופון לא נמצא. אולי הוא נותק.")
    recorder.set_mic(mic_id)
    save_settings({**settings(), "mic_id": mic_id or None})
    return {"ok": True, "chosen": recorder.mic_id}


# ---------- storage ----------

def _dir_size(p: Path) -> int:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.exists() else 0


@app.get("/api/storage")
def storage():
    meetings = jobs.all_meetings()
    used = _used()
    rows = []
    for m in meetings:
        rows.append({**_summary_row(m), "folder": str(jobs.folder(m["id"])), "out_dir": m.get("out_dir"),
                     "media": pipeline.media_files(m["id"]), "kept": pipeline.kept_files(m["id"]),
                     "purged_info": m.get("purged")})
    loose = [r for r in list_recordings() if r["path"] not in used]
    loose += [{"path": b["path"], "name": b["name"], "size": b["size"], "end": b["start"], "backup": True}
              for b in list_backups() if b["path"] not in used]
    model = HF_CACHE / "models--ivrit-ai--whisper-large-v3-turbo-ct2"
    return {
        "locations": [
            {"label": "הקלטות מסך (Snipping Tool)", "path": str(RECORDINGS_DIR), "size": _dir_size(RECORDINGS_DIR)},
            {"label": "הקלטות שמע גיבוי של הכלי", "path": str(BACKUPS), "size": _dir_size(BACKUPS)},
            {"label": "תיקיות הפגישות: תמלולים, טיוטות ותמונות", "path": str(MEETINGS), "size": _dir_size(MEETINGS)},
            {"label": "מודל התמלול של ivrit.ai (נשאר, נחוץ לתמלול)", "path": str(model), "size": _dir_size(model)},
            {"label": "סיכומי הפגישות: תיקייה לכל לקוח או פרויקט, ובה תיקייה לכל פגישה (סיכום, תיעוד מלא ותמלול)",
             "path": str(SUMMARIES), "size": _dir_size(SUMMARIES)},
        ],
        "meetings": rows,
        "loose": loose,
    }


@app.post("/api/delete-recording")
def delete_recording(path: str = Body(..., embed=True)):
    p = Path(path)
    if p.resolve().parent not in (RECORDINGS_DIR.resolve(), BACKUPS.resolve()) or not p.is_file():
        raise HTTPException(400, "אפשר למחוק כאן רק הקלטות")
    in_use = any(s["path"] == path for m in jobs.all_meetings()
                 if m["status"] != "approved" or jobs.record_busy(m["id"]) for s in m["sources"])
    if in_use:
        raise HTTPException(400, "ההקלטה משמשת פגישה שעוד לא אושרה")
    size = p.stat().st_size
    p.unlink()
    return {"freed": size}


_OPEN_ROOTS = (RECORDINGS_DIR, DATA, CLIENTS_ROOT, SUMMARIES, HF_CACHE)


@app.post("/api/open")
def open_path(path: str = Body(..., embed=True), select: bool = Body(False)):
    p = Path(path).resolve()
    if not any(p == r.resolve() or r.resolve() in p.parents for r in _OPEN_ROOTS):
        raise HTTPException(400, "נתיב לא מוכר")
    if not p.exists():
        p = next((q for q in p.parents if q.exists()), None)
        if p is None:
            raise HTTPException(404, "לא קיים")
        select = False
    if select:
        subprocess.Popen(f'explorer /select,"{p}"')  # as one line: quoted whole, Explorer ignores a path with spaces or commas
    else:
        os.startfile(p)
    return {"ok": True}


# ---------- shortcuts: start with Windows, desktop icon ----------

def _shortcut_path(kind: str) -> Path:
    from win32com.shell import shell, shellcon

    csidl = shellcon.CSIDL_STARTUP if kind == "startup" else shellcon.CSIDL_DESKTOPDIRECTORY
    return Path(shell.SHGetFolderPath(0, csidl, None, 0)) / "מסכם פגישות.lnk"


def _shortcut(kind: str, action: str) -> bool:
    """Create, remove or check a shortcut. Uses IShellLinkW, because WScript.Shell cannot save
    shortcuts whose paths have Hebrew in them (the project lives under C:/Surpass/כלים)."""
    import pythoncom
    from win32com.shell import shell

    lnk = _shortcut_path(kind)
    if action == "remove":
        lnk.unlink(missing_ok=True)
    elif action == "create":
        if kind == "startup":  # server only, quietly in the background
            target, args = ROOT / ".venv" / "Scripts" / "pythonw.exe", f'"{ROOT / "run_server.pyw"}"'
        else:                  # starts the server if needed and opens the browser
            target, args = ROOT / "start.bat", ""
        try:
            pythoncom.CoInitializeEx(pythoncom.COINIT_MULTITHREADED)
        except pythoncom.com_error:
            pass  # this thread already has COM
        link = pythoncom.CoCreateInstance(shell.CLSID_ShellLink, None, pythoncom.CLSCTX_INPROC_SERVER, shell.IID_IShellLink)
        link.SetPath(str(target))
        link.SetArguments(args)
        link.SetWorkingDirectory(str(ROOT))
        link.SetDescription("מסכם פגישות")
        link.SetShowCmd(7)  # minimized, so start.bat's console does not flash up
        link.QueryInterface(pythoncom.IID_IPersistFile).Save(str(lnk), 0)
    return lnk.exists()


@app.get("/api/shortcuts")
def get_shortcuts():
    return {k: _shortcut(k, "check") for k in ("startup", "desktop")}


@app.post("/api/shortcuts")
def set_shortcut(kind: str = Body(...), on: bool = Body(...)):
    if kind not in ("startup", "desktop"):
        raise HTTPException(400, "סוג לא מוכר")
    return {kind: _shortcut(kind, "create" if on else "remove")}


# ---------- lessons and settings ----------

@app.get("/api/lessons")
def get_lessons(style: str = "formal"):
    f = lessons_file(style)
    return {"text": f.read_text("utf-8") if f.exists() else "", "path": str(f)}


@app.put("/api/lessons")
def put_lessons(text: str = Body(...), style: str = Body("formal")):
    lessons_file(style).write_text(text, "utf-8", newline="\n")
    return {"ok": True}


@app.get("/api/glossary")
def get_glossary():
    return {"text": glossary.to_lines(), "path": str(GLOSSARY)}


@app.put("/api/glossary")
def put_glossary(text: str = Body(..., embed=True)):
    glossary.save(glossary.from_lines(text))
    return {"ok": True}


@app.get("/api/models")
def models():
    return [{"id": k, "label": v, "cached": transcribe.model_cached(k)} for k, v in transcribe.MODELS.items()]


@app.put("/api/settings")
def put_settings(values: dict = Body(...)):
    return save_settings(values)
