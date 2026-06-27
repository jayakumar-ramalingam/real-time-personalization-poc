from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field


class Action(str, Enum):
    view = "view"
    add_to_cart = "add_to_cart"
    purchase = "purchase"


class InteractionIn(BaseModel):
    user_id: str = Field(min_length=1, max_length=128)
    session_id: str = Field(min_length=1, max_length=128)
    action: Action
    product_id: str = Field(min_length=1, max_length=128)
    category: str = Field(min_length=1, max_length=128)
    dwell_time_ms: int = Field(default=0, ge=0, le=3_600_000)


class InteractionEvent(InteractionIn):
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Recommendation(BaseModel):
    user_id: str
    categories: list[str]
    scores: dict[str, float]
    generated_at: datetime
    source_event_id: str
    inference_time_ms: float
    event_latency_ms: float
