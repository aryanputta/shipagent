"""Minimal X API v2 client (OAuth 1.0a user context)."""

from __future__ import annotations

import os

API = "https://api.x.com/2"
ENV = ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_TOKEN_SECRET")


def configured() -> bool:
    return all(os.environ.get(k) for k in ENV)


def _session():
    from requests_oauthlib import OAuth1Session

    return OAuth1Session(*(os.environ[k] for k in ENV))


def post(text: str, reply_to: str | None = None) -> str:
    body: dict = {"text": text}
    if reply_to:
        body["reply"] = {"in_reply_to_tweet_id": reply_to}
    r = _session().post(f"{API}/tweets", json=body, timeout=30)
    r.raise_for_status()
    return r.json()["data"]["id"]


def metrics(ids: list[str]) -> dict[str, dict]:
    if not ids:
        return {}
    r = _session().get(f"{API}/tweets", params={"ids": ",".join(ids[:100]), "tweet.fields": "public_metrics"}, timeout=30)
    r.raise_for_status()
    return {t["id"]: t.get("public_metrics", {}) for t in r.json().get("data", [])}
