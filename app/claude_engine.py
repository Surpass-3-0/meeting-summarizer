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
import threading
import time
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable

from . import jobs
from .config import BRIEF_EXAMPLES, HOME, LESSONS, LESSONS_BRIEF, LESSONS_NATURAL, LESSONS_TECH, SKILL_DIR, settings
from .export import style_of

M365 = "mcp__claude_ai_Microsoft_365__"
QUIET_SEC = 15 * 60   # no sign of life from Claude for this long: it is stuck
TOTAL_SEC = 60 * 60
LOGIN_EXPIRED = ("Claude Code לא מחובר: ההתחברות שלו פגה, ולכן Claude לא רץ. כדי לחבר מחדש: פותחים PowerShell, "
                 "מריצים ⁦claude⁩, כותבים בתוכו ⁦/login⁩ ומתחברים בדפדפן. אחר כך לוחצים כאן \"לנסות שוב\". "
                 "התמלול וההערות שמורים, לא צריך להקליט מחדש.")


class ClaudeError(RuntimeError):
    pass


class CannotRun(ClaudeError):
    """Claude can't run now (signed out, out of quota, stuck, no network): starting over would not help."""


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


_TEMPORARY = re.compile(r"timed out|timeout|econn|enotfound|eai_again|socket hang up|fetch failed|connection error|"
                        r"network error|overloaded|internal server error|bad gateway|service unavailable|"
                        r"api error:? (?:5\d\d|429)", re.I)
_SIGNED_OUT = re.compile(r"authenticat|oauth|/login|not logged in|\b401\b", re.I)
_NO_QUOTA = re.compile(r"usage limit|limit reached|hit your limit|out of .*usage", re.I)


def run(prompt: str, cwd: Path, tools: list[str] = (), resume: str | None = None,
        on_event: Callable[[str], None] | None = None, no_mcp: bool = False, retry: bool = True) -> tuple[str, str | None]:
    """Run one headless Claude Code turn. Returns (final text, session id).

    on_event gets short Hebrew progress lines (e.g. which frame Claude is looking at).
    retry: try again after a passing network or server problem (not for a step that creates something outside)."""
    waits = (5, 20) if retry else ()
    for k in range(len(waits) + 1):
        try:
            return _run_once(prompt, cwd, tools, resume, on_event, no_mcp)
        except _Temporary as e:
            if k == len(waits):
                raise CannotRun(f"Claude נכשל: {e}")
            if on_event:
                on_event("תקלת תקשורת זמנית מול Claude, מנסה שוב")
            time.sleep(waits[k])


class _Temporary(Exception):
    pass


def _kill_tree(proc) -> None:
    subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def _run_once(prompt, cwd, tools, resume, on_event, no_mcp) -> tuple[str, str | None]:
    # partial messages: a long answer is written for many minutes, and without them it looks like silence to the watchdog
    cmd = [_claude_exe(), "-p", "--output-format", "stream-json", "--include-partial-messages", "--verbose"]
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
    alive = {"at": time.time(), "stuck": False}
    began, done = time.time(), threading.Event()

    def watchdog():  # the loop below waits for Claude's next line, so the time limit needs a thread of its own
        while not done.wait(5):
            if time.time() - alive["at"] > QUIET_SEC or time.time() - began > TOTAL_SEC:
                alive["stuck"] = True
                _kill_tree(proc)
                return
    threading.Thread(target=watchdog, daemon=True).start()
    result, session, err = None, None, None
    try:
        try:
            proc.stdin.write(prompt)
            proc.stdin.close()
        except OSError:
            pass  # Claude stopped before reading it; the reason is in its output
        for line in proc.stdout:
            alive["at"] = time.time()
            if line.startswith('{"type":"stream_event"'):
                continue  # a piece of the answer; the whole of it comes at the end
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            session = ev.get("session_id") or session
            if ev.get("type") == "assistant" and on_event:
                for part in ev.get("message", {}).get("content", []):
                    if isinstance(part, dict) and part.get("type") == "tool_use":
                        on_event(_describe_tool(part))
            elif ev.get("type") == "result":
                result = ev.get("result")
                if ev.get("is_error"):
                    err = result or ev.get("subtype")
        proc.wait(60)
    except subprocess.TimeoutExpired:
        _kill_tree(proc)
    finally:
        done.set()
        proc.stdout.close()
    errfile.seek(0)
    stderr = errfile.read()[-800:]
    errfile.close()
    if alive["stuck"]:
        raise CannotRun("Claude לא הגיב הרבה זמן ועצרתי אותו. התמלול וההערות שמורים, אפשר לנסות שוב.")
    if err or result is None:
        detail = (err or stderr or "אין תשובה").strip()
        if _NO_QUOTA.search(detail):
            raise CannotRun(f"נגמרה מכסת השימוש ב-Claude: {detail}. הכל שמור, אפשר לנסות שוב כשהמכסה מתחדשת.")
        if _SIGNED_OUT.search(detail):
            raise CannotRun(LOGIN_EXPIRED)
        if _TEMPORARY.search(detail):
            raise _Temporary(detail)
        raise ClaudeError(f"Claude נכשל: {detail}")
    return result, session


