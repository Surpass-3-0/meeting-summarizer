"""Runs Claude Code headless (`claude -p`) for everything that needs judgment: finding the meeting in
Outlook, drafting the summary by the meeting-summary skill, revising it on request, learning from the
corrections, and drafting the cover email. Uses the user's own Claude Code login, no API keys.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable

from . import jobs
from .config import CLIENTS_ROOT, HOME, LESSONS, LESSONS_TECH, SKILL_DIR, settings

M365 = "mcp__claude_ai_Microsoft_365__"
TIMEOUT_SEC = 20 * 60
LOGIN_EXPIRED = ("Claude Code לא מחובר: ההתחברות שלו פגה, ולכן Claude לא רץ. כדי לחבר מחדש: פותחים PowerShell, "
                 "מריצים ⁦claude⁩, כותבים בתוכו ⁦/login⁩ ומתחברים בדפדפן. אחר כך לוחצים כאן \"לנסות שוב\". "
                 "התמלול וההערות שמורים, לא צריך להקליט מחדש.")


class ClaudeError(RuntimeError):
    pass


def _claude_exe() -> str:
    exe = shutil.which("claude") or str(HOME / ".local" / "bin" / "claude.exe")
    if not Path(exe).exists():
        raise ClaudeError("לא נמצא Claude Code (claude.exe). צריך שהוא יהיה מותקן ומחובר.")
    return exe


def logged_in() -> bool | None:
    """Whether Claude Code is signed in, from `claude auth status` (no model call, about a second).
    None when it can't tell, e.g. an older Claude Code without that command."""
    try:
        out = subprocess.run([_claude_exe(), "auth", "status"], capture_output=True, stdin=subprocess.DEVNULL,
                             encoding="utf-8", errors="replace", timeout=30,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return bool(json.loads(out.stdout).get("loggedIn"))
    except Exception:
        return None


def run(prompt: str, cwd: Path, tools: list[str] = (), resume: str | None = None,
        on_event: Callable[[str], None] | None = None, no_mcp: bool = False) -> tuple[str, str | None]:
    """Run one headless Claude Code turn. Returns (final text, session id).

    on_event gets short Hebrew progress lines (e.g. which frame Claude is looking at)."""
    cmd = [_claude_exe(), "-p", "--output-format", "stream-json", "--verbose"]
    model = settings().get("claude_model")
    if model:
        cmd += ["--model", model]
    if resume:
        cmd += ["--resume", resume]
    if no_mcp:
        cmd += ["--strict-mcp-config"]
    if tools:
        cmd += ["--allowedTools", ",".join(tools)]
    # stderr goes to a file: an unread pipe that fills up would block Claude mid-run
    errfile = tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        cmd, cwd=str(cwd), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errfile,
        encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    proc.stdin.write(prompt)
    proc.stdin.close()
    result, session, err = None, None, None
    try:
        for line in proc.stdout:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            session = ev.get("session_id") or session
            if ev.get("type") == "assistant" and on_event:
                for part in ev.get("message", {}).get("content", []):
                    if part.get("type") == "tool_use":
                        on_event(_describe_tool(part))
            elif ev.get("type") == "result":
                result = ev.get("result")
                if ev.get("is_error"):
                    err = result or ev.get("subtype")
        proc.wait(TIMEOUT_SEC)
    except subprocess.TimeoutExpired:
        proc.kill()
        raise ClaudeError("Claude לא סיים בזמן (20 דקות).")
    errfile.seek(0)
    stderr = errfile.read()[-800:]
    errfile.close()
    if err or result is None:
        detail = err or stderr or "אין תשובה"
        if any(w in detail.lower() for w in ("authenticate", "oauth", "/login", "not logged in", "401")):
            raise ClaudeError(LOGIN_EXPIRED)
        raise ClaudeError(f"Claude נכשל: {detail}")
    return result, session


def _describe_tool(part: dict) -> str:
    name, inp = part.get("name", ""), part.get("input", {})
    if name == "Read":
        f = Path(inp.get("file_path", "")).name
        m = re.match(r"f_(\d\d)-(\d\d)-(\d\d)", f)
        return f"מסתכל על הווידאו בדקה {int(m[1]) * 60 + int(m[2])}:{m[3]}" if m else f"קורא את {f}"
    if name in ("Glob", "LS", "Grep"):
        return "בודק אילו תמונות יש מהווידאו"
    if "calendar" in name:
        return "מחפש את הפגישה ביומן"
    if "draft" in name:
        return "יוצר טיוטה ב-Outlook"
    return f"משתמש ב-{name}"


def parse_json(text: str) -> dict:
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.M)
    start = text.find("{")
    if start < 0:
        raise ClaudeError("Claude לא החזיר JSON")
    try:
        obj, _ = json.JSONDecoder().raw_decode(text[start:])
    except ValueError as e:
        raise ClaudeError(f"Claude החזיר JSON לא תקין: {e}")
    return obj


