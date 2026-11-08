"""The flow for one meeting. A meeting has one or more recordings (sources) on one timeline:
a live recording made by the tool, Snipping Tool videos, or earlier backup audio.

live:   start_live -> audio + screenshots + transcription in chunks while recording -> stop_live
files:  start_meeting / attach -> audio check -> video stills -> transcription
then:   Claude reviews the transcript -> status "wrapup" (the user finishes notes and details)
        -> request_draft (only when the user says so) -> draft -> edit -> approve -> cleanup
Each step runs in a background thread and reports progress through jobs.set_progress."""
from __future__ import annotations

import shutil
import threading
import time
import traceback
import uuid
import wave
from datetime import datetime
from pathlib import Path

import numpy as np

from . import audio, claude_engine, export, frames, glossary, jobs, transcribe
from .config import BACKUPS, CHECKS, RECORDINGS_DIR, clients, settings
from .recorder import read_backup, recorder

_transcribe_lock = threading.Lock()  # one transcription at a time; it uses every CPU core
_meeting_locks: dict[str, threading.Lock] = {}
_live_threads: dict[str, threading.Thread] = {}

LIVE_CHUNK_SEC = 45      # transcribe the live recording every this often
LIVE_MIN_CHUNK_SEC = 25  # whisper needs some context; shorter pieces wait for the next round


def _bg(fn, *args):
    threading.Thread(target=fn, args=args, daemon=True).start()


def _fail(mid: str, e: Exception):
    traceback.print_exc()
    jobs.clear_progress(mid)
    jobs.update(mid, error=str(e))


def _mlock(mid: str) -> threading.Lock:
    return _meeting_locks.setdefault(mid, threading.Lock())


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


# ---------- sources ----------

def source_from_file(path: str) -> dict:
    p = Path(path)
    if p.suffix.lower() == ".mp4":
        try:
            import av

            with av.open(str(p)) as c:
                duration = float(c.duration / 1_000_000) if c.duration else 0.0
        except Exception:
            duration = 0.0
        start = datetime.fromtimestamp(p.stat().st_mtime - duration)  # Snipping Tool saves when it stops
        kind = "video"
    else:
        start = datetime.strptime(p.stem, "%Y-%m-%d_%H%M%S")
        with wave.open(str(p), "rb") as w:
            duration = w.getnframes() / w.getframerate()
        kind = "audio"
    return {"id": uuid.uuid4().hex[:8], "kind": kind, "path": str(p), "start": start.isoformat(timespec="seconds"),
            "duration": duration, "offset": 0.0, "status": "pending", "done_until": 0.0}


def _with_offsets(sources: list[dict], meeting_start: datetime) -> list[dict]:
    for s in sources:
        s["offset"] = max(0.0, (datetime.fromisoformat(s["start"]) - meeting_start).total_seconds())
    return sorted(sources, key=lambda s: s["offset"])


def _sid(s: dict) -> str:
    """A source's stable id. Its files are named by it, because the list is re-sorted when an
    earlier recording is attached."""
    return s.get("id") or Path(s["path"]).stem


def _source(mid: str, sid: str) -> dict:
    return next(s for s in jobs.load(mid)["sources"] if _sid(s) == sid)


def _set_source(mid: str, sid: str, **fields):
    with jobs._lock:
        m = jobs.load(mid)
        next(s for s in m["sources"] if _sid(s) == sid).update(fields)
        jobs.save(m)


def _shift_timeline(mid: str, shift: float):
    """The meeting now starts `shift` seconds earlier: move what is already on the timeline."""
    for name in ("transcript.json", "transcript_fixed.json"):
        segs = jobs.read_json(mid, name)
        if segs:
            for x in segs:
                x["start"], x["end"] = round(x["start"] + shift, 2), round(x["end"] + shift, 2)
            jobs.write_json(mid, name, segs)
    topics = jobs.load(mid).get("topics")
    if topics:
        for t in topics:
            t["start"], t["end"] = t["start"] + shift, t["end"] + shift
        jobs.update(mid, topics=topics)
    fdir = jobs.folder(mid) / "frames"
    if fdir.exists():
        for f in sorted(fdir.glob("f_*.jpg")):  # rename to a temporary name first, so no two collide
            t, suffix = frames.frame_time(f.name)
            f.rename(fdir / ("_" + frames.frame_name(t + shift)[:-4] + suffix + ".jpg"))
        for f in fdir.glob("_f_*.jpg"):
            f.rename(fdir / f.name[1:])


