"""JSON state: which events were posted, with which format, and the bandit's counts."""

from __future__ import annotations

import json
from pathlib import Path

from .bandit import FormatBandit
from .formats import FORMATS


def load(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text())
    return {"posts": [], "bandit": {"alpha": {}, "beta": {}}}


def save(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2) + "\n")


def bandit(state: dict) -> FormatBandit:
    b = state["bandit"]
    return FormatBandit(list(FORMATS), dict(b.get("alpha", {})), dict(b.get("beta", {})))


def store_bandit(state: dict, fb: FormatBandit) -> None:
    state["bandit"] = {"alpha": fb.alpha, "beta": fb.beta}


def posted_ids(state: dict) -> set[str]:
    return {p["event_id"] for p in state["posts"]}