# ---------- context builders ----------

def _fmt_ts(t: float) -> str:
    t = int(t)
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60:02d}:{t % 60:02d}"


def transcript_text(segments: list[dict], numbered: bool = False) -> str:
    lines = []
    for i, s in enumerate(segments):
        who = s.get("speaker") or s.get("side")
        tag = f" ({who})" if who else ""
        unclear = " [לא ברור]" if s.get("unclear") else ""
        num = f"#{i} " if numbered else ""
        lines.append(f"{num}[{_fmt_ts(s['start'])}]{tag} {s['text']}{unclear}")
    return "\n".join(lines)


def best_transcript(mid: str) -> list[dict]:
    """The transcript Claude reviewed if there is one, else whisper's raw output."""
    return jobs.read_json(mid, "transcript_fixed.json") or jobs.read_json(mid, "transcript.json", [])


def _skill_rules() -> str:
    try:
        text = (SKILL_DIR / "SKILL.md").read_text("utf-8")
    except OSError:
        return ""
    return re.sub(r"^---.*?---\s*", "", text, flags=re.S)


def summary_style(m: dict) -> str:
    """"formal": the Surpass client summary. "technical": a working summary for the team.
    Unless the user chose, an internal meeting gets the technical one."""
    d = m["details"]
    return d.get("summary_style") or ("technical" if d.get("meeting_type") == "internal" else "formal")


def lessons_file(style: str) -> Path:
    return LESSONS_TECH if style == "technical" else LESSONS


def _lessons(style: str = "formal") -> str:
    try:
        return lessons_file(style).read_text("utf-8").strip()
    except OSError:
        return ""


def docx_text(path: Path, limit: int = 7000) -> str:
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    paras = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S):
        t = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p))
        if t.strip():
            paras.append(t)
    return "\n".join(paras)[:limit]


