"""Post formats the agent chooses between. Each renders one event into post text."""

from __future__ import annotations

import re
from collections.abc import Callable

from .events import Event

MAX_CHARS = 280


def _first_sentence(text: str) -> str:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"[#*`>\[\]]", "", text)
    for line in text.splitlines():
        line = line.strip()
        if len(line) > 30 and not line.lower().startswith(("closes", "fixes", "summary", "description")):
            return re.split(r"(?<=[.!?])\s", line)[0]
    return ""


def _project(e: Event) -> str:
    return e.repo.split("/")[-1]


def shipped(e: Event) -> str:
    if e.kind == "merged_pr":
        return f"Merged into {e.repo}: {e.title}\n\n{_first_sentence(e.detail)}"
    if e.kind == "release":
        return f"Released {_project(e)} {e.title}.\n\n{_first_sentence(e.detail)}"
    return f"New project: {e.title}. {e.detail}"


def lesson(e: Event) -> str:
    if e.kind != "merged_pr":
        return shipped(e)
    what = _first_sentence(e.detail) or e.title
    return f"Something I learned shipping a fix to {_project(e)}:\n\n{what}"


def question(e: Event) -> str:
    ask = "How would you have tested this?" if e.kind == "merged_pr" else "What would you measure next?"
    return f"{shipped(e)}\n\n{ask}"


def why_it_matters(e: Event) -> str:
    why = _first_sentence(e.detail)
    return f"{e.title} ({_project(e)})" + (f"\n\nWhy it matters: {why}" if why else "")


FORMATS: dict[str, Callable[[Event], str]] = {
    "shipped": shipped,
    "lesson": lesson,
    "question": question,
    "why_it_matters": why_it_matters,
}


def fit(text: str, limit: int = MAX_CHARS) -> str:
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rsplit(" ", 1)[0] + "…"


def render(fmt: str, event: Event) -> str:
    return fit(FORMATS[fmt](event))
