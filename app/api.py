from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Response, status
from redis import Redis

from app.broker import publish, producer
from app.config import settings
from app.schemas import InteractionEvent, InteractionIn, Recommendation
from app.store import get_recommendation, redis_client

redis: Redis


@asynccontextmanager
async def lifespan(_: FastAPI):
    global redis
    redis = redis_client()
    yield
    producer().flush(5)
    redis.close()


app = FastAPI(
    title="Real-Time Personalization PoC",
    version="0.1.0",
    description="Event ingestion and recommendation serving API based on the accompanying paper.",
    lifespan=lifespan,
)


@app.get("/health")
def health(response: Response) -> dict:
    try:
        redis.ping()
        return {"status": "ok", "time": datetime.now(timezone.utc)}
    except Exception as error:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "degraded", "detail": str(error)}


@app.post("/v1/interactions", status_code=status.HTTP_202_ACCEPTED)
def ingest(interaction: InteractionIn) -> dict:
    event = InteractionEvent(**interaction.model_dump())
    try:
        publish(settings.interactions_topic, event.user_id, event.model_dump(mode="json"))
    except Exception as error:
        raise HTTPException(status_code=503, detail="event broker unavailable") from error
    return {"status": "accepted", "event_id": event.event_id}


@app.get("/v1/recommendations/{user_id}", response_model=Recommendation)
def recommendations(user_id: str) -> dict:
    value = get_recommendation(redis, user_id)
    if value is None:
        raise HTTPException(status_code=404, detail="no recommendation available yet")
    return value