def _matching_backup(start: datetime, duration: float) -> str | None:
    """A backup recording that covers most of the same time as the video."""
    from .recorder import list_backups

    v0, v1 = start.timestamp(), start.timestamp() + duration
    best, best_overlap = None, 0.0
    for b in list_backups():
        b0 = datetime.fromisoformat(b["start"]).timestamp()
        overlap = min(v1, b0 + b["duration"]) - max(v0, b0)
        if overlap > best_overlap:
            best, best_overlap = b["path"], overlap
    return best if duration and best_overlap > duration * 0.5 else None


def _new_meeting(sources: list[dict], start: datetime | None, status: str) -> dict:
    duration = None
    if sources:
        end = max(datetime.fromisoformat(s["start"]).timestamp() + (s["duration"] or 0) for s in sources)
        duration = end - start.timestamp()
    m = jobs.create(_with_offsets(sources, start) if start else sources, start, duration)
    default = settings()["default_client"]
    return jobs.update(m["id"], status=status,
                       details={"client": default, "folder": default if default in clients() else ""})


def start_meeting(paths: list[str], notes_only: bool = False) -> dict:
    """A meeting from existing recordings (or none, for a meeting summarized only from notes)."""
    sources = [source_from_file(p) for p in paths]
    for s in list(sources):  # a backup recording made at the same time as a video comes along
        if s["kind"] == "video":
            b = _matching_backup(datetime.fromisoformat(s["start"]), s["duration"] or 0)
            if b and b not in paths:
                sources.append(source_from_file(b))
    start = min((datetime.fromisoformat(s["start"]) for s in sources), default=None)
    m = _new_meeting(sources, start, "wrapup" if notes_only or not sources else "new")
    if sources:
        _bg(process, m["id"])
        if start:
            _bg(_lookup, m["id"])
    return m


def attach(mid: str, path: str) -> dict:
    """Add another recording to a meeting, e.g. when the first one stopped in the middle."""
    src = source_from_file(path)
    with jobs._lock:
        m = jobs.load(mid)
        if any(s["path"] == src["path"] for s in m["sources"]):
            raise ValueError("ההקלטה כבר מצורפת לפגישה")
        start = datetime.fromisoformat(m["recorded_start"]) if m.get("recorded_start") else datetime.fromisoformat(src["start"])
        shift = 0.0
        if datetime.fromisoformat(src["start"]) < start:  # the new one is earlier: move the meeting start back
            shift = (start - datetime.fromisoformat(src["start"])).total_seconds()
            start = datetime.fromisoformat(src["start"])
            m["recorded_start"] = start.isoformat(timespec="seconds")
        m["sources"] = _with_offsets(m["sources"] + [src], start)
        jobs.save(m)
        if shift:
            _shift_timeline(mid, shift)
    _bg(process, mid)
    return jobs.load(mid)


# ---------- live meeting ----------

def _normal_capture(capture: dict | None) -> dict:
    """{mode: online|in_person, screens: [monitor ids to screenshot]}; the last choice is the default."""
    from .config import save_settings

    last = settings().get("last_capture") or {}
    merged = {**{"mode": "online", "screens": None}, **last, **(capture or {})}
    c = {"mode": merged["mode"], "screens": merged["screens"]}  # nothing else is kept
    if c["mode"] not in ("online", "in_person"):
        c["mode"] = "online"
    known = {s["id"] for s in frames.list_screens()}
    if c["screens"] is None:  # first time: the primary monitor for an online meeting, none in person
        c["screens"] = [s["id"] for s in frames.list_screens() if s["primary"]] if c["mode"] == "online" else []
    c["screens"] = [s for s in c["screens"] if s in known]
    save_settings({"last_capture": c})
    return c


def set_capture(mid: str, capture: dict) -> dict:
    """Change the meeting type or the monitors to capture, also in the middle of a meeting."""
    c = _normal_capture(capture)
    if recorder.running and recorder.meeting_id == mid:
        recorder.expect_call = c["mode"] == "online"
    return jobs.update(mid, capture=c)


