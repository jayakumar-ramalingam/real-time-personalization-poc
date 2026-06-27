import json

from redis import Redis

from app.config import settings


def redis_client() -> Redis:
    return Redis.from_url(settings.redis_url, decode_responses=True)


def save_recommendation(client: Redis, user_id: str, value: dict) -> None:
    client.set(f"recommendation:{user_id}", json.dumps(value), ex=86_400)


def get_recommendation(client: Redis, user_id: str) -> dict | None:
    value = client.get(f"recommendation:{user_id}")
    return json.loads(value) if value else None