def ask(prompt: str, cwd: Path, check: Callable[[dict], str | None] | None = None, **kw) -> dict:
    """A turn that answers with JSON. A reply that can't be used gets one chance to be fixed, in the same session.
    The session comes back as "_session"."""
    text, session = run(prompt, cwd, **kw)
    try:
        out = _checked(text, check)
    except ClaudeError as e:
        if not session:
            raise
        kw = {**kw, "resume": session}
        text, session = run(f"אי אפשר לקרוא את התשובה האחרונה שלך: {e}. החזר אותה שוב במלואה, כאובייקט JSON אחד תקין, "
                            "בלי טקסט לפניו או אחריו, ועם \\\" במקום כל גרשיים בתוך מחרוזת.", cwd, **kw)
        out = _checked(text, check)
    out["_session"] = session
    return out


def _checked(text: str, check) -> dict:
    out = parse_json(text)
    problem = check(out) if check else None
    if problem:
        raise ClaudeError(problem)
    return out


def _with_session(session: str | None, short: Callable[[], str], full: Callable[[], str], cwd: Path, **kw) -> dict:
    """Continue the session when it is still there, else start over with the whole material."""
    if session:
        try:
            return ask(short(), cwd, resume=session, **kw)
        except CannotRun:
            raise
        except ClaudeError as e:
            print("session not continued, starting fresh:", e)
    return ask(full(), cwd, **kw)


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
        obj, _ = json.JSONDecoder(strict=False).raw_decode(text[start:])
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
    """The style to write the meeting in (see export.style_of)."""
    return style_of(m["details"])


def lessons_file(style: str) -> Path:
    return {"technical": LESSONS_TECH, "natural": LESSONS_NATURAL, "brief": LESSONS_BRIEF}.get(style, LESSONS)


_CLIENT_TAG = re.compile(r"\[לקוח:\s*([^\]]+)\]")


def lesson_client(m: dict) -> str:
    """Whose lessons a client summary learns from and adds to: the client, else its folder."""
    d = m["details"]
    return (d.get("client") or d.get("folder") or "").strip()


def _lessons(style: str = "formal", client: str | None = None) -> str:
    """The lessons of this kind of summary. Client lessons are kept per client: a block whose header
    carries [לקוח: X] applies only to X's summaries (what Advance wanted is not what Or approved for
    Hatzi Israel); a block with no tag applies to every client."""
    try:
        text = lessons_file(style).read_text("utf-8").strip()
    except OSError:
        return ""
    if style != "formal" or client is None:
        return text
    blocks = re.split(r"(?m)^(?=## )", text)
    keep = []
    for b in blocks:
        tag = _CLIENT_TAG.search(b.split("\n", 1)[0])
        if not tag or tag.group(1).strip() == client:
            keep.append(b.strip())
    return "\n\n".join(x for x in keep if x)


def docx_text(path: Path, limit: int = 7000) -> str:
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    paras = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S):
        t = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p))
        if t.strip():
            paras.append(t)
    return "\n".join(paras)[:limit]


def _previous_summary(m: dict, style: str) -> str:
    """The last summary of the same client the user approved in this style, as a sample of the tone."""
    if style not in ("formal", "brief"):
        return ""
    d = m["details"]
    for x in jobs.all_meetings():  # newest first
        xd = x["details"]
        if x["id"] == m["id"] or not x.get("approved_at") or not x.get("docx_path"):
            continue
        same = (xd.get("folder") or xd.get("client")) == (d.get("folder") or d.get("client"))
        if not same or (x.get("docx_style") or style_of(xd, jobs.read_json(x["id"], "summary.json"))) != style:
            continue
        try:
            p = Path(x["docx_path"])
            return f"### {p.name}\n{docx_text(p)}"
        except (OSError, KeyError, zipfile.BadZipFile):
            continue
    return ""


OUTPUT_SCHEMA = """{
  "subtitle": "<meeting name from the invite> | <client, or Surpass for an internal meeting>",
  "topic_short": "<2-5 words for the file name, e.g. אפיון קשרים בדוחות>",
  "meta": [["תאריך", "DD.MM.YYYY"], ["נושא הפגישה", "<one sentence>"], ["משתתפים", "<org>: א, ב וג  |  <other org>: ד  |  Surpass: ה וו"]],
  "sections": [
    { "title": "<content section, no number: the builder numbers the sections>", "items": [
      "bullet", {"bold": "a key point"}, {"nested": ["...", "..."]},
      {"table": {"widths": [2100, 3700, 3226], "rows": [["header", "...", "..."], ["...", "...", "..."]]}} ] },
    { "title": "המשך עבודה", "items": [
      {"sub": "מה סוכם"}, "<decision, or a meeting already set>",
      {"sub": "נושאים פתוחים"}, "<what is still open, and when or where it will be closed>",
      {"sub": "משימות"},
      {"tasks": [["<task>", "<owner: first name, Surpass, or the organization>", "<date, or: לפני פגישת ההמשך / בהקדם / שוטף / תיקבע בהמשך / אחרי ...>"]]} ] }
  ],
  "participants_seen": ["<names you identified from the video tiles or the transcript>"],
  "questions": [ {"text": "<a short question in Hebrew for the user: an unclear part, an uncertain owner, a name to confirm>", "at": "<mm:ss or null>"} ],
  "reply": "<one or two Hebrew sentences to the user: what you based the draft on and what to check>"
}"""

