"""Thompson-sampling bandit over post formats.

Each published post contributes a Beta update: engaged = likes + 2*reposts +
10*replies (X's published ranking weights a reply 10x a like), trials = impressions.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

REPLY_WEIGHT = 10.0
REPOST_WEIGHT = 2.0


def engagement(metrics: dict) -> tuple[float, float]:
    impressions = float(metrics.get("impression_count") or 0)
    engaged = (
        float(metrics.get("like_count") or 0)
        + REPOST_WEIGHT * float(metrics.get("retweet_count") or 0)
        + REPLY_WEIGHT * float(metrics.get("reply_count") or 0)
    )
    engaged = min(engaged, impressions)
    return engaged, impressions


@dataclass
class FormatBandit:
    formats: list[str]
    alpha: dict[str, float] = field(default_factory=dict)
    beta: dict[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for f in self.formats:
            self.alpha.setdefault(f, 1.0)
            self.beta.setdefault(f, 1.0)

    def choose(self, rng: random.Random | None = None) -> str:
        rng = rng or random.Random()
        return max(self.formats, key=lambda f: rng.betavariate(self.alpha[f], self.beta[f]))

    def update(self, fmt: str, metrics: dict) -> None:
        engaged, impressions = engagement(metrics)
        self.alpha[fmt] += engaged
        self.beta[fmt] += impressions - engaged

    def mean(self, fmt: str) -> float:
        return self.alpha[fmt] / (self.alpha[fmt] + self.beta[fmt])
