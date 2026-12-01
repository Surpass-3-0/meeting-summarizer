"""The sources of a summary: what is kept so the conversation can always be found again, also after the recordings
are deleted. They go into the meeting's own folder, under מקורות:
  תיעוד מלא - ...      the full record Claude writes after the approval: everything that was said, by subject
  תמלול מלא - ...       the whole transcript, with times and speakers (built here, no Claude)"""
from __future__ import annotations

import re
import threading
from datetime import datetime
from pathlib import Path

from . import claude_engine, export, jobs
from .config import settings

_record_lock = threading.Lock()  # one record at a time; each one is a long Claude run


def _context(mid: str) -> tuple[dict, dict, Path, str]:
    """The meeting, its summary, its sources folder and the name its files share."""
    folder = export.meeting_dir(mid) / export.SOURCES_DIR
    folder.mkdir(parents=True, exist_ok=True)
    m = jobs.load(mid)
    summary = jobs.read_json(mid, "summary.json", {}) or {}
    return m, summary, folder, f"{export.topic_of(m['details'], summary)} - {export.date_of(m)}"


def _subtitle(m: dict, summary: dict) -> str:
    d = m["details"]
    return summary.get("subtitle") or " | ".join(x for x in (d.get("subject") or "פגישה", d.get("client")) if x)


def _hours(m: dict) -> str:
    if not m.get("recorded_start"):
        return ""
    start = datetime.fromisoformat(m["recorded_start"])
    minutes = round((m.get("duration") or 0) / 60)
    return f"{start:%H:%M}" + (f", {minutes} דקות" if minutes else "")


def _people(m: dict, summary: dict) -> str:
    for r in summary.get("meta") or []:
        if isinstance(r, list) and len(r) == 2 and r[0] == "משתתפים":
            return str(r[1])
    return ", ".join(m["details"].get("attended") or m["details"].get("invitees") or [])


def _meta(m: dict, summary: dict, extra: list[list[str]]) -> list[list[str]]:
    date = export.date_of(m)
    rows = [["תאריך", date + (f", {_hours(m)}" if _hours(m) else "")], ["משתתפים", _people(m, summary)], *extra]
    return [r for r in rows if r[1]]


# ---------- transcript ----------

MAX_PARA = 700  # characters in one paragraph of the transcript


def _paragraphs(segments: list[dict]) -> list[dict]:
    """Segments in a row by the same speaker, joined to readable paragraphs: {t, end, who, text}."""
    out: list[dict] = []
    for s in segments:
        text = (s.get("text") or "").strip()
        if not text:
            continue
        who = s.get("speaker") or s.get("side") or ""
        if s.get("unclear"):
            text += " (לא ברור)"
        last = out[-1] if out else None
        if last and last["who"] == who and s["start"] - last["end"] < 8 and len(last["text"]) + len(text) < MAX_PARA:
            last["text"] += " " + text
            last["end"] = s.get("end", s["start"])
        else:
            out.append({"t": s["start"], "end": s.get("end", s["start"]), "who": who, "text": text})
    return out


def transcript_sections(m: dict, segments: list[dict]) -> list[dict]:
    fmt = claude_engine._fmt_ts
    topics = sorted(m.get("topics") or [], key=lambda t: t["start"])

    def part(t) -> list[dict]:
        a, b = (t["start"], t["end"]) if t else (float("-inf"), float("inf"))
        mine = [s for s in segments if a <= s["start"] < b]
        return [{"owner": f"[{fmt(p['t'])}]{' ' + p['who'] + ':' if p['who'] else ''}", "text": p["text"]} for p in _paragraphs(mine)]

    if not topics:
        return [{"title": "התמלול", "items": part(None)}]
    out, covered = [], []
    for t in topics:
        items = part(t)
        if items:
            title = f"{t['title']} ({fmt(t['start'])})"
            out.append({"title": title + ("" if t.get("include", True) else " - לא נכנס לסיכום"), "items": items})
        covered.append((t["start"], t["end"]))
    rest = [s for s in segments if not any(a <= s["start"] < b for a, b in covered)]
    if rest:
        out.append({"title": "קטעים נוספים", "items": [
            {"owner": f"[{fmt(p['t'])}]{' ' + p['who'] + ':' if p['who'] else ''}", "text": p["text"]} for p in _paragraphs(rest)]})
    return out


