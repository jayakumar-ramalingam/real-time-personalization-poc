import json
import logging
from threading import Lock
from typing import Any

from confluent_kafka import Producer

from app.config import settings

log = logging.getLogger(__name__)
_producer: Producer | None = None
_lock = Lock()


def producer() -> Producer:
    global _producer
    with _lock:
        if _producer is None:
            _producer = Producer({
                "bootstrap.servers": settings.kafka_bootstrap_servers,
                "client.id": "personalization-api",
                "enable.idempotence": True,
                "acks": "all",
            })
        return _producer


def publish(topic: str, key: str, payload: dict[str, Any]) -> None:
    client = producer()
    client.produce(
        topic,
        key=key.encode(),
        value=json.dumps(payload, default=str).encode(),
        on_delivery=lambda error, message: log.error("delivery failed: %s", error) if error else None,
    )
    client.poll(0)