BRIEF_SCHEMA = """{
  "subtitle": "<meeting name from the invite> | <client, or Surpass for an internal meeting>",
  "topic_short": "<2-5 words for the file name>",
  "meta": [["תאריך", "DD.MM.YYYY"], ["משתתפים", "<org>: א, ב וג  |  Surpass: ד, ה וו"]],
  "sections": [
    { "title": "מטרת הפגישה", "items": [ {"p": "<one sentence, two at most>"}, {"p": "<optional: one sentence on the main thing that came up>"} ] },
    { "title": "<content section by subject, e.g. פידבקים שעלו במסגרת השימוש במערכת>", "items": [
      {"owner": "<short label>:", "text": "<one noun-phrase sentence>"},
      {"p": "<optional closing sentence of the section>"} ] },
    { "title": "צעדים להמשך", "items": [
      {"text": "<the task: one action, with its date only when one was set, no period at the end>", "by": "<who it is on: Surpass, the organization, or a first name>"},
      {"p": "<optional: בנוסף סוכם כי ...>"} ] }
  ],
  "participants_seen": ["<names you identified from the video tiles or the transcript>"],
  "questions": [ {"text": "<a short question in Hebrew for the user: an unclear part, an uncertain owner, a name to confirm>", "at": "<mm:ss or null>"} ],
  "reply": "<one or two Hebrew sentences to the user: what you based the draft on and what to check>"
}"""

NATURAL_SCHEMA = """{
  "subtitle": "<a short, human name for the conversation> | <client, or Surpass for an internal meeting>",
  "topic_short": "<2-5 words for the file name>",
  "meta": [["תאריך", "DD.MM.YYYY, HH:MM עד HH:MM"], ["משתתפים", "<org>: א וב  |  Surpass: ג, ד וה"]],
  "sections": [
    { "title": "בקצרה", "kind": "tldr", "items": ["<2-4 sentences: what the conversation was about and where it ended>"] },
    { "title": "<what this part was about, in plain words>", "kind": "part", "time": "MM:SS-MM:SS", "items": [
      "<what was said, who raised it, how it developed>",
      {"bold": "<the key point of this part, if there is one>"},
      {"nested": ["...", "..."]},
      {"quote": "<a sentence someone said that captures the point, close to their words>", "who": "<first name>"},
      {"callout": "<one thing to remember from this part>", "tone": "key | decision | question | warning"} ] },
    { "title": "הדברים החשובים", "kind": "highlights", "items": ["<3-6 takeaways that matter after the meeting>"] },
    { "title": "מה הלאה", "items": [
      {"sub": "הוחלט"}, "...", {"sub": "עוד פתוח"}, "...", {"sub": "משימות"},
      {"tasks": [["<task>", "<owner: first name, Surpass, or the organization>", "<date, or: בהקדם / שוטף / תיקבע בהמשך / אחרי ...>"]]} ] }
  ],
  "participants_seen": ["<names you identified from the video tiles or the transcript>"],
  "questions": [ {"text": "<a short question in Hebrew for the user>", "at": "<mm:ss or null>"} ],
  "reply": "<one or two Hebrew sentences to the user: what you based the draft on and what to check>"
}"""

NATURAL_STYLE = """# סגנון: סיכום טבעי של השיחה (גובר על כללי המבנה, הטון וההשמטה של הסקיל, ועל הסגנון של סיכום טכני)
- המטרה: מי שלא היה בשיחה יבין מה קרה בה, לפי הסדר, ומה היה חשוב. כמו שחבר לעבודה שהיה שם היה מספר לך, מסודר והגיוני.
- מבנה: "בקצרה" (kind tldr, 2 עד 4 משפטים), ואחריו חלקי השיחה לפי הסדר שבו קרו (kind part), "הדברים החשובים" (kind highlights)
  ו"מה הלאה" בסוף (הוחלט, עוד פתוח וטבלת משימות). חלק שאין לו תוכן לא נכנס, למשל "מה הלאה" בשיחה שלא נסגר בה כלום.
- חלקי השיחה: חלק לכל מעבר נושא אמיתי, בדרך כלל 3 עד 7 חלקים. בכל חלק time עם טווח הזמנים בהקלטה (MM:SS-MM:SS,
  או H:MM:SS בשיחה ארוכה משעה), ואם אין תמלול עם זמנים, בלי time. כותרת החלק אומרת במילים פשוטות על מה דיברו.
- בתוך חלק: מה נאמר ואיך הדיון התפתח, מי העלה מה ("אורן הסביר ש...", "מאיה שאלה..."), הסכמות ואי-הסכמות, דוגמאות
  ומספרים שנאמרו. מותר לייחס אמירות לאנשים בשמם הפרטי, וזה רצוי כשזה עוזר להבין.
- quote: רק כשמשפט שמישהו אמר מעביר את הנקודה טוב יותר מתיאור, קרוב למילים שלו. לא יותר מ-2 עד 3 בכל הסיכום.
- callout: הדבר שהכי כדאי לזכור מחלק מסוים. tone: key לדבר חשוב, decision להחלטה, question לשאלה שנשארה פתוחה,
  warning לסיכון או למשהו שצריך לשים לב אליו. לכל היותר אחד בחלק, ולא בכל חלק.
- אורך: שיחה של חצי שעה נכנסת בערך ב-2 עד 3 עמודים. בכל חלק 2 עד 4 בולטים, וכל בולט עד 2 או 3 שורות. מה שלא עוזר
  להבין את השיחה (פרט שולי, הסבר שחוזר על עצמו) לא נכנס.
- "הדברים החשובים": 3 עד 6 תובנות שחשוב לזכור אחרי השיחה, לא חזרה על כל מה שכתוב בחלקים.
- טון: עברית טבעית וזורמת, משפטים שלמים, בלי ניפוח ובלי שפת פרוטוקול ("הוצג", "הועלה", "יינתן דגש"). לא תוויות עם נקודתיים
  בתחילת כל בולט. המשתמש (כותב הסיכום) נכתב בשמו הפרטי, כמו כל משתתף.
- מה להשמיט: שיחת חולין, בדיקות שמע ומסך, וחזרות. פרטים טכניים, מספרים ושמות של מערכות נשארים כמו שנאמרו.
- משימות: כמו בשאר הסגנונות, כל המשימות בטבלה אחת בסוף עם אחראי ומועד, בלי להמציא מועד ללקוח.
- בלי מספרים בכותרות (העיצוב ממספר את חלקי השיחה בעצמו)."""


