"""Names and terms whisper keeps getting wrong (e.g. it hears "קריא אישו" for Creatio).
Claude adds to it after each transcript review; it feeds whisper's hotwords and the next reviews."""
from __future__ import annotations

import json
import re

from .config import GLOSSARY


def load() -> dict[str, list[str]]:
    """{correct spelling: [ways whisper wrote it]}"""
    try:
        return json.loads(GLOSSARY.read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def save(g: dict[str, list[str]]) -> None:
    GLOSSARY.write_text(json.dumps(g, ensure_ascii=False, indent=1), "utf-8")


def add(terms: list[dict]) -> int:
    g = load()
    added = 0
    for t in terms or []:
        right = re.sub(r"\s*\(.*?\)\s*", " ", t.get("correct") or "").strip()  # spelling only, no explanations
        if not right:
            continue
        variants = g.setdefault(right, [])
        for heard in re.split(r"\s*/\s*", t.get("heard") or ""):
            heard = heard.strip()
            if heard and heard != right and heard not in variants:
                variants.append(heard)
                added += 1
    save(g)
    return added


def as_text() -> str:
    return "\n".join(f"- {right}" + (f" (התמלול כותב: {', '.join(v)})" if v else "") for right, v in load().items())


def from_lines(text: str) -> dict[str, list[str]]:
    """Parse the editable form 'correct = heard1, heard2' (one per line)."""
    g = {}
    for line in text.splitlines():
        right, _, heard = line.partition("=")
        if right.strip():
            g[right.strip()] = [h.strip() for h in heard.split(",") if h.strip()]
    return g


def to_lines() -> str:
    return "\n".join(f"{right} = {', '.join(v)}" if v else right for right, v in load().items())