def build_transcript(mid: str) -> Path | None:
    """The whole transcript as a Word file. None when the meeting has no transcript."""
    segments = claude_engine.best_transcript(mid)
    if not segments:
        return None
    m, summary, folder, name = _context(mid)
    out = folder / f"תמלול מלא - {name}.docx"
    checked = any("orig" in s or s.get("speaker") for s in segments)
    spec = {
        "output": str(out).replace("\\", "/"),
        "title": "תמלול מלא",
        "subtitle": _subtitle(m, summary),
        "meta": _meta(m, summary, [["על התמלול", "תמלול אוטומטי" + (", אחרי בדיקה ותיקון" if checked else "") + ". מסמך פנימי, לא להפצה."]]),
        "numbered": False,
        "sections": [{**s, "keepTogether": False} for s in (export.clean_section(x) for x in transcript_sections(m, segments))],
    }
    _drop_old(mid, m, "transcript_path", out)
    export.write_docx(mid, "spec_transcript.json", spec)
    jobs.update(mid, transcript_path=str(out))
    return out


def _drop_old(mid: str, m: dict, key: str, out: Path) -> None:
    """The same file under an earlier name (the topic or the date changed): ours, made again now, so it goes."""
    old = Path(m[key]) if m.get(key) else None
    if old and old != out and old.parent == out.parent:
        for f in (old, old.with_suffix(".pdf")):
            try:
                f.unlink(missing_ok=True)
            except OSError:
                pass  # open in Word; it stays next to the new one


# ---------- the full record ----------

def _rows(v, n: int) -> list[list[str]]:
    out = []
    for r in v or []:
        r = r if isinstance(r, list) else [r]
        r = [str(c if c is not None else "").strip() for c in r][:n]
        if any(r):
            out.append(r + [""] * (n - len(r)))
    return out


def _lines(v) -> list[str]:
    return [str(x).strip() for x in (v if isinstance(v, list) else [v]) if x and str(x).strip()]


_SAYS = ("אמר|שאל|ענה|ענתה|הציע|הסביר|סיפר|הציג|ביקש|עדכן|הוסיף|טען|ציין|חשב|אישר|הזכיר|סיכם|הראה|הראתה|תיאר|העיר|הבהיר|"
         "פירט|הדגיש|רצה|רצתה|הסכים|הודה|קבע|סיכמה|עדכנה|ביררה|בירר")


def _said(who: str, text: str) -> str:
    """The text without the speaker's name at its start: the name is printed before it anyway."""
    m = re.match(re.escape(who) + rf"(?:\s*:\s*|\s+(?=(?:{_SAYS})ה?\b))", text) if who else None
    return text[m.end():] if m and len(text) > m.end() else text


