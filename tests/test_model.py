from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.model import Recommender
from app.schemas import InteractionEvent, InteractionIn


def interaction(category: str, action: str = "view", age_seconds: int = 0) -> InteractionEvent:
    return InteractionEvent(
        user_id="u1",
        session_id="s1",
        action=action,
        product_id=f"{category}-1",
        category=category,
        dwell_time_ms=1000,
        occurred_at=datetime.now(timezone.utc) - timedelta(seconds=age_seconds),
    )


def test_purchase_signal_outweighs_view() -> None:
    result = Recommender().score("u1", [
        interaction("books", "view"),
        interaction("fitness", "purchase"),
    ])
    assert result.categories[0] == "fitness"
    assert sum(result.scores.values()) == pytest.approx(1.0, abs=1e-5)


def test_recent_signal_outweighs_old_signal() -> None:
    result = Recommender(decay_lambda=0.01).score("u1", [
        interaction("old", age_seconds=1000),
        interaction("new", age_seconds=0),
    ])
    assert result.categories[0] == "new"


def test_invalid_action_is_rejected() -> None:
    with pytest.raises(ValidationError):
        InteractionIn(
            user_id="u1", session_id="s1", action="hover",
            product_id="p1", category="books", dwell_time_ms=10,
        )