BRIEF_STYLE = """# סגנון: סיכום תמציתי, לפי אור (גובר על כללי המבנה, המשימות, הטון והאורך של הסקיל)
- הקורא הוא מנהל אצל הלקוח. הוא צריך להבין בדקה למה נפגשנו, מה עלה ומה עושים עכשיו. **עמוד אחד, ובפגישה עמוסה במיוחד עמוד וחצי.**
  אם יצא ארוך יותר, מאחדים נקודות ומשמיטים את הפחות חשובות. לא מקצרים על ידי השמטה של דרישה, החלטה או צעד להמשך.
- **מבנה קבוע, בלי מספור:** "מטרת הפגישה", אחריה סעיף או שניים של תוכן (שלושה רק כשאין ברירה) ובסוף "צעדים להמשך".
  אין "המשך עבודה", אין "מה סוכם", אין "נושאים פתוחים" ואין טבלת משימות או טבלאות אחרות. אין שורת "נושא הפגישה" בפרטים.
- **מטרת הפגישה:** פסקה אחת של משפט אחד (item מסוג p) בנוסח "במסגרת <התהליך> קיימנו פגישה עם <מי> במטרה <לקבל / לבחון / לזהות / להציג ...>".
  אם יש מסקנה מרכזית אחת, עוד פסקה של משפט אחד: "במהלך הפגישה עלה כי ...".
- **סעיפי התוכן:** כותרת עניינית לפי מה שהיה בפגישה ("פידבקים שעלו במסגרת השימוש במערכת", "הנושאים שבהם זוהה פוטנציאל להרחבת
  השימוש ב-AI", "עיקרי הדיון", "הנושאים שסוכמו"). בכל סעיף 1 עד 5 בולטים, וכל בולט הוא תווית קצרה של 2 עד 5 מילים עם נקודתיים
  (owner) ואחריה **משפט אחד** (text) בלשון שם פעולה: "שיפור אופן הצגת ...", "בחינת ...", "השוואת ... במטרה ...", "שילוב ...".
  המשפט אומר מה הצורך או הכיוון ולשם מה. בלי רקע, בלי דוגמאות, בלי סוגריים ובלי הסבר טכני.
- **נקודה אחת לנושא:** נקודות שאומרות אותו דבר מזוויות שונות נכתבות כבולט אחד. נקודה שלא הובילה לדרישה, להחלטה או לצעד לא נכנסת.
- **בלי ייחוס לדוברים** ("אלכס ציין", "נשאל") ובלי ציטוטים. כותבים מה עלה, לא מי אמר. שמות מופיעים רק בשורת המשתתפים ובצעדים להמשך.
- **צעדים להמשך:** בולט לכל צעד, **קודם המשימה ובסוף האחראי**: "העלאת גרסה ... עד 03.12 - **Surpass**" (המקף והדגשת האחראי נעשים בעיצוב).
  by הוא "Surpass", שם הארגון ("חוצה ישראל") או שם פרטי ("אלכס") כשהצעד שלו אישית. הוא לא חוזר בתוך text ואין בו מקף או נקודתיים.
  text מתחיל בשם פעולה ונגמר בלי נקודה: "העלאת גרסה ... עד 03.12", "העברת דוגמאות ... לטובת ...". המועד, כשיש, הוא חלק מהמשימה ("עד 06.12",
  "תוך שבוע ממועד קבלתם"). למשימה של הלקוח שלא נאמר לה מועד לא כותבים מועד, וגם לא "בהקדם". 3 עד 7 צעדים, ומאחדים צעדים קרובים של אותו אחראי.
  הסכמה על דרך עבודה שאינה משימה של מישהו נכתבת בסוף הסעיף כפסקה (p): "בנוסף סוכם כי ...". לא חובה.
- **טון:** עברית ניהולית, עניינית ומאופקת, שמתאימה לשליחה להנהלה של הלקוח. לשון מכובדת אבל פשוטה, משפטים שלמים שמסתיימים בנקודה.
  בגוף ראשון רבים על Surpass ("קיימנו", "הצגנו"). דברים שליליים מנוסחים כשיפור ("שיפור יכולת המערכת ..."), בלי לרכך עד שלא ברור מה צריך.
- בלי פסיק לפני ו' החיבור."""


STEPS = "צעדים להמשך"  # the brief style's closing section
_STEP_OWNER = re.compile(r"^(.{1,40}?)\s*[-–:]$")