def record_sections(m: dict, rec: dict) -> list[dict]:
    secs: list[dict] = []
    if rec.get("purpose"):
        secs.append({"title": "רקע ומטרה", "items": [{"p": str(rec["purpose"])}]})
    people = _rows(rec.get("participants"), 3)
    if people:
        if any(p[2] for p in people):
            table = {"widths": [2200, 2400, 4426], "rows": [["שם", "ארגון", "בשיחה"], *people]}
        else:
            table = {"widths": [4000, 5026], "rows": [["שם", "ארגון"], *[p[:2] for p in people]]}
        secs.append({"title": "משתתפים", "items": [{"table": table}]})
    if _lines(rec.get("overview")):
        secs.append({"title": "השיחה בקצרה", "items": _lines(rec["overview"])})
    for i, t in enumerate(x for x in rec.get("topics") or [] if isinstance(x, dict)):
        items: list = []
        for p in t.get("points") or []:
            if isinstance(p, str):
                items.append(p)
            elif isinstance(p, dict) and (p.get("text") or "").strip():
                who = (p.get("who") or "").strip().rstrip(":")
                text = _said(who, p["text"].strip())
                items.append({"owner": who + ":", "text": text} if who else text)
        if (t.get("outcome") or "").strip():
            items.append({"bold": "בסוף הנושא: " + t["outcome"].strip()})
        time = (t.get("time") or "").split("-")[0].strip()  # where it starts; a range breaks badly across lines
        secs.append({"title": f"{(t.get('title') or f'נושא {i + 1}').strip()}" + (f" ({time})" if time else ""), "items": items})
    for key, title in (("decisions", "כל ההחלטות"), ("open", "מה נשאר פתוח")):
        if _lines(rec.get(key)):
            secs.append({"title": title, "items": _lines(rec[key])})
    tasks = _rows(rec.get("tasks"), 3)
    if tasks:
        secs.append({"title": "כל המשימות שעלו", "items": [{"tasks": tasks}]})
    facts = _rows(rec.get("facts"), 2)
    if facts:
        secs.append({"title": "מספרים, שמות, מערכות ומסמכים שהוזכרו",
                     "items": [{"table": {"widths": [3000, 6026], "rows": [["מה", "באיזה הקשר"], *facts]}}]})
    quotes = [q for q in rec.get("quotes") or [] if isinstance(q, dict) and (q.get("text") or "").strip()]
    if quotes:
        secs.append({"title": "ציטוטים", "items": [
            {"owner": " ".join(x for x in (f"[{q['at']}]" if q.get("at") else "", (q.get("who") or "").strip().rstrip(":") + ":" if q.get("who") else "") if x) or "-",
             "text": q["text"].strip()} for q in quotes]})
    if _lines(rec.get("unclear")):
        secs.append({"title": "מה לא היה ברור", "items": _lines(rec["unclear"])})
    if _lines(rec.get("offtopic")):
        secs.append({"title": "נושאים צדדיים", "items": _lines(rec["offtopic"])})
    notes = [x.strip() for x in re.split(r"\r?\n", m.get("notes") or "") if x.strip()]
    if notes:
        secs.append({"title": f"ההערות של {settings()['user_name']} מהפגישה, כמו שנכתבו", "items": [{"p": x} for x in notes]})
    return secs


def build_record(mid: str) -> Path:
    """The record as a Word file and a PDF, from record.json."""
    rec = jobs.read_json(mid, "record.json")
    if not rec:
        raise export.ExportError("התיעוד המלא עוד לא נכתב.")
    m, summary, folder, name = _context(mid)
    out = folder / f"תיעוד מלא - {name}.docx"
    spec = {
        "output": str(out).replace("\\", "/"),
        "title": "תיעוד מלא של הפגישה",
        "subtitle": _subtitle(m, summary),
        "meta": _meta(m, summary, [["סוג המסמך", "תיעוד פנימי של כל מה שנאמר. לא להפצה."]]),
        "sections": [{**s, "keepTogether": False} for s in (export.clean_section(x) for x in record_sections(m, rec)) if s["items"]],
    }
    _drop_old(mid, m, "record_path", out)
    export.write_docx(mid, "spec_record.json", spec)
    jobs.update(mid, record_path=str(out))
    pdf, _ = export.to_pdf(out)
    jobs.update(mid, record_pdf=str(pdf) if pdf else None)
    return out


def run_sources(mid: str, rewrite: bool = False, record: bool = True) -> None:
    """Build the transcript and write the full record. Runs next to the meeting's own work; the caller has already
    taken it with jobs.claim_record. An existing record is only built again, unless `rewrite`."""
    try:
        jobs.update(mid, record_error=None)
        jobs.set_record(mid, "שומר את התמלול המלא")
        build_transcript(mid)
        if not record and not jobs.read_json(mid, "record.json"):
            return
        if rewrite or not jobs.read_json(mid, "record.json"):
            jobs.set_record(mid, "ממתין שהתיעוד של פגישה אחרת יסתיים" if _record_lock.locked() else "Claude כותב את התיעוד המלא")
            with _record_lock:
                jobs.set_record(mid, "Claude כותב את התיעוד המלא")
                rec = claude_engine.record(mid, on_event=lambda msg: jobs.set_record(mid, msg))
            jobs.write_json(mid, "record.json", {k: v for k, v in rec.items() if k != "_session"})
            jobs.update(mid, record_at=datetime.now().isoformat(timespec="seconds"))
        jobs.set_record(mid, "בונה את מסמך התיעוד")
        build_record(mid)
        jobs.update(mid, record_pending=False)
    except Exception as e:
        import traceback

        traceback.print_exc()
        jobs.update(mid, record_error=str(e), record_pending=False)
    finally:
        jobs.set_record(mid, None)
