"""Read a summary that someone corrected in Word (tracked changes and comments) as plain text Claude can act on."""
from __future__ import annotations

import io
import re
import zipfile
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class ReviewError(ValueError):
    pass


def _comments(z: zipfile.ZipFile) -> dict[str, tuple[str, str]]:
    try:
        root = ET.fromstring(z.read("word/comments.xml"))
    except KeyError:
        return {}
    out = {}
    for c in root.iter(W + "comment"):
        text = " ".join("".join(t.text or "" for t in p.iter(W + "t")) for p in c.iter(W + "p")).strip()
        out[c.get(W + "id")] = (c.get(W + "author") or "", text)
    return out


def read(data: bytes) -> dict:
    """The document as lines, with {+inserted+}, {-deleted-} and [[comment by X: ...]] marked in place."""
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        root = ET.fromstring(z.read("word/document.xml"))
    except (zipfile.BadZipFile, KeyError, ET.ParseError):
        raise ReviewError("זה לא נראה כמו קובץ Word תקין (docx).")
    comments = _comments(z)
    authors: dict[str, int] = {}
    lines: list[str] = []

    def walk(el, state: str, buf: list[str]):
        tag = el.tag
        if tag in (W + "ins", W + "moveTo"):
            authors[el.get(W + "author") or "?"] = authors.get(el.get(W + "author") or "?", 0) + 1
            sub: list[str] = []
            for ch in el:
                walk(ch, "ins", sub)
            if "".join(sub).strip():
                buf.append("{+" + "".join(sub) + "+}")
            return
        if tag in (W + "del", W + "moveFrom"):
            authors[el.get(W + "author") or "?"] = authors.get(el.get(W + "author") or "?", 0) + 1
            sub = []
            for ch in el:
                walk(ch, "del", sub)
            if "".join(sub).strip():
                buf.append("{-" + "".join(sub) + "-}")
            return
        if tag in (W + "t", W + "delText"):
            buf.append(el.text or "")
        elif tag == W + "tab":
            buf.append(" ")
        elif tag == W + "commentRangeStart":
            buf.append("⟦")
        elif tag == W + "commentRangeEnd":
            who, text = comments.get(el.get(W + "id"), ("", ""))
            buf.append(f"⟧[[הערה של {who}: {text}]]" if text else "⟧")
        for ch in el:
            walk(ch, state, buf)

    body = root.find(W + "body")
    for p in body.iter(W + "p"):
        buf: list[str] = []
        for ch in p:
            if ch.tag != W + "pPr":
                walk(ch, "", buf)
        line = re.sub(r"\s+", " ", "".join(buf)).strip()
        if line and line not in ("⟦⟧",):
            lines.append(line)
    changed = sum(authors.values())
    if not changed and not comments:
        raise ReviewError("אין בקובץ שינויים במעקב או הערות. אם תיקנו בלי מעקב שינויים, אפשר להעתיק לכאן את השורות שהשתנו.")
    return {"text": "\n".join(lines), "authors": sorted(authors), "changes": changed, "comments": len(comments),
            "comment_authors": sorted({a for a, _ in comments.values()})}


def instruction(review: dict, filename: str) -> str:
    who = ", ".join(sorted(set(review["authors"]) | set(review["comment_authors"]))) or "מישהו"
    return "\n".join([
        f"{who} עבר על הסיכום ב-Word ושלח גרסה מתוקנת ({filename}). זה המסמך שלו, שורה לכל פסקה:",
        "{+...+} זה טקסט שהוא הוסיף, {-...-} טקסט שהוא מחק, ⟦...⟧[[הערה של X: ...]] הערה שלו על הטקסט שבסוגריים.",
        "",
        review["text"],
        "",
        "מה לעשות:",
        "1. לקבל את כל השינויים וההערות שלו ולעדכן לפיהם את הסיכום (ה-JSON שלמטה). הכוונה שלו גוברת על הניסוח הקיים. "
        "לפעמים משנים גם בלי מעקב שינויים: השווה את המסמך שלו לסיכום הנוכחי, וגם הבדל בלי סימון (מילה שנוספה, שורה שחסרה אצלו) "
        "הוא תיקון שלו. קבל גם אותו, וציין אותו ב-reply.",
        "2. לשמור על המבנה של הסיכום: סעיפים ממוספרים, בולטים, אחריות. אם הוא הוסיף סעיף או שורה, להכניס אותם במקום המתאים, "
        "ולתקן שגיאות כתיב קטנות בטקסט שהוסיף בלי לשנות את התוכן.",
        "3. איפה שהוא השאיר משהו להשלמה (למשל \"......\", \"להשלים\", \"???\"), להשלים מהתמלול ומההערות של הפגישה. "
        "אם המידע לא נמצא שם, לכתוב את הגרסה הכי מבוססת שיש ולשאול על זה ב-questions.",
        "4. הערה שלו שהיא בקשה (\"תומר הוא מפורמולה\") מבצעים. הערה שהיא שאלה ואין לה תשובה בחומר, שואלים ב-questions.",
        "5. ב-reply לפרט בקצרה מה שינית לפי ההערות שלו, ומה השלמת ומאיפה.",
    ])