def task_first(sections: list[dict]) -> None:
    """In the brief style a step is the task and then who it is on, also when Claude wrote it the other way around."""
    for sec in sections:
        if STEPS not in str(sec.get("title") or ""):
            continue
        for it in sec.get("items") or []:
            if not isinstance(it, dict) or not {"owner", "by"} & set(it):
                continue
            who, text = str(it.pop("owner", "") or "").strip(), str(it.get("text") or "").strip()
            by = str(it.get("by") or "").strip() or who
            m = _STEP_OWNER.match(by)
            it.update(text=text[:-1] if text.endswith(".") and not text.endswith("..") else text, by=m[1] if m else by)


def owner_first(summary: dict | None) -> bool:
    """A brief summary from before this order: its steps stay the way they were approved."""
    return any(isinstance(it, dict) and "owner" in it
               for sec in (summary or {}).get("sections") or [] if STEPS in str(sec.get("title") or "")
               for it in sec.get("items") or [])


def _example_steps(text: str) -> str:
    """Or's summaries were written with the owner first. Claude sees their steps in the order used now; the files stay."""
    out, steps = [], False
    for line in text.splitlines():
        if line.startswith("**"):
            steps = STEPS in line
        m = re.match(r"- \*\*(.+?)\s*-\*\*\s*(.+?)\.?$", line) if steps else None
        out.append(f"- {m[2]} - **{m[1]}**" if m else line)
    return "\n".join(out)


def _brief_examples() -> str:
    try:
        files = sorted(BRIEF_EXAMPLES.glob("*.txt"))[:3]
        texts = [_example_steps(f.read_text("utf-8").strip()) for f in files]
    except OSError:
        return ""
    if not texts:
        return ""
    return ("# סיכומים שאור כתב בעצמו. ככה זה צריך להיראות: באורך, במבנה, בטון וברמת הפירוט\n"
            "(הטקסט המודגש מסומן ב-**. בצעדים להמשך הסדר כאן כבר הותאם לכלל: קודם המשימה ובסוף האחראי. "
            "התוכן שלהם שייך לפגישות אחרות, לא להעתיק ממנו עובדות.)\n\n"
            + "\n\n---\n\n".join(texts))


def schema_for(style: str) -> str:
    return {"natural": NATURAL_SCHEMA, "brief": BRIEF_SCHEMA}.get(style, OUTPUT_SCHEMA)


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


def _meeting_context(m: dict, segments: list[dict], frames: list[str], style: str | None = None) -> str:
    style = style or summary_style(m)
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
    prev = _previous_summary(m, style)
    if prev:
        note = ", ולא לסדר בצעדים להמשך: קודם המשימה ובסוף האחראי" if style == "brief" else ""
        parts += [f"## סיכום קודם של אותו לקוח (רק לטון ולסגנון, לא לתוכן{note})", prev, ""]
    return "\n".join(parts)


MEETING_TYPES = """# סוגי פגישות (גובר על דוגמאות הסקיל, שנכתבו לפגישה עם חוצה ישראל)
- **פגישה עם לקוח:** הלקוח הוא הארגון שהפרויקט שלו. כל ארגון אחר שהשתתף (ספק, יועץ, קבלן של הלקוח) הוא ארגון נפרד ולא חלק מהלקוח.
  בשורת המשתתפים כל ארגון בנפרד לפי הדומיין במייל של המשתתפים, למשל: "חוצה ישראל: א וב  |  Proceed: ג  |  Surpass: ד".
  לא לכתוב "לקוח (ספק)". בטבלת המשימות, האחראי מצד ספק הוא שם הארגון שלו או שם האדם ("Proceed", "יסכה").
- **פגישה פנימית של Surpass (בלי גורם חיצוני):** subtitle הוא "<שם הפגישה> | Surpass". שורת המשתתפים: "Surpass: א, ב וג".
  כולם מ-Surpass, לכן בטבלת המשימות האחראי הוא שם פרטי ("דני") ולא "Surpass". אותו מבנה ואותו טון ענייני."""


TECHNICAL_STYLE = """# סגנון: סיכום טכני לצוות (גובר על כללי הטון, הניסוח, המבנה וההשמטה של הסקיל)
- הקוראים הם הצוות עצמו (למשל עמית וחברת צוות), לא לקוח. המטרה: שמי שלא היה בפגישה, או אנחנו בעוד חודש, נוכל להמשיך לעבוד מזה.
- מבנה מומלץ, רק הסעיפים שיש להם תוכן: "רקע ומטרה" (שורה או שתיים), "מה הוחלט", "פרטים טכניים", "בעיות ושאלות פתוחות", "המשך עבודה".
- לשמור כל פרט טכני בדיוק כמו שנאמר: שמות מערכות, כלים, ספריות, גרסאות, APIs, טבלאות, שדות, קבצים, נתיבים, הגדרות, מספרים ותאריכים. לא לרכך ולא להשמיט כי "טכני מדי". מונחים באנגלית נשארים באנגלית.
- טון ישיר ותכליתי. משפטים קצרים. לא צריך לייחס כל אמירה לדובר, אבל כן לכתוב מי החליט ומי אחראי.
- מותר להשאיר הערות פנימיות, סיכונים, דעות והתלבטויות: זה לא נשלח ללקוח.
- בטבלת המשימות האחראי הוא שם פרטי ("מאיה", "עמית"), לא "Surpass".
- כשמשווים בין אפשרויות או מפרטים כמה רכיבים, מותר טבלה (item מסוג table).
- subtitle: "<שם הפגישה> | <הלקוח או הפרויקט>" (הכותרת כבר אומרת "סיכום פגישה טכני"). בשורת המשתתפים רק שמות פרטיים."""


