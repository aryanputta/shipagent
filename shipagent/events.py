"""Collect recent, verifiable work from the GitHub REST API."""

from __future__ import annotations

import datetime as dt
import os
from dataclasses import asdict, dataclass

import requests

API = "https://api.github.com"


@dataclass(frozen=True)
class Event:
    kind: str  # "merged_pr" | "release" | "new_repo"
    id: str
    title: str
    url: str
    repo: str
    date: str
    detail: str = ""
    stars: int = 0

    def to_dict(self) -> dict:
        return asdict(self)


def _session() -> requests.Session:
    s = requests.Session()
    s.headers["Accept"] = "application/vnd.github+json"
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        s.headers["Authorization"] = f"Bearer {token}"
    return s


def _since(days: int) -> str:
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).date().isoformat()


def merged_prs(user: str, days: int, session: requests.Session | None = None) -> list[Event]:
    s = session or _session()
    q = f"author:{user} is:pr is:merged -user:{user} merged:>={_since(days)}"
    r = s.get(f"{API}/search/issues", params={"q": q, "sort": "updated", "per_page": 50}, timeout=30)
    r.raise_for_status()
    events = []
    for item in r.json().get("items", []):
        repo = item["repository_url"].removeprefix(f"{API}/repos/")
        merged = (item.get("pull_request") or {}).get("merged_at") or item.get("closed_at") or ""
        events.append(
            Event(
                kind="merged_pr",
                id=f"pr:{repo}#{item['number']}",
                title=item["title"],
                url=item["html_url"],
                repo=repo,
                date=merged[:10],
                detail=(item.get("body") or "")[:1500],
            )
        )
    return events


def own_repo_events(user: str, days: int, session: requests.Session | None = None) -> list[Event]:
    s = session or _session()
    r = s.get(f"{API}/users/{user}/repos", params={"sort": "created", "per_page": 100, "type": "owner"}, timeout=30)
    r.raise_for_status()
    since = _since(days)
    events = []
    for repo in r.json():
        if repo.get("fork") or repo.get("private"):
            continue
        if repo["created_at"][:10] >= since:
            events.append(
                Event(
                    kind="new_repo",
                    id=f"repo:{repo['full_name']}",
                    title=repo["name"],
                    url=repo["html_url"],
                    repo=repo["full_name"],
                    date=repo["created_at"][:10],
                    detail=repo.get("description") or "",
                    stars=repo.get("stargazers_count", 0),
                )
            )
        if (repo.get("pushed_at") or "")[:10] < since:
            continue
        rel = s.get(f"{API}/repos/{repo['full_name']}/releases", params={"per_page": 5}, timeout=30)
        if rel.ok:
            for release in rel.json():
                if (release.get("published_at") or "")[:10] >= since:
                    events.append(
                        Event(
                            kind="release",
                            id=f"release:{repo['full_name']}@{release['tag_name']}",
                            title=release.get("name") or release["tag_name"],
                            url=release["html_url"],
                            repo=repo["full_name"],
                            date=release["published_at"][:10],
                            detail=(release.get("body") or "")[:1500],
                            stars=repo.get("stargazers_count", 0),
                        )
                    )
    return events


def collect(user: str, days: int = 14) -> list[Event]:
    s = _session()
    events = merged_prs(user, days, s) + own_repo_events(user, days, s)
    return sorted(events, key=lambda e: e.date, reverse=True)
