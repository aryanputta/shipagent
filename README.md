# shipagent

An agent that turns verifiable engineering work into build-in-public posts, then learns which post formats people engage with.

It only posts about things a reader can click and check: pull requests merged into other people's repositories, releases, and new public repos. It never invents results.

## How it works

Every day (GitHub Actions cron):

1. **Learn:** fetch public metrics for earlier posts from the X API. Update a Thompson-sampling bandit over post formats. Reward = (likes + 2·reposts + 10·replies) / impressions, since X's published ranking weights a reply about 10× a like.
2. **Collect:** query the GitHub REST API for merged external PRs, releases and new repos from the last 14 days.
3. **Choose:** pick the highest-signal unposted event (release > merged PR > new repo), then sample a format from the bandit.
4. **Draft:** render the event in that format, within 280 characters.
5. **Publish:** post through the X API v2 when keys are configured; otherwise write the draft to the job summary. The state (posted events, formats, metrics, bandit counts) is committed to `state/state.json`.

Formats: `shipped`, `lesson`, `question`, `why_it_matters` (`shipagent/formats.py`).

## Run it

```bash
pip install .
shipagent run --user <github-username>             # dry run: prints the draft
shipagent run --user <github-username> --publish   # posts (needs X keys)
shipagent report                                   # engagement estimate per format
```

Set `GITHUB_TOKEN` to avoid GitHub's unauthenticated rate limit.

## Publishing to X

Create an app in the X Developer Console with read and write permissions. Add these repository secrets: `X_API_KEY`, `X_API_SECRET`, `X_ACCESS_TOKEN`, `X_ACCESS_TOKEN_SECRET`.

X bills per request: about $0.015 per post, and $0.20 per post containing a URL (Nov 2026 pricing). One text-only post a day costs about $0.45 a month. `--link-reply` puts the source link in a reply instead of the main post.

## Tests

```bash
pip install ".[test]" && pytest -q
```