def start_live(mid: str | None = None, capture: dict | None = None) -> dict:
    """Start recording a meeting now (a new one, or more of an existing one if the recording stopped)."""
    if recorder.running:
        raise RuntimeError("כבר מקליטים פגישה. צריך לסיים אותה קודם.")
    now = datetime.now()
    if mid is None:
        m = _new_meeting([], now, "recording")
        m = jobs.update(m["id"], recorded_start=now.isoformat(timespec="seconds"))
        mid = m["id"]
        _bg(_lookup, mid)
    c = _normal_capture(capture or jobs.load(mid).get("capture"))
    jobs.update(mid, capture=c)
    recorder.expect_call = c["mode"] == "online"
    recorder.start(meeting_id=mid)
    with jobs._lock:
        m = jobs.load(mid)
        start = datetime.fromisoformat(m["recorded_start"]) if m.get("recorded_start") else now
        src = {"id": uuid.uuid4().hex[:8], "kind": "live", "path": str(recorder.final_path()),
               "start": recorder.started.isoformat(timespec="seconds"),
               "duration": None, "offset": max(0.0, (recorder.started - start).total_seconds()),
               "status": "recording", "done_until": 0.0}
        m["sources"].append(src)
        m["status"] = "recording"
        m["error"] = None
        jobs.save(m)
    t = threading.Thread(target=_live_loop, args=(mid, src["id"]), daemon=True)
    _live_threads[mid] = t
    t.start()
    return jobs.load(mid)


def stop_live(mid: str) -> dict:
    if not recorder.running or recorder.meeting_id != mid:
        raise RuntimeError("הפגישה הזו לא מוקלטת עכשיו.")
    path = recorder.stop()
    with jobs._lock:
        m = jobs.load(mid)
        for k, s in enumerate(m["sources"]):
            if s["status"] == "recording":
                with wave.open(str(path), "rb") as w:
                    s["duration"] = w.getnframes() / w.getframerate()
                s["status"] = "pending"
        m["status"] = "processing"
        end = max(datetime.fromisoformat(s["start"]).timestamp() + (s["duration"] or 0) for s in m["sources"])
        m["duration"] = end - datetime.fromisoformat(m["recorded_start"]).timestamp()
        jobs.save(m)
    jobs.set_progress(mid, "transcribe", None, "מסיים את התמלול")

    def finish():
        t = _live_threads.pop(mid, None)
        if t:
            t.join(300)  # let a chunk that is being transcribed finish first
        process(mid)
    _bg(finish)
    return jobs.load(mid)


