from collections import defaultdict
from datetime import datetime, timezone
from math import exp, log1p
from time import perf_counter

from app.schemas import InteractionEvent, Recommendation

ACTION_WEIGHT = {"view": 1.0, "add_to_cart": 3.0, "purchase": 6.0}


class Recommender:
    """Small deterministic ranker demonstrating online feature scoring."""

    def __init__(self, decay_lambda: float = 0.0001):
        self.decay_lambda = decay_lambda

    def score(self, user_id: str, events: list[InteractionEvent]) -> Recommendation:
        started = perf_counter()
        now = datetime.now(timezone.utc)
        scores: dict[str, float] = defaultdict(float)

        for event in events:
            age_seconds = max(0.0, (now - event.occurred_at).total_seconds())
            recency = exp(-self.decay_lambda * age_seconds)
            dwell_signal = 1.0 + min(log1p(event.dwell_time_ms / 1000), 3.0) / 3.0
            scores[event.category] += ACTION_WEIGHT[event.action.value] * recency * dwell_signal

        normalized = self._normalize(scores)
        last = events[-1]
        inference_ms = (perf_counter() - started) * 1000
        event_latency_ms = max(0.0, (now - last.occurred_at).total_seconds() * 1000)
        categories = sorted(normalized, key=normalized.get, reverse=True)[:5]
        return Recommendation(
            user_id=user_id,
            categories=categories,
            scores={category: round(normalized[category], 6) for category in categories},
            generated_at=now,
            source_event_id=last.event_id,
            inference_time_ms=round(inference_ms, 3),
            event_latency_ms=round(event_latency_ms, 3),
        )

    @staticmethod
    def _normalize(scores: dict[str, float]) -> dict[str, float]:
        total = sum(scores.values())
        return {key: value / total for key, value in scores.items()} if total else {}