def _rules_block(style: str = "formal", client: str | None = None) -> str:
    lessons = _lessons(style, client)
    return "\n".join([
        "# הכללים לכתיבת הסיכום (מתוך הסקיל meeting-summary)",
        "רלוונטיים לך סעיפים 1 עד 3 ומבנה ה-spec בסעיף 4. את בניית ה-Word, הבדיקה והמיילים עושה הכלי, לא אתה. "
        "אל תשאל שאלות באמצע ואל תפעיל כלים מלבד קריאת תמונות: מה שלא בטוח הולך לרשימת questions. "
        "כל הטקסט ב-JSON (כולל questions ו-reply) נכתב בעברית.",
        _skill_rules(),
        "",
        MEETING_TYPES,
        "",
        {"technical": TECHNICAL_STYLE, "natural": NATURAL_STYLE, "brief": BRIEF_STYLE}.get(style, ""),
        "",
        _brief_examples() if style == "brief" else "",
        "",
        ("# לקחים מתיקונים קודמים של המשתמש בסיכומים מהסוג הזה (גוברים על הכללים הכלליים)" if style != "formal"
         else f"# לקחים מתיקונים קודמים של המשתמש בסיכומים ל{client or 'לקוחות'} (גוברים על הכללים הכלליים, "
              "חוץ מהמבנה שאור קבע: מה סוכם, נושאים פתוחים וטבלת משימות עם אחראי ומועד)") if lessons else "",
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
    data = ask(prompt, cwd, tools=[M365 + "outlook_calendar_search"])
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
    return ask(prompt, jobs.folder(mid), tools=["Read"] if frames else [], on_event=on_event, no_mcp=True)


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
    out = ask(prompt, jobs.folder(mid), on_event=on_event, no_mcp=True)
    return topics_from(segments, out.get("topics"))


STYLE_ASK = {
    "technical": "עכשיו כתוב סיכום טכני של הפגישה בשביל הצוות",
    "natural": "עכשיו כתוב סיכום טבעי של השיחה: מה קרה בה, חלק אחרי חלק, ומה היה חשוב",
    "brief": "עכשיו כתוב סיכום תמציתי של הפגישה, לפי אור",
    "formal": "עכשיו כתוב טיוטה של סיכום הפגישה של Surpass",
}
STYLE_CLOSING = {
    "natural": "בסוף בא \"מה הלאה\", עם הוחלט, עוד פתוח ומשימות, אם היה משהו כזה בשיחה. "
               "כל המשימות של כל הצדדים נכנסות רק לטבלת tasks, לא כבולטים בסעיפי התוכן, ולכל אחת יש אחראי ומועד. ",
    "brief": "הסעיף האחרון ב-sections הוא תמיד \"צעדים להמשך\". כל הצעדים של כל הצדדים נמצאים רק בו, "
             "ובכל צעד קודם המשימה (text, כולל המועד) ובסוף האחראי (by). ",
    "formal": "הסעיף האחרון ב-sections הוא תמיד \"המשך עבודה\", עם שלושת החלקים בסדר הזה: מה סוכם, נושאים פתוחים ומשימות. "
              "כל המשימות של כל הצדדים נכנסות רק לטבלת tasks, לא כבולטים בסעיפי התוכן, ולכל אחת יש אחראי ומועד. ",
}


def _summary_problem(out: dict) -> str | None:
    """Why a summary that came back can't be used, if it can't."""
    secs = out.get("sections")
    if not isinstance(secs, list) or not secs or not all(isinstance(s, dict) and isinstance(s.get("items"), list) for s in secs):
        return "חסרים בה סעיפים (sections), או שלסעיף אין items"
    if not isinstance(out.get("meta"), list):
        return "חסרה בה טבלת הפרטים (meta)"
    return None


def draft(mid: str, on_event: Callable[[str], None] | None = None, session: str | None = None) -> dict:
    """Write the draft. With the review's session, Claude continues with everything it already saw
    (the frames, the raw and corrected transcript); otherwise it starts fresh with the same material."""
    m = jobs.load(mid)
    segments = best_transcript(mid)
    frames = _frames(mid)
    style = summary_style(m)

    def prompt(cont: bool) -> str:
        return "\n".join([
            STYLE_ASK[style] + ", בדיוק לפי הכללים למטה."
            + (" השתמש בכל מה שראית ולמדת בבדיקת התמלול, ובגרסה המתוקנת שלמטה." if cont else ""),
            _rules_block(style, lesson_client(m)),
            "",
            "# החומר",
            _meeting_context(m, segments, frames, style),
            "# מה להחזיר",
            "החזר אך ורק אובייקט JSON אחד, בלי טקסט לפניו או אחריו, במבנה הזה:",
            schema_for(style),
            STYLE_CLOSING.get(style, STYLE_CLOSING["formal"])
            + "משימה של Surpass בלי מועד שנאמר: כתוב תאריך מוצע (DD.MM, שבוע עד שבועיים, ולפני פגישת ההמשך כשצריך) "
            "ושאל עליו ב-questions. לא מועד מעורפל כמו \"בעוד כשבועיים\". "
            "אם לא בטוח במשהו, כתוב את הגרסה הסבירה ושאל עליה ב-questions. "
            "קטע שסומן [לא ברור] לא נכנס לסיכום כעובדה: אם הוא חשוב, שאל עליו.",
        ])
    return _with_session(session, lambda: prompt(True), lambda: prompt(False), jobs.folder(mid),
                         check=_summary_problem, tools=["Read"] if frames else [], on_event=on_event, no_mcp=True)


def refine(mid: str, summary: dict, instruction: str, session: str | None,
           on_event: Callable[[str], None] | None = None) -> dict:
    """Change the summary as the user asked. It stays in the style it was written in, also when the style chosen
    for the meeting changed since (that takes a new draft)."""
    current = {k: summary.get(k) for k in ("subtitle", "topic_short", "meta", "sections")}
    request = "\n".join([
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
    m = jobs.load(mid)
    style = style_of(m["details"], summary)

    def full() -> str:
        return "\n".join([_rules_block(style, lesson_client(m)), "", "# החומר",
                          _meeting_context(m, best_transcript(mid), _frames(mid), style), "", request,
                          "מבנה ה-JSON:", schema_for(style)])
    return _with_session(session, lambda: request, full, jobs.folder(mid),
                         check=_summary_problem, tools=["Read"], on_event=on_event, no_mcp=True)


RECORD_SCHEMA = """{
  "purpose": "<1-3 sentences: why this conversation took place and what came before it>",
  "participants": [["<name>", "<organization>", "<role in the conversation, only if it was clear; otherwise empty>"]],
  "overview": ["<5-10 sentences or bullets: the whole conversation in short, in order>"],
  "topics": [
    { "title": "<what this part was about>", "time": "MM:SS-MM:SS", "points": [
      {"who": "<first name, or empty when it is not known or not one person>", "text": "<what was said, in full: the claim, the reason, the example, the numbers>"} ],
      "outcome": "<where this part ended, or empty>" } ],
  "decisions": ["<every decision, with who decided and on what condition>"],
  "open": ["<every question or disagreement that stayed open, and when or where it is to be closed>"],
  "tasks": [["<every task, also an internal one or one mentioned in passing>", "<owner>", "<date or timing as it was said, or: לא נאמר>"]],
  "facts": [["<number, date, name, system, document, path, link, amount>", "<what it is and in what context it was said>"]],
  "quotes": [{"who": "<first name>", "text": "<a sentence worth keeping word for word>", "at": "MM:SS"}],
  "unclear": ["<what could not be understood or verified, with the time>"],
  "offtopic": ["<short: side subjects and small talk, one line each>"]
}"""


def _record_problem(out: dict) -> str | None:
    t = out.get("topics")
    if not isinstance(t, list) or not t or not all(isinstance(x, dict) and isinstance(x.get("points"), list) for x in t):
        return "חסרים בה נושאים (topics), או שלנושא אין points"
    return None


def record(mid: str, on_event: Callable[[str], None] | None = None) -> dict:
    """The full record of the conversation: everything that was said, for us, next to the short summary that is sent.
    A session of its own, so the summary can be corrected in its session at the same time."""
    m = jobs.load(mid)
    d = m["details"]
    segments = best_transcript(mid)
    frames = _frames(mid)
    summary = jobs.read_json(mid, "summary.json", {})
    prompt = "\n".join([
        "הסיכום של הפגישה אושר. עכשיו כתוב **תיעוד מלא** שלה, מסמך פנימי לשמירה שלא נשלח לאף אחד. "
        "הסיכום קצר ומשמיט הרבה, והתיעוד הזה הוא המקור: מי שיחזור אליו בעוד חצי שנה צריך למצוא בו כל מה שנאמר, בלי להקשיב להקלטה "
        "(ההקלטה תימחק).",
        "",
        "## איך לכתוב",
        "- **שלמות לפני קיצור.** כל עניין שעלה, כל טענה, נימוק, דוגמה, מספר, תאריך, שם, מערכת, מסמך והסתייגות. גם מה שלא נכנס לסיכום, "
        "גם מה שנדחה וגם מה שנאמר בדרך אגב. אין מגבלת אורך: שיחה של חצי שעה היא בערך 3 עד 6 עמודים, שעה בערך 6 עד 12.",
        "- **לפי סדר השיחה.** topics מכסים את כל ההקלטה ברצף, נושא לכל 2 עד 6 דקות, עם טווח הזמנים (MM:SS-MM:SS, או H:MM:SS אחרי שעה). "
        "בלי תמלול עם זמנים, time ריק.",
        "- **מי אמר מה.** בכל נקודה who הוא מי שאמר, כשידוע. נקודה היא רעיון אחד שלם, משפט עד ארבעה. לא רשימת מילות מפתח. "
        "text לא פותח בשם הדובר (הוא כבר ב-who ומודפס לפניו).",
        "- **בדיוק כמו שנאמר.** מונחים, שמות ומספרים בלי עיגול ובלי פרשנות שלך. מה שלא בטוח, לסמן בתוך הטקסט \"(לא ברור)\" וגם ב-unclear.",
        "- נושאים שהמשתמש הוציא מהסיכום ושיחות חולין: רק שורה לכל אחד ב-offtopic, בלי פרטים אישיים.",
        "- עברית פשוטה וברורה, משפטים שלמים. בלי פסיק לפני ו' החיבור. בלי מקף ארוך.",
        "",
        "## פרטי הפגישה",
        f"- שם: {d.get('subject') or 'לא ידוע'}, תאריך: {d.get('date')}, "
        + ("פנימית של Surpass" if d.get("meeting_type") == "internal" else f"לקוח: {d.get('client') or 'לא ידוע'}"),
        f"- השתתפו: {', '.join(d.get('attended') or []) or ', '.join(d.get('invitees') or []) or 'לא ידוע'}",
        f"- המשתמש (מ-Surpass): {settings()['user_name']}",
        "",
        "## ההערות של המשתמש מהפגישה",
        m.get("notes", "").strip() or "(אין)",
        "",
        "## הסיכום שאושר (לשמור על אותם שמות ומונחים, והתיקונים שבו גוברים על התמלול)",
        json.dumps({k: summary.get(k) for k in ("subtitle", "meta", "sections")}, ensure_ascii=False),
        "",
        ("## התמלול המלא\n" + transcript_text(segments)) if segments
        else "## תמלול\nאין תמלול. כתוב את התיעוד מההערות ומהסיכום בלבד, בלי להוסיף דברים שלא כתובים בהם.",
        "",
        (f"בתיקייה frames יש תמונות מהווידאו (f_HH-MM-SS.jpg). אם משהו שהוצג במסך חסר לך, אפשר לקרוא כמה מהן. "
         "לא חובה." if frames else ""),
        "החזר אך ורק אובייקט JSON אחד במבנה הזה (רשימה שאין לה תוכן נשארת ריקה):",
        RECORD_SCHEMA,
    ])
    return ask(prompt, jobs.folder(mid), check=_record_problem, tools=["Read"] if frames else [],
               on_event=on_event, no_mcp=True)


def learn(mid: str, draft_spec: dict, final_spec: dict) -> list[str]:
    """Compare Claude's first draft with what the user approved and save general lessons."""
    pick = lambda s: {k: s.get(k) for k in ("subtitle", "meta", "sections")}  # noqa: E731
    if pick(draft_spec) == pick(final_spec):
        return []
    m = jobs.load(mid)
    style = style_of(m["details"], final_spec)
    client = lesson_client(m) if style in ("formal", "natural") else ""
    prompt = "\n".join([
        "השווה בין הטיוטה שכתבת לסיכום פגישה "
        + {"technical": "טכני לצוות", "natural": "טבעי (מהלך השיחה)", "brief": "תמציתי לפי אור"}.get(style, "ללקוח")
        + " לבין הגרסה שהמשתמש אישר אחרי שתיקן אותה.",
        "חלץ לקחים כלליים לסיכומים הבאים: סגנון, ניסוח, מה הוא מוחק, מה הוא מוסיף, מבנה, שמות. "
        "לא עובדות של הפגישה הזו ולא לקחים שכבר מופיעים ברשימה הקיימת או בכללים. "
        "כל לקח במשפט אחד בעברית, פעולי (\"לכתוב...\", \"לא לכתוב...\"). אם אין לקח כללי, החזר רשימה ריקה.",
        "",
        "## לקחים קיימים", _lessons(style, client or None) or "(אין)",
        "", "## הטיוטה שלך", json.dumps(pick(draft_spec), ensure_ascii=False, indent=1),
        "", "## מה שהמשתמש אישר", json.dumps(pick(final_spec), ensure_ascii=False, indent=1),
        "", 'החזר רק JSON: {"lessons": ["...", "..."]} עם 0 עד 5 לקחים.',
    ])
    out = ask(prompt, jobs.folder(mid), no_mcp=True)
    lessons = [x.strip() for x in out.get("lessons") or [] if isinstance(x, str) and x.strip()]
    if lessons:
        with lessons_file(style).open("a", encoding="utf-8") as f:
            tag = f" [לקוח: {client}]" if client else ""
            f.write(f"\n## {datetime.now():%d.%m.%Y} ({m['details'].get('subject') or mid}){tag}\n")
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
        f"({s['reviewer_email']}), שמבקשת לעבור על סיכום הפגישה"
        + (" (פגישה פנימית של Surpass, הסיכום לא נשלח ללקוח)." if d.get("meeting_type") == "internal" else " לפני שליחה ללקוח."),
        f"הפגישה: {d.get('subject')}"
        + (f" עם {d.get('client')}" if d.get("client") and d.get("meeting_type") != "internal" else "")
        + f", בתאריך {d.get('date')}. "
        f"משתתפים: {', '.join(d.get('attended') or d.get('invitees') or [])}.",
        f"הקובץ לצירוף: {Path(docx_path).name} (הכלי לא מצרף קבצים, המשתמש יצרף ידנית). "
        "שולחים PDF, לא את קובץ ה-Word.",
        f"הסגנון של {s['user_name']}, לפי הסקיל natural-email:",
        voice,
        "דוגמה מהסקיל של הסיכומים: \"היי אור, מצרף את הסיכום של הפגישה היום עם ... תוכל לעבור עליו לפני שאני שולח להם? "
        "אני מתכנן לשלוח ל... ו... בעותק. תודה! עמית\"",
        "אחרי שיצרת את הטיוטה, החזר רק JSON: {\"subject\": \"...\", \"body\": \"...\"}",
    ])
    text, _ = run(prompt, jobs.folder(mid), tools=[M365 + "outlook_create_draft"], on_event=on_event, retry=False)
    try:
        return parse_json(text).get("body", "")
    except ClaudeError:  # the draft is already in Outlook; asking again would create a second one
        return text.strip()


def window_for(m: dict) -> tuple[datetime, datetime] | None:
    if not m.get("recorded_start"):
        return None
    start = datetime.fromisoformat(m["recorded_start"])
    return start, start + timedelta(seconds=m.get("duration") or 1800)