def _previous_summary(client: str) -> str:
    d = CLIENTS_ROOT / client / "סיכומי פגישות"
    if not client or not d.exists():
        return ""
    files = sorted((p for p in d.glob("סיכום פגישה*.docx") if not p.name.startswith("~$")),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        return ""
    try:
        return f"### {files[0].name}\n{docx_text(files[0])}"
    except (OSError, KeyError, zipfile.BadZipFile):
        return ""


OUTPUT_SCHEMA = """{
  "subtitle": "<meeting name from the invite> | <client, or Surpass for an internal meeting>",
  "topic_short": "<2-5 words for the file name, e.g. אפיון קשרים בדוחות>",
  "meta": [["תאריך", "DD.MM.YYYY"], ["נושא הפגישה", "<one sentence>"], ["משתתפים", "<org>: א, ב וג  |  <other org>: ד  |  Surpass: ה וו"]],
  "sections": [ { "title": "...", "items": [ "bullet", {"owner": "באחריותנו", "text": "..."}, {"nested": ["...", "..."]}, {"bold": "..."} ] } ],
  "participants_seen": ["<names you identified from the video tiles or the transcript>"],
  "questions": [ {"text": "<a short question in Hebrew for the user: an unclear part, an uncertain owner, a name to confirm>", "at": "<mm:ss or null>"} ],
  "reply": "<one or two Hebrew sentences to the user: what you based the draft on and what to check>"
}"""


def chosen_segments(m: dict, segments: list[dict]) -> tuple[list[dict], list[dict]]:
    """The segments of the topics the user kept, and the topics left out. A segment outside every
    topic (Claude skipped it, or it was transcribed later) stays in."""
    topics = m.get("topics") or []
    out = [t for t in topics if not t.get("include", True)]
    if not out:
        return segments, []

    def dropped(seg):
        mid_t = (seg["start"] + seg.get("end", seg["start"])) / 2
        hit = [t for t in topics if t["start"] <= mid_t < t["end"]]
        return bool(hit) and not hit[0].get("include", True)

    return [x for x in segments if not dropped(x)], out


def _meeting_context(m: dict, segments: list[dict], frames: list[str]) -> str:
    d = m["details"]
    s = settings()
    segments, left_out = chosen_segments(m, segments)
    internal = d.get("meeting_type") == "internal"
    parts = [
        "## פרטי הפגישה",
        "- סוג: פגישה פנימית של Surpass, בלי לקוח" if internal else f"- לקוח: {d.get('client') or 'לא ידוע'}",
        f"- שם הפגישה בזימון: {d.get('subject') or 'לא ידוע'}",
        f"- תאריך: {d.get('date')}",
        f"- מזמין: {d.get('organizer') or 'לא ידוע'}",
        f"- מוזמנים: {', '.join(d.get('invitees') or []) or 'לא ידוע'}",
        f"- השתתפו בפועל (אישר המשתמש): {', '.join(d.get('attended') or []) or 'עוד לא אושר'}",
        f"- המשתמש (כותב הסיכום, מ-Surpass): {s['user_name']}",
        "",
        "## ההערות של המשתמש (המקור העיקרי)",
        m.get("notes", "").strip() or "(אין הערות)",
        "",
    ]
    if (d.get("instructions") or "").strip():
        parts += ["## הנחיות של המשתמש לסיכום הזה (גוברות על הכללים הכלליים, כולל על אורך ומבנה)",
                  d["instructions"].strip(), ""]
    ac = m.get("audio_check") or {}
    if segments and any("orig" in x or x.get("speaker") for x in segments):
        parts += ["## התמלול אחרי הבדיקה והתיקון שלך (שמות הדוברים בסוגריים, [לא ברור] במקומות שלא הצלחת לפענח)",
                  transcript_text(segments), ""]
    elif segments:
        side_note = ""
        if any(x.get("side") for x in segments):
            side_note = (f" (הסימון בסוגריים מגיע מהקלטת הגיבוי: '{s['user_name']}' כשהמיקרופון שלו דיבר, "
                         "'צד שני' כששמע המערכת דיבר. זה רמז טוב אבל לא מושלם.)")
        parts += [f"## תמלול אוטומטי (ivrit.ai, משובש לפעמים בשמות ומונחים){side_note}", transcript_text(segments), ""]
    else:
        parts += ["## תמלול", f"אין תמלול. {ac.get('message', '')} כתוב את הסיכום רק מההערות.", ""]
    if left_out:
        parts += ["## נושאים שהמשתמש הוציא מהסיכום",
                  "המשתמש סימן שהחלקים האלה של השיחה לא שייכים לסיכום, והם הוסרו מהתמלול שלמעלה. "
                  "אל תכתוב עליהם כלום, גם אם ראית אותם קודם בבדיקת התמלול או בתמונות. "
                  "רק אם ההערות של המשתמש מזכירות במפורש משהו מהם, ההערות גוברות.",
                  *[f"- {t['title']} ({_fmt_ts(t['start'])}-{_fmt_ts(t['end'])})" for t in left_out], ""]
    if (m.get("capture") or {}).get("mode") == "in_person":
        parts += ["## סוג המפגש",
                  "פגישה פיזית, פנים אל פנים. אין משבצות של משתתפים, ואת השיחה הקליט המיקרופון בלבד. "
                  "אם יש צילומי מסך, הם מה שהמשתמש הציג על המסך.", ""]
    if frames:
        parts += [
            "## תמונות מהווידאו",
            f"בתיקייה frames יש {len(frames)} תמונות, אחת כל {settings()['frame_interval_sec']} שניות בערך, "
            "בשם f_HH-MM-SS.jpg לפי הזמן בהקלטה (למשל f_00-12-30.jpg).",
            "השתמש בהן כדי: (1) לזהות את המשתתפים לפי השמות על המשבצות, (2) לראות מי מדבר ברגעים שבהם חשוב "
            "לשייך אמירה לאדם (משבצת הדובר מודגשת), (3) להבין מה הוצג במסך משותף. "
            "אל תקרא את כולן: בערך 10 עד 25 תמונות שנבחרו לפי הצורך.",
            "",
        ]
    prev = _previous_summary(d.get("folder") or d.get("client", ""))
    if prev:
        parts += ["## סיכום קודם של אותו לקוח (רק לטון ולסגנון, לא לתוכן)", prev, ""]
    return "\n".join(parts)


MEETING_TYPES = """# סוגי פגישות (גובר על דוגמאות הסקיל, שנכתבו לפגישה עם חוצה ישראל)
- **פגישה עם לקוח:** הלקוח הוא הארגון שהפרויקט שלו. כל ארגון אחר שהשתתף (ספק, יועץ, קבלן של הלקוח) הוא ארגון נפרד ולא חלק מהלקוח.
  בשורת המשתתפים כל ארגון בנפרד לפי הדומיין במייל של המשתתפים, למשל: "חוצה ישראל: א וב  |  Proceed: ג  |  Surpass: ד".
  לא לכתוב "לקוח (ספק)". אחריות של ספק נכתבת בשם הארגון שלו או בשם האדם ("באחריות Proceed", "באחריות יסכה").
- **פגישה פנימית של Surpass (בלי גורם חיצוני):** subtitle הוא "<שם הפגישה> | Surpass". שורת המשתתפים: "Surpass: א, ב וג".
  כולם מ-Surpass, לכן אחריות נכתבת בשם הפרטי ("באחריות דני") ולא "באחריותנו". אותו מבנה ואותו טון ענייני."""


TECHNICAL_STYLE = """# סגנון: סיכום טכני לצוות (גובר על כללי הטון, הניסוח, המבנה וההשמטה של הסקיל)
- הקוראים הם הצוות עצמו (למשל עמית וחברת צוות), לא לקוח. המטרה: שמי שלא היה בפגישה, או אנחנו בעוד חודש, נוכל להמשיך לעבוד מזה.
- מבנה מומלץ, רק הסעיפים שיש להם תוכן: "רקע ומטרה" (שורה או שתיים), "מה הוחלט", "פרטים טכניים", "בעיות ושאלות פתוחות", "המשך עבודה".
- לשמור כל פרט טכני בדיוק כמו שנאמר: שמות מערכות, כלים, ספריות, גרסאות, APIs, טבלאות, שדות, קבצים, נתיבים, הגדרות, מספרים ותאריכים. לא לרכך ולא להשמיט כי "טכני מדי". מונחים באנגלית נשארים באנגלית.
- טון ישיר ותכליתי. משפטים קצרים. לא צריך לייחס כל אמירה לדובר, אבל כן לכתוב מי החליט ומי אחראי.
- מותר להשאיר הערות פנימיות, סיכונים, דעות והתלבטויות: זה לא נשלח ללקוח.
- אחריות בשם הפרטי: "באחריות מאיה", "באחריות עמית". לא "באחריותנו".
- כשמשווים בין אפשרויות או מפרטים כמה רכיבים, מותר טבלה (item מסוג table).
- subtitle: "<שם הפגישה> | <הלקוח או הפרויקט>" (הכותרת כבר אומרת "סיכום פגישה טכני"). בשורת המשתתפים רק שמות פרטיים."""


def _rules_block(style: str = "formal") -> str:
    lessons = _lessons(style)
    return "\n".join([
        "# הכללים לכתיבת הסיכום (מתוך הסקיל meeting-summary)",
        "רלוונטיים לך סעיפים 1 עד 3 ומבנה ה-spec בסעיף 4. את בניית ה-Word, הבדיקה והמיילים עושה הכלי, לא אתה. "
        "אל תשאל שאלות באמצע ואל תפעיל כלים מלבד קריאת תמונות: מה שלא בטוח הולך לרשימת questions. "
        "כל הטקסט ב-JSON (כולל questions ו-reply) נכתב בעברית.",
        _skill_rules(),
        "",
        MEETING_TYPES,
        "",
        TECHNICAL_STYLE if style == "technical" else "",
        "",
        "# לקחים מתיקונים קודמים של המשתמש בסיכומים מהסוג הזה (גוברים על הכללים הכלליים)" if lessons else "",
        lessons,
    ])


# ---------- tasks ----------

def lookup_meeting(start: datetime, end: datetime, cwd: Path, folders: list[str]) -> dict | None:
    prompt = (
        f"Use the Outlook calendar search tool to find my meeting that overlaps the time "
        f"{start:%Y-%m-%d %H:%M} to {end:%H:%M} Israel time (a screen recording of it was made then). "
        "If several overlap, pick the one with the largest overlap; ignore all-day events and blocks I set for myself "
        "with no other attendees unless nothing else matches.\n"
        "I work at Surpass (surpass.co.il). Also decide:\n"
        "- type: 'internal' if every attendee is from Surpass, otherwise 'client'.\n"
        "- client: for a client meeting, the customer whose project this is, as it should appear in Hebrew in a meeting "
        "summary (e.g. 'חוצה ישראל', 'נתיבי ישראל'). A vendor or consultant working for the customer is not the customer. "
        "null for an internal meeting.\n"
        f"- folder: which of my project folders this meeting belongs to, exactly one of: {json.dumps(folders, ensure_ascii=False)}, "
        "or null if none fits.\n"
        "Reply ONLY with JSON: "
        '{"subject": "...", "start": "HH:MM", "end": "HH:MM", "organizer": "Full Name", '
        '"attendees": ["Full Name <email>", ...], "type": "client|internal", "client": "...", "folder": "..."}  '
        'or {"subject": null} if nothing matches.'
    )
    text, _ = run(prompt, cwd, tools=[M365 + "outlook_calendar_search"])
    data = parse_json(text)
    return data if data.get("subject") else None


def _frames(mid: str) -> list[str]:
    fdir = jobs.folder(mid) / "frames"
    return sorted(p.name for p in fdir.glob("*.jpg")) if fdir.exists() else []


REVIEW_SCHEMA = """{
  "understanding": "<3-5 Hebrew sentences: what the meeting was about, who took part (and from which organization), what was shown on screen>",
  "participants": [{"name": "<first name in Hebrew>", "org": "<organization>", "seen_in_video": true}],
  "speakers": [{"from": 0, "to": 14, "name": "<first name>"}],
  "fixes": [{"i": 12, "text": "<the whole corrected segment>"}],
  "unclear": [{"i": 40, "note": "<what is unclear, in Hebrew>"}],
  "terms": [{"heard": "<how the transcript wrote it>", "correct": "<correct spelling>"}],
  "topics": [TOPIC]
}"""
TOPIC_ITEM = '{"from": 0, "to": 14, "title": "<2-6 words>", "gist": "<one short sentence>", "relevant": true, "why": "<only when not relevant>"}'
REVIEW_SCHEMA = REVIEW_SCHEMA.replace("TOPIC", TOPIC_ITEM)

TOPICS_RULES = """לחלק את כל הפגישה לנושאים קטנים, לפי הסדר, בטווחים של מספרי קטעים שמכסים את כל התמלול בלי חפיפה ובלי חורים.
נושא הוא דקה עד חמש דקות בערך: כל פעם שהשיחה עוברת לעניין אחר, נושא חדש. פגישה של שעה תהיה בערך 10 עד 25 נושאים.
- title: שם קצר וספציפי (\"הרשאות לתיקיית SharePoint\", לא \"דיון כללי\"). gist: משפט אחד על מה נאמר.
- relevant: האם זה שייך לסיכום של הפגישה הזו. false לשיחת חולין, בדיקות שמע ומסך (\"שומעים אותי?\"), המתנה למשתתפים,
  עניינים אישיים, ונושא צדדי שלא קשור לפגישה ולא יצא ממנו משהו. בספק: true. ב-why הסבר קצר כשזה false."""


def topics_from(segments: list[dict], raw: list[dict]) -> list[dict]:
    """Claude's topics, in segment numbers, as time ranges the UI and the draft can use."""
    out = []
    for i, t in enumerate(raw or []):
        a, b = t.get("from"), t.get("to")
        if not (isinstance(a, int) and isinstance(b, int)) or not segments:
            continue
        a, b = max(0, a), min(len(segments) - 1, b)
        if a > b:
            continue
        rel = t.get("relevant", True) is not False
        out.append({"id": i, "start": segments[a]["start"], "end": segments[b].get("end", segments[b]["start"]),
                    "title": (t.get("title") or "").strip() or f"נושא {i + 1}", "gist": (t.get("gist") or "").strip(),
                    "suggested": rel, "include": rel, "why": "" if rel else (t.get("why") or "").strip()})
    out.sort(key=lambda t: t["start"])
    for x, y in zip(out, out[1:]):  # close small gaps so every moment belongs to one topic
        x["end"] = y["start"]
    if out:
        out[-1]["end"] = max(out[-1]["end"], segments[-1].get("end", segments[-1]["start"])) + 1
        out[0]["start"] = min(out[0]["start"], 0.0)
    return out


def review_transcript(mid: str, on_event: Callable[[str], None] | None = None) -> dict:
    """Claude checks whisper's transcript against the video stills, the invite and the notes: fixes names,
    terms and misheard words, works out who spoke, and marks what stays unclear."""
    from . import glossary

    m = jobs.load(mid)
    d = m["details"]
    segments = jobs.read_json(mid, "transcript.json", [])
    frames = _frames(mid)
    known = glossary.as_text()
    sides = any(x.get("side") for x in segments)
    prompt = "\n".join([
        "לפניך תמלול אוטומטי של פגישת עבודה בעברית (ivrit.ai על המחשב). הוא משובש: שמות של אנשים, מוצרים ומונחים "
        "באנגלית יוצאים לא נכון, מילים מתחלפות במילים שנשמעות דומה, ולפעמים יש משפטים חסרי היגיון. "
        "התפקיד שלך עכשיו הוא רק לבדוק ולתקן את התמלול, ולהבין את הפגישה. את הסיכום נכתוב אחר כך.",
        "",
        "## פרטי הפגישה",
        f"- שם הפגישה: {d.get('subject') or 'לא ידוע'}",
        f"- סוג: {'פנימית של Surpass' if d.get('meeting_type') == 'internal' else 'עם לקוח: ' + (d.get('client') or 'לא ידוע')}",
        f"- מוזמנים: {', '.join(d.get('invitees') or []) or 'לא ידוע'}",
        f"- המשתמש (מ-Surpass): {settings()['user_name']}",
        ("- פגישה פיזית: אין משבצות משתתפים. צילומי מסך, אם יש, הם מה שהוצג על המסך."
         if (m.get("capture") or {}).get("mode") == "in_person" else ""),
        "",
        "## ההערות שהמשתמש כתב בפגישה (עוזרות להבין מה נאמר)",
        m.get("notes", "").strip() or "(אין)",
        "",
        "## מונחים ושמות שכבר ידוע שהתמלול טועה בהם",
        known or "(אין עדיין)",
        "",
        "## התמונות מהווידאו" if frames else "",
        (f"בתיקייה frames יש {len(frames)} תמונות, בשם f_HH-MM-SS.jpg לפי הזמן בהקלטה. "
         "התחל מכמה תמונות מההתחלה כדי לזהות את המשתתפים (שמות על המשבצות) ומה מוצג במסך. "
         "המסך המשותף מראה לא פעם את האיות הנכון של מונחים, שמות מסמכים ומערכות. "
         "כשצריך לדעת מי מדבר, הסתכל בתמונה מאותו רגע: משבצת הדובר מודגשת. "
         "קרא בערך 20 עד 40 תמונות שנבחרו לפי הצורך, לא את כולן.") if frames else "",
        "",
        ("## סימון הצדדים\nבסוגריים: מי דיבר לפי ערוצי השמע של הקלטת הגיבוי "
         f"('{settings()['user_name']}' או 'צד שני'). זה אמין יותר מניחוש מהתוכן.") if sides else "",
        "",
        "## התמלול (מספר הקטע, זמן, טקסט)",
        transcript_text(segments, numbered=True),
        "",
        "## מה לעשות",
        "1. לתקן כל קטע שיש בו טעות זיהוי: שם, מונח, מילה שלא מתאימה להקשר. לשמור על מה שנאמר ובסדר שנאמר, "
        "בלי לנסח מחדש ובלי לסכם. מילות מילוי (\"בעצם\", \"כאילו\") אפשר להשאיר.",
        "2. מה שלא בטוח בו: לא לנחש. להשאיר את הטקסט ולסמן ב-unclear עם הסבר קצר.",
        "3. לזהות מי דיבר בכל חלק, בטווחים של מספרי קטעים. רק שמות שאתה בטוח בהם, אחרת להשמיט את הטווח.",
        "4. ב-terms לרשום רק שמות של אנשים, ארגונים, מוצרים, מערכות ומונחים מקצועיים שהתמלול כתב לא נכון ושצפויים לחזור "
        "בפגישות הבאות. לא ביטויים חד-פעמיים. ב-correct רק הכתיב הנכון, בלי הסברים בסוגריים. כל צורה שגויה ברשומה נפרדת.",
        "5. ב-fixes רק קטעים ששינית, עם הטקסט המלא המתוקן של הקטע.",
        "6. ב-topics: " + TOPICS_RULES,
        "",
        "כל הטקסט החופשי ב-JSON (understanding, note, org, title, gist, why) נכתב בעברית.",
        "החזר אך ורק JSON אחד במבנה הזה:",
        REVIEW_SCHEMA,
    ])
    text, session = run(prompt, jobs.folder(mid), tools=["Read"] if frames else [], on_event=on_event, no_mcp=True)
    out = parse_json(text)
    out["_session"] = session
    return out


def apply_review(segments: list[dict], review: dict) -> list[dict]:
    out = [dict(s) for s in segments]
    for f in review.get("fixes") or []:
        i = f.get("i")
        if isinstance(i, int) and 0 <= i < len(out) and f.get("text") and f["text"].strip() != out[i]["text"]:
            out[i]["orig"] = out[i]["text"]
            out[i]["text"] = f["text"].strip()
    for u in review.get("unclear") or []:
        i = u.get("i")
        if isinstance(i, int) and 0 <= i < len(out):
            out[i]["unclear"] = u.get("note") or True
    for sp in review.get("speakers") or []:
        a, b, name = sp.get("from"), sp.get("to"), sp.get("name")
        if isinstance(a, int) and isinstance(b, int) and name:
            for i in range(max(0, a), min(len(out), b + 1)):
                out[i]["speaker"] = name
    return out


def split_topics(mid: str, on_event: Callable[[str], None] | None = None) -> list[dict]:
    """Only the topic split, for a meeting whose review ran without it."""
    m = jobs.load(mid)
    segments = best_transcript(mid)
    if not segments:
        return []
    prompt = "\n".join([
        "לפניך תמלול של פגישת עבודה בעברית. המשימה היחידה עכשיו: לחלק אותו לנושאים.",
        f"שם הפגישה: {m['details'].get('subject') or 'לא ידוע'}",
        "",
        "## ההערות שהמשתמש כתב בפגישה (מה שחשוב לו)",
        m.get("notes", "").strip() or "(אין)",
        "",
        "## התמלול (מספר הקטע, זמן, טקסט)",
        transcript_text(segments, numbered=True),
        "",
        TOPICS_RULES,
        "",
        'החזר אך ורק JSON: {"topics": [' + TOPIC_ITEM + "]}",
    ])
    text, _ = run(prompt, jobs.folder(mid), on_event=on_event, no_mcp=True)
    return topics_from(segments, parse_json(text).get("topics"))


def draft(mid: str, on_event: Callable[[str], None] | None = None, session: str | None = None) -> dict:
    """Write the draft. With the review's session, Claude continues with everything it already saw
    (the frames, the raw and corrected transcript); otherwise it starts fresh with the same material."""
    m = jobs.load(mid)
    segments = best_transcript(mid)
    frames = _frames(mid)
    style = summary_style(m)
    prompt = "\n".join([
        ("עכשיו כתוב סיכום טכני של הפגישה בשביל הצוות" if style == "technical"
         else "עכשיו כתוב טיוטה של סיכום הפגישה של Surpass") + ", בדיוק לפי הכללים למטה."
        + (" השתמש בכל מה שראית ולמדת בבדיקת התמלול, ובגרסה המתוקנת שלמטה." if session else ""),
        _rules_block(style),
        "",
        "# החומר",
        _meeting_context(m, segments, frames),
        "# מה להחזיר",
        "החזר אך ורק אובייקט JSON אחד, בלי טקסט לפניו או אחריו, במבנה הזה:",
        OUTPUT_SCHEMA,
        "הסעיף האחרון ב-sections הוא תמיד \"המשך עבודה\". אם לא בטוח במשהו, כתוב את הגרסה הסבירה ושאל עליה ב-questions. "
        "קטע שסומן [לא ברור] לא נכנס לסיכום כעובדה: אם הוא חשוב, שאל עליו.",
    ])
    tools = ["Read"] if frames else []
    if session:
        try:
            text, new_session = run(prompt, jobs.folder(mid), tools=tools, resume=session, on_event=on_event, no_mcp=True)
            out = parse_json(text)
            out["_session"] = new_session
            return out
        except ClaudeError:
            pass  # the review session is gone; start fresh with the same material
    text, new_session = run(prompt, jobs.folder(mid), tools=tools, on_event=on_event, no_mcp=True)
    out = parse_json(text)
    out["_session"] = new_session
    return out


def refine(mid: str, summary: dict, instruction: str, session: str | None,
           on_event: Callable[[str], None] | None = None) -> dict:
    current = {k: summary.get(k) for k in ("subtitle", "topic_short", "meta", "sections")}
    ask = "\n".join([
        "המשתמש ערך את הסיכום. זו הגרסה הנוכחית שלו (כולל העריכות הידניות שלו, אל תבטל אותן):",
        json.dumps(current, ensure_ascii=False, indent=1),
        "",
        "הבקשה שלו:",
        instruction,
        "",
        "בצע רק את מה שהתבקש, לפי אותם כללים. החזר אך ורק JSON באותו מבנה כמו קודם "
        "(subtitle, topic_short, meta, sections, participants_seen, questions, reply). "
        "ב-reply תאר בקצרה מה שינית. ב-questions השאר רק שאלות שעדיין פתוחות.",
    ])
    if session:
        try:
            text, session = run(ask, jobs.folder(mid), tools=["Read"], resume=session, on_event=on_event, no_mcp=True)
            out = parse_json(text)
            out["_session"] = session
            return out
        except ClaudeError:
            pass  # session gone; start over with the full context
    m = jobs.load(mid)
    segments = best_transcript(mid)
    frames = _frames(mid)
    prompt = "\n".join([_rules_block(summary_style(m)), "", "# החומר", _meeting_context(m, segments, frames), "", ask,
                        "מבנה ה-JSON:", OUTPUT_SCHEMA])
    text, session = run(prompt, jobs.folder(mid), tools=["Read"] if frames else [], on_event=on_event, no_mcp=True)
    out = parse_json(text)
    out["_session"] = session
    return out


def learn(mid: str, draft_spec: dict, final_spec: dict) -> list[str]:
    """Compare Claude's first draft with what the user approved and save general lessons."""
    pick = lambda s: {k: s.get(k) for k in ("subtitle", "meta", "sections")}  # noqa: E731
    if pick(draft_spec) == pick(final_spec):
        return []
    style = summary_style(jobs.load(mid))
    prompt = "\n".join([
        "השווה בין הטיוטה שכתבת לסיכום פגישה " + ("טכני לצוות" if style == "technical" else "ללקוח")
        + " לבין הגרסה שהמשתמש אישר אחרי שתיקן אותה.",
        "חלץ לקחים כלליים לסיכומים הבאים: סגנון, ניסוח, מה הוא מוחק, מה הוא מוסיף, מבנה, שמות. "
        "לא עובדות של הפגישה הזו ולא לקחים שכבר מופיעים ברשימה הקיימת או בכללים. "
        "כל לקח במשפט אחד בעברית, פעולי (\"לכתוב...\", \"לא לכתוב...\"). אם אין לקח כללי, החזר רשימה ריקה.",
        "",
        "## לקחים קיימים", _lessons(style) or "(אין)",
        "", "## הטיוטה שלך", json.dumps(pick(draft_spec), ensure_ascii=False, indent=1),
        "", "## מה שהמשתמש אישר", json.dumps(pick(final_spec), ensure_ascii=False, indent=1),
        "", 'החזר רק JSON: {"lessons": ["...", "..."]} עם 0 עד 5 לקחים.',
    ])
    text, _ = run(prompt, jobs.folder(mid), no_mcp=True)
    lessons = [x.strip() for x in parse_json(text).get("lessons", []) if x.strip()]
    if lessons:
        with lessons_file(style).open("a", encoding="utf-8") as f:
            f.write(f"\n## {datetime.now():%d.%m.%Y} ({jobs.load(mid)['details'].get('subject') or mid})\n")
            f.writelines(f"- {x}\n" for x in lessons)
    return lessons


def email_draft(mid: str, docx_path: str, on_event: Callable[[str], None] | None = None) -> str:
    m = jobs.load(mid)
    s = settings()
    d = m["details"]
    voice = ""
    for name in ("SKILL.md", "my-voice.md"):
        p = HOME / ".claude" / "skills" / "natural-email" / name
        if p.exists():
            voice += f"\n### {name}\n" + re.sub(r"^---.*?---\s*", "", p.read_text("utf-8"), flags=re.S)
    prompt = "\n".join([
        f"צור טיוטה (לא לשלוח!) ב-Outlook עם הכלי outlook_create_draft, טקסט רגיל, אל {s['reviewer_name']} "
        f"({s['reviewer_email']}), שמבקשת ממנו לעבור על סיכום הפגישה לפני שליחה ללקוח.",
        f"הפגישה: {d.get('subject')} עם {d.get('client')}, בתאריך {d.get('date')}. "
        f"משתתפים: {', '.join(d.get('attended') or d.get('invitees') or [])}.",
        f"הקובץ: {Path(docx_path).name} (הכלי לא מצרף קבצים, המשתמש יצרף ידנית).",
        f"הסגנון של {s['user_name']}, לפי הסקיל natural-email:",
        voice,
        "דוגמה מהסקיל של הסיכומים: \"היי אור, מצרף את הסיכום של הפגישה היום עם ... תוכל לעבור עליו לפני שאני שולח להם? "
        "אני מתכנן לשלוח ל... ו... בעותק. תודה! עמית\"",
        "אחרי שיצרת את הטיוטה, החזר רק JSON: {\"subject\": \"...\", \"body\": \"...\"}",
    ])
    text, _ = run(prompt, jobs.folder(mid), tools=[M365 + "outlook_create_draft"], on_event=on_event)
    out = parse_json(text)
    return out.get("body", "")


def window_for(m: dict) -> tuple[datetime, datetime] | None:
    if not m.get("recorded_start"):
        return None
    start = datetime.fromisoformat(m["recorded_start"])
    return start, start + timedelta(seconds=m.get("duration") or 1800)