def _live_loop(mid: str, sid: str):
    """While recording: a screenshot every N seconds and transcription in chunks, so the transcript
    is almost ready when the meeting ends."""
    every = settings()["frame_interval_sec"]
    fdir = jobs.folder(mid) / "frames"
    offset = _source(mid, sid)["offset"]
    t0 = recorder.t0
    next_shot, next_chunk, done = 0.0, LIVE_CHUNK_SEC, 0
    while recorder.running and recorder.meeting_id == mid:
        el = time.time() - t0
        if el >= next_shot:
            try:
                screens = (jobs.load(mid).get("capture") or {}).get("screens") or []
                frames.grab_screens(fdir, offset + el, screens)
            except Exception as e:
                print("screenshot failed:", e)
            next_shot = (int(el // every) + 1) * every
        if el >= next_chunk:
            next_chunk = el + LIVE_CHUNK_SEC
            try:
                done = _live_chunk(mid, sid, offset, done)
            except Exception:
                traceback.print_exc()
        time.sleep(0.5)


def _live_chunk(mid: str, sid: str, offset: float, done: int) -> int:
    mic, sysa = recorder.read_live(done)
    usable = len(mic) - 2 * audio.SR  # leave the last seconds, the speaker may be mid-word
    if usable < LIVE_MIN_CHUNK_SEC * audio.SR:
        return done
    mix = np.clip(mic + sysa, -1, 1)
    cut = _quiet_cut(mix, usable)
    with _transcribe_lock:
        if not recorder.running:  # stopped meanwhile; the final pass will take it from here
            return done
        segs = transcribe.transcribe(mix[:cut], _hotwords(jobs.load(mid)))
    base = offset + done / audio.SR
    for s in segs:
        s["start"], s["end"] = round(s["start"] + base, 2), round(s["end"] + base, 2)
    _label_sides(segs, _tenth_levels(mic[:cut]), _tenth_levels(sysa[:cut]), base)
    _append_segments(mid, segs)
    done += cut
    _set_source(mid, sid, done_until=done / audio.SR)
    return done


def _quiet_cut(x: np.ndarray, upto: int) -> int:
    """Cut at the quietest 300 ms of the last 6 seconds before `upto`, so no word is split in two."""
    win, look = int(0.3 * audio.SR), 6 * audio.SR
    a = max(0, upto - look)
    seg = x[a:upto]
    if len(seg) < win * 2:
        return upto
    n = len(seg) // win
    energy = (seg[: n * win].reshape(n, win) ** 2).mean(1)
    return a + int(energy.argmin()) * win + win // 2


def recover_interrupted():
    """At startup: a meeting that was recording or being processed when the server stopped picks up where it was
    (what was already transcribed is kept; done_until tells where to continue)."""
    for m in jobs.all_meetings():
        if m["status"] in ("processing", "new", "drafting") or m.get("draft_requested") and m["status"] == "wrapup":
            if m["status"] == "drafting":
                jobs.update(m["id"], status="wrapup", draft_requested=True)
            _bg(process, m["id"])
            continue
        if m["status"] == "recording" and not (recorder.running and recorder.meeting_id == m["id"]):
            with jobs._lock:
                mm = jobs.load(m["id"])
                for s in mm["sources"]:
                    if s["status"] == "recording":
                        s["status"] = "pending" if Path(s["path"]).exists() else "missing"
                mm["status"] = "processing"
                jobs.save(mm)
            _bg(process, m["id"])


# ---------- processing ----------

def process(mid: str):
    with _mlock(mid):
        try:
            jobs.update(mid, status="processing", error=None)
            changed = False
            for s in jobs.load(mid)["sources"]:
                if s["status"] == "pending":
                    changed |= _process_source(mid, _sid(s))
            _summarize_audio(mid)
            if changed and jobs.read_json(mid, "transcript.json"):
                _review(mid)
            jobs.clear_progress(mid)
            m = jobs.update(mid, status="wrapup" if not jobs.read_json(mid, "summary.json") else "review")
            if m.get("draft_requested"):
                run_draft(mid)
        except Exception as e:
            jobs.update(mid, status="wrapup")
            _fail(mid, e)


def _process_source(mid: str, sid: str) -> bool:
    """Check, stills and transcription of one recording. Returns whether new transcript was added."""
    s = _source(mid, sid)
    all_ = jobs.load(mid)["sources"]
    n, k = len(all_), next(i for i, x in enumerate(all_) if _sid(x) == sid)
    label = f" (הקלטה {k + 1} מתוך {n})" if n > 1 else ""
    jobs.set_progress(mid, "check", None, "בודק שיש שמע בהקלטה" + label)
    data, report, levels = _load_audio(mid, s)
    _set_source(mid, sid, check=report)
    if s["kind"] == "video" and not s.get("frames_done"):
        jobs.set_progress(mid, "frames", 0, "שומר תמונות מהווידאו" + label)
        frames.extract(s["path"], jobs.folder(mid) / "frames", settings()["frame_interval_sec"],
                       on_progress=lambda p: jobs.set_progress(mid, "frames", p, "שומר תמונות מהווידאו" + label),
                       offset=s["offset"])
        _set_source(mid, sid, frames_done=True)
    added = False
    if data is not None:
        start = int((s.get("done_until") or 0) * audio.SR)
        if len(data) - start > audio.SR:
            segs = _transcribe_with_progress(mid, data[start:], label)
            base = s["offset"] + start / audio.SR
            for seg in segs:
                seg["start"], seg["end"] = round(seg["start"] + base, 2), round(seg["end"] + base, 2)
            if levels:
                _label_sides(segs, levels[0][start // (audio.SR // 10):], levels[1][start // (audio.SR // 10):], base)
            _append_segments(mid, segs)
            added = bool(segs)
    _set_source(mid, sid, status="done", done_until=(len(data) / audio.SR) if data is not None else 0)
    return added


def _load_audio(mid: str, s: dict):
    """(16 kHz audio or None, check report, (mic, system) 10 Hz levels or None). Keeps the decoded audio
    so a re-transcription does not need the original file."""
    f = jobs.folder(mid)
    npy, lv = f / f"src_{_sid(s)}.npy", f / f"src_{_sid(s)}_sides.npz"
    if npy.exists():
        data = np.load(npy).astype(np.float32)
        levels = (np.load(lv)["mic"], np.load(lv)["sys"]) if lv.exists() else None
        return data, s.get("check"), levels
    if not Path(s["path"]).exists():
        return None, {"status": "no_stream", "message": "קובץ ההקלטה כבר לא קיים."}, None
    levels = None
    if s["kind"] == "video":
        rep, data = audio.check(s["path"])
    else:
        mic, sysa = read_backup(s["path"])
        rep, data = audio.check(s["path"], audio=np.clip(mic + sysa, -1, 1))
        sys_active = float((audio.second_levels(sysa) > audio.ACTIVE_DB).mean())
        if sys_active > 0.02:
            levels = (_tenth_levels(mic), _tenth_levels(sysa))
            np.savez_compressed(lv, mic=levels[0], sys=levels[1])
        elif rep.status == "ok" and (jobs.load(mid).get("capture") or {}).get("mode") != "in_person":
            rep.status, rep.message = "low", ("נקלט רק המיקרופון, בלי שמע מהשיחה. "
                                              "אם השתמשת באוזניות, יכול להיות שהשיחה לא נשמעה דרך המחשב.")
        elif rep.status == "silent":
            rep.message = "ההקלטה שקטה לגמרי: לא נקלט שמע מהמיקרופון ולא מהשיחה. הסיכום ייכתב מההערות שלך."
    if data is not None:
        np.save(npy, data.astype(np.float16))
    return data, rep.to_dict(), levels


def _summarize_audio(mid: str):
    """The meeting-level audio status the page shows: the best recording, and a warning if any is bad."""
    m = jobs.load(mid)
    checks = [(k, s.get("check")) for k, s in enumerate(m["sources"]) if s.get("check")]
    if not checks:
        return
    rank = {"ok": 0, "low": 1, "silent": 2, "no_stream": 3}
    k, best = min(checks, key=lambda c: rank.get(c[1]["status"], 9))
    bad = [(j, c) for j, c in checks if c["status"] != "ok"]
    msg = best["message"]
    if bad and best["status"] == "ok" and len(checks) > 1:
        msg = f"{best['message']} בהקלטה {bad[0][0] + 1}: {bad[0][1]['message']}"
    jobs.update(mid, audio_check={**best, "message": msg, "used": k if best["status"] != "no_stream" else None,
                                  "source": k})


def _tenth_levels(x: np.ndarray) -> np.ndarray:
    step = audio.SR // 10
    n = len(x) // step
    rms = np.sqrt(np.mean(x[: n * step].reshape(n, step) ** 2, axis=1))
    return (20 * np.log10(np.maximum(rms, 1e-6))).astype(np.float16)


def _label_sides(segs: list[dict], mic_l: np.ndarray, sys_l: np.ndarray, base: float):
    """Who spoke, from the backup's separate channels: the call's audio means the other side,
    only the mic means the user. Segment times are on the meeting timeline; the levels start at `base`."""
    mic_l, sys_l = np.asarray(mic_l, np.float32), np.asarray(sys_l, np.float32)
    me = settings()["user_name"]
    for s in segs:
        a = max(0, int((s["start"] - base) * 10))
        b = max(int((s["end"] - base) * 10), a + 1)
        sys_on = float((sys_l[a:b] > audio.ACTIVE_DB).mean()) if a < len(sys_l) else 0
        mic_on = float((mic_l[a:b] > audio.ACTIVE_DB).mean()) if a < len(mic_l) else 0
        if sys_on > 0.3:
            s["side"] = "צד שני"
        elif mic_on > 0.3:
            s["side"] = me


def _append_segments(mid: str, segs: list[dict]):
    with jobs._lock:
        cur = jobs.read_json(mid, "transcript.json", []) + segs
        cur.sort(key=lambda s: s["start"])
        jobs.write_json(mid, "transcript.json", cur)


def _lookup(mid: str):
    try:
        m = jobs.load(mid)
        start, end = claude_engine.window_for(m)
        folders = clients()
        found = claude_engine.lookup_meeting(start, end, jobs.folder(mid), folders)
        if not found:
            return
        d = {
            "subject": found.get("subject") or "",
            "organizer": found.get("organizer") or "",
            "invitees": found.get("attendees") or [],
        }
        if found.get("type") == "internal":
            d["meeting_type"], d["client"] = "internal", ""
        elif found.get("client"):
            d["meeting_type"], d["client"] = "client", found["client"]
        if found.get("folder") in folders:
            d["folder"] = found["folder"]
        jobs.update(mid, details=d)
    except Exception as e:
        print("calendar lookup failed:", e)


def _hotwords(m: dict) -> list[str]:
    d = m["details"]
    names = []
    for n in (d.get("attended") or d.get("invitees") or []):
        names.append(n.split("<")[0].strip())
    words = names + [d.get("client", ""), d.get("subject", "")]
    words += [w.strip() for w in (m.get("hotwords") or "").replace("\n", ",").split(",")]
    words += list(glossary.load())  # terms earlier reviews found whisper getting wrong
    return [w for w in words if w]


def _transcribe_with_progress(mid: str, data: np.ndarray, label: str = "") -> list[dict]:
    jobs.set_progress(mid, "transcribe", 0, "ממתין לתמלול אחר שירוץ")
    with _transcribe_lock:
        m = jobs.load(mid)
        t0 = time.time()

        def on_seg(seg, pct):
            el = time.time() - t0
            eta = el / pct - el if pct > 0.02 else None
            jobs.set_progress(mid, "transcribe", pct, "מתמלל" + label + (f", עוד כ-{max(1, round(eta / 60))} דקות" if eta else ""))

        jobs.set_progress(mid, "transcribe", 0, "טוען את מודל התמלול")
        return transcribe.transcribe(data.astype(np.float32), _hotwords(m), on_segment=on_seg)


def retranscribe(mid: str):
    try:
        m = jobs.load(mid)
        f = jobs.folder(mid)
        if not any((f / f"src_{_sid(s)}.npy").exists() or Path(s["path"]).exists() for s in m["sources"]):
            raise RuntimeError("ההקלטות כבר נמחקו, אי אפשר לתמלל מחדש.")
        with jobs._lock:
            m = jobs.load(mid)
            for s in m["sources"]:
                if s["status"] == "done":
                    s["status"], s["done_until"] = "pending", 0.0
            m["review_session"] = None
            m["topics"] = []
            jobs.save(m)
        for stale in ("transcript.json", "transcript_fixed.json", "review.json"):  # all of it was of the old run
            (f / stale).unlink(missing_ok=True)
        process(mid)
    except Exception as e:
        _fail(mid, e)


def request_draft(mid: str):
    """The user pressed "write the summary". If the recordings are still being processed, the draft
    starts as soon as they are done."""
    m = jobs.load(mid)
    if m["status"] in ("recording", "processing", "new") or jobs.busy(mid):
        jobs.update(mid, draft_requested=True)
        return False
    _bg(run_draft, mid)
    return True


def fix_segment(mid: str, i: int, text: str):
    """The user wrote what was really said in a segment Claude marked unclear."""
    with jobs._lock:
        segs = claude_engine.best_transcript(mid)
        if not 0 <= i < len(segs):
            raise ValueError("קטע לא קיים")
        s = segs[i]
        s.setdefault("orig", s["text"])
        s["text"], s["user_fixed"] = text.strip(), True
        s.pop("unclear", None)
        jobs.write_json(mid, "transcript_fixed.json", segs)


# ---------- Claude steps ----------

def _summary_from(out: dict) -> dict:
    return {k: out.get(k) for k in ("subtitle", "topic_short", "meta", "sections")}


def _review(mid: str) -> str | None:
    """Claude checks the transcript against the video and notes. Returns the session to continue in."""
    jobs.set_progress(mid, "review", None, "Claude בודק ומתקן את התמלול")
    raw = jobs.read_json(mid, "transcript.json", [])
    out = claude_engine.review_transcript(mid, on_event=lambda msg: jobs.set_progress(mid, "review", None, msg))
    jobs.write_json(mid, "review.json", out)
    jobs.write_json(mid, "transcript_fixed.json", claude_engine.apply_review(raw, out))
    glossary.add(out.get("terms") or [])
    seen = [p.get("name") for p in out.get("participants") or [] if p.get("name")]
    jobs.update(mid, review_session=out.get("_session"), understanding=out.get("understanding") or "",
                participants=out.get("participants") or [], participants_seen=seen,
                topics=claude_engine.topics_from(raw, out.get("topics")))
    return out.get("_session")


def run_topics(mid: str):
    """Split the transcript into topics again (or for the first time, on a meeting reviewed before topics existed)."""
    try:
        jobs.update(mid, error=None)
        jobs.set_progress(mid, "topics", None, "Claude מחלק את השיחה לנושאים")
        topics = claude_engine.split_topics(mid, on_event=lambda msg: jobs.set_progress(mid, "topics", None, msg))
        jobs.update(mid, topics=topics)
        jobs.clear_progress(mid)
    except Exception as e:
        _fail(mid, e)


def run_review(mid: str):
    try:
        jobs.update(mid, error=None)
        _review(mid)
        jobs.clear_progress(mid)
    except Exception as e:
        _fail(mid, e)


def run_draft(mid: str):
    try:
        jobs.update(mid, status="drafting", error=None, draft_requested=False)
        f = jobs.folder(mid)
        session = jobs.load(mid).get("review_session")
        if (f / "transcript.json").exists() and not (f / "transcript_fixed.json").exists():
            session = _review(mid)
        jobs.set_progress(mid, "draft", None, "Claude כותב טיוטה")
        out = claude_engine.draft(mid, on_event=lambda msg: jobs.set_progress(mid, "draft", None, msg), session=session)
        jobs.write_json(mid, "draft.json", out)
        jobs.write_json(mid, "summary.json", _summary_from(out))
        m = jobs.load(mid)
        chat = m.get("chat", []) + [{"role": "claude", "text": out.get("reply", ""), "at": _now()}]
        jobs.update(mid, status="review", questions=out.get("questions") or [], chat=chat,
                    session=out.get("_session"), participants_seen=out.get("participants_seen") or [])
        jobs.clear_progress(mid)
    except Exception as e:
        jobs.update(mid, status="wrapup")
        _fail(mid, e)


def run_refine(mid: str, instruction: str, shown: str | None = None):
    """`shown` is what the chat shows for a long instruction, e.g. a corrected Word file."""
    try:
        m = jobs.load(mid)
        chat = m.get("chat", []) + [{"role": "user", "text": shown or instruction, "at": _now()}]
        jobs.update(mid, chat=chat, error=None)
        jobs.set_progress(mid, "refine", None, "Claude מעדכן את הסיכום")
        summary = jobs.read_json(mid, "summary.json", {})
        jobs.write_json(mid, "summary_prev.json", summary)
        out = claude_engine.refine(mid, summary, instruction, m.get("session"),
                                   on_event=lambda msg: jobs.set_progress(mid, "refine", None, msg))
        jobs.write_json(mid, "summary.json", _summary_from(out))
        reply = out.get("reply", "")
        if m["status"] == "approved" and m.get("docx_path"):
            # an approved summary already has its Word file: keep it in step, ready to send
            jobs.set_progress(mid, "refine", None, "מעדכן את קובץ ה-Word")
            try:
                export.build(mid)
                reply = (reply + " " if reply else "") + "קובץ ה-Word עודכן."
            except export.ExportError as e:
                reply = (reply + " " if reply else "") + f"את קובץ ה-Word לא הצלחתי לעדכן: {e}"
        chat = chat + [{"role": "claude", "text": reply, "at": _now()}]
        jobs.update(mid, chat=chat, questions=out.get("questions") or [], session=out.get("_session"))
        jobs.clear_progress(mid)
    except Exception as e:
        _fail(mid, e)


def run_approve(mid: str):
    try:
        jobs.update(mid, error=None)  # a failed earlier try (e.g. the file was open in Word) is no longer the news
        jobs.set_progress(mid, "approve", None, "בונה את המסמך הסופי")
        path = export.build(mid)
        jobs.set_progress(mid, "approve", None, "לומד מהתיקונים שלך לפעם הבאה")
        draft = jobs.read_json(mid, "draft.json")
        lessons = []
        if draft:
            try:
                lessons = claude_engine.learn(mid, draft, jobs.read_json(mid, "summary.json", {}))
            except Exception as e:
                print("learn failed:", e)
        jobs.update(mid, status="approved", approved_at=_now(), docx_path=str(path), new_lessons=lessons)
        # the user's rule: once a summary is approved, every recording and everything made from it goes;
        # only the Word summary (and the small transcript/notes text) stays
        jobs.set_progress(mid, "approve", None, "מוחק את ההקלטות, צילומי המסך והשמע המפוענח")
        purge(mid, [x["path"] for x in media_files(mid)])
        jobs.clear_progress(mid)
    except Exception as e:
        _fail(mid, e)


def run_email(mid: str):
    try:
        m = jobs.load(mid)
        if not m.get("docx_path"):
            raise RuntimeError("קודם צריך לייצא את המסמך.")
        jobs.update(mid, error=None)
        jobs.set_progress(mid, "email", None, "Claude כותב טיוטה ב-Outlook")
        body = claude_engine.email_draft(mid, m["docx_path"],
                                         on_event=lambda msg: jobs.set_progress(mid, "email", None, msg))
        jobs.update(mid, email_body=body)
        jobs.clear_progress(mid)
    except Exception as e:
        _fail(mid, e)


# ---------- files and cleanup ----------

def _size(p: Path) -> int:
    if p.is_dir():
        return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
    return p.stat().st_size if p.exists() else 0


def media_files(mid: str) -> list[dict]:
    """Big files of a meeting that can go once the summary is approved."""
    m = jobs.load(mid)
    f = jobs.folder(mid)
    out = []
    # kind "recording": Snipping Tool videos, the user's own files: offered for deletion on approval
    # kind "work": everything the tool made (its audio recordings, stills, decoded audio): deleted on approval
    many = len(m["sources"]) > 1
    for k, s in enumerate(m["sources"]):
        p = Path(s["path"])
        if s["status"] == "recording" or not p.exists():
            continue
        n = f" {k + 1}" if many else ""
        if p.resolve().parent == RECORDINGS_DIR.resolve():
            out.append({"path": str(p), "label": f"הקלטת מסך{n} (Snipping Tool)", "kind": "recording"})
        elif p.resolve().parent == BACKUPS.resolve():
            out.append({"path": str(p), "label": f"הקלטת השמע{n} של הכלי", "kind": "work"})
    if (f / "frames").exists():
        out.append({"path": str(f / "frames"), "label": "תמונות מהמסך ומהווידאו", "kind": "work"})
    for p in sorted([*f.glob("src_*.npy"), *f.glob("src_*_sides.npz"), *f.glob("audio.npy"), *f.glob("sides.npz")]):
        out.append({"path": str(p), "label": "שמע מפוענח לתמלול" if p.suffix == ".npy" else "רמות שמע לפי צד", "kind": "work"})
    for x in out:
        x["size"] = _size(Path(x["path"]))
    return out


def kept_files(mid: str) -> list[dict]:
    f = jobs.folder(mid)
    media = {x["path"] for x in media_files(mid)}
    out = [{"path": str(p), "label": p.name, "size": p.stat().st_size}
           for p in sorted(f.iterdir()) if p.is_file() and str(p) not in media]
    m = jobs.load(mid)
    if m.get("docx_path") and Path(m["docx_path"]).exists():
        out.insert(0, {"path": m["docx_path"], "label": "סיכום הפגישה (Word)", "size": _size(Path(m["docx_path"]))})
    return out


def purge(mid: str, paths: list[str]) -> dict:
    allowed = {x["path"]: x for x in media_files(mid)}
    deleted, freed = [], 0
    for p in paths:
        if p not in allowed:
            continue
        pp = Path(p)
        size = allowed[p]["size"]
        try:
            if pp.is_dir():
                shutil.rmtree(pp)
            else:
                pp.unlink(missing_ok=True)
        except OSError as e:  # open in a player, locked: leave it listed so the user sees it was not deleted
            print("could not delete", p, e)
            continue
        if pp.suffix.lower() == ".mp4":  # the cached audio check of a Snipping Tool recording goes with it
            for c in CHECKS.glob(f"{pp.stem}_*.json"):
                c.unlink(missing_ok=True)
        deleted.append({"path": p, "label": allowed[p]["label"], "size": size})
        freed += size
    m = jobs.load(mid)
    prev = m.get("purged") or {"files": [], "freed": 0}
    jobs.update(mid, purged={"files": prev["files"] + deleted, "freed": prev["freed"] + freed, "at": _now()})
    return {"deleted": deleted, "freed": freed}
