"""shipagent: daily loop of learn -> collect -> choose -> draft -> (post).

    python -m shipagent.cli run --user aryanputta            # dry run, prints the draft
    python -m shipagent.cli run --user aryanputta --publish  # posts if X keys are set
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

from . import state as st
from . import xclient
from .events import Event, collect
from .formats import render

KIND_PRIORITY = {"release": 0, "merged_pr": 1, "new_repo": 2}


def learn(state: dict) -> int:
    pending = [p for p in state["posts"] if p.get("tweet_id") and not p.get("scored")]
    if not pending or not xclient.configured():
        return 0
    fb = st.bandit(state)
    found = xclient.metrics([p["tweet_id"] for p in pending])
    for p in pending:
        m = found.get(p["tweet_id"])
        if m and (m.get("impression_count") or 0) > 0:
            fb.update(p["format"], m)
            p["metrics"], p["scored"] = m, True
    st.store_bandit(state, fb)
    return sum(1 for p in pending if p.get("scored"))


def pick_event(events: list[Event], done: set[str]) -> Event | None:
    fresh = [e for e in events if e.id not in done]
    fresh.sort(key=lambda e: (KIND_PRIORITY.get(e.kind, 9), -e.stars, e.date), reverse=False)
    return fresh[0] if fresh else None


def run(args: argparse.Namespace) -> int:
    path = Path(args.state)
    state = st.load(path)
    scored = learn(state)
    event = pick_event(collect(args.user, args.days), st.posted_ids(state))
    if event is None:
        print("nothing new to post")
        st.save(path, state)
        return 0
    fmt = st.bandit(state).choose(random.Random(args.seed))
    text = render(fmt, event)
    record = {"event_id": event.id, "format": fmt, "text": text, "url": event.url, "date": event.date}
    if args.publish:
        if not xclient.configured():
            print("X keys not set; refusing to publish", file=sys.stderr)
            return 2
        record["tweet_id"] = xclient.post(text)
        if args.link_reply:
            xclient.post(event.url, reply_to=record["tweet_id"])
    state["posts"].append(record)
    st.save(path, state)
    print(json.dumps({"scored_posts": scored, **record}, indent=2))
    return 0


def report(args: argparse.Namespace) -> int:
    state = st.load(Path(args.state))
    fb = st.bandit(state)
    for f in sorted(fb.formats, key=fb.mean, reverse=True):
        n = sum(1 for p in state["posts"] if p["format"] == f and p.get("scored"))
        print(f"{f:<14} engagement≈{fb.mean(f):.4f}  scored_posts={n}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="shipagent")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--user", required=True)
    r.add_argument("--days", type=int, default=14)
    r.add_argument("--state", default="state/state.json")
    r.add_argument("--publish", action="store_true")
    r.add_argument("--link-reply", action="store_true", help="post the source link as a reply")
    r.add_argument("--seed", type=int)
    r.set_defaults(fn=run)
    rep = sub.add_parser("report")
    rep.add_argument("--state", default="state/state.json")
    rep.set_defaults(fn=report)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
