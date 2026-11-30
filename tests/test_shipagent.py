import random

from shipagent.bandit import FormatBandit, engagement
from shipagent.cli import pick_event
from shipagent.events import Event, merged_prs
from shipagent.formats import FORMATS, MAX_CHARS, render

PR = Event(
    kind="merged_pr",
    id="pr:NVIDIA/cuda-python#2490",
    title="cuda.core: resolve default-stream context per call instead of caching it",
    url="https://github.com/NVIDIA/cuda-python/pull/2490",
    repo="NVIDIA/cuda-python",
    date="2026-08-05",
    detail="Fixes #2485.\n\n## Problem\n\n`LEGACY_DEFAULT_STREAM` wraps a token that means whatever context is current. It cached the first context forever." * 5,
)


def test_every_format_fits_one_post():
    for fmt in FORMATS:
        text = render(fmt, PR)
        assert 0 < len(text) <= MAX_CHARS
        assert "<!--" not in text


def test_engagement_weights_replies_and_caps_at_impressions():
    assert engagement({"like_count": 1, "retweet_count": 1, "reply_count": 1, "impression_count": 100}) == (13.0, 100.0)
    assert engagement({"reply_count": 50, "impression_count": 10}) == (10.0, 10.0)


def test_bandit_learns_the_better_format():
    fb = FormatBandit(["a", "b"])
    for _ in range(20):
        fb.update("a", {"like_count": 30, "impression_count": 100})
        fb.update("b", {"like_count": 2, "impression_count": 100})
    rng = random.Random(0)
    picks = [fb.choose(rng) for _ in range(200)]
    assert picks.count("a") > 190


def test_lesson_only_claims_a_fix_for_merged_prs():
    repo = Event("new_repo", "repo:x/y", "y", "u", "x/y", "2026-11-01", detail="A benchmark.")
    assert "fix" not in render("lesson", repo)
    assert "fix" in render("lesson", PR)


def test_pick_event_skips_posted_and_prefers_releases():
    release = Event("release", "release:x/y@v1", "v1", "u", "x/y", "2026-11-01")
    assert pick_event([PR, release], set()) is release
    assert pick_event([PR, release], {release.id}) is PR
    assert pick_event([PR], {PR.id}) is None


class FakeResponse:
    ok = True

    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, payload):
        self.payload = payload
        self.params = None

    def get(self, url, params=None, timeout=None):
        self.params = params
        return FakeResponse(self.payload)


def test_merged_prs_parses_search_results_and_excludes_own_repos():
    s = FakeSession(
        {
            "items": [
                {
                    "repository_url": "https://api.github.com/repos/NVIDIA/cuda-python",
                    "number": 2490,
                    "title": PR.title,
                    "html_url": PR.url,
                    "body": "body",
                    "pull_request": {"merged_at": "2026-08-05T12:00:00Z"},
                }
            ]
        }
    )
    [e] = merged_prs("aryanputta", 30, s)
    assert e.id == PR.id and e.date == "2026-08-05" and e.repo == "NVIDIA/cuda-python"
    assert "-user:aryanputta" in s.params["q"] and "is:merged" in s.params["q"]
