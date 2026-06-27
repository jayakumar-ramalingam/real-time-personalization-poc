import json
import logging
import signal
from collections import defaultdict, deque

from confluent_kafka import Consumer, KafkaError

from app.broker import publish
from app.config import settings
from app.model import Recommender
from app.schemas import InteractionEvent
from app.store import redis_client, save_recommendation

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("processor")
running = True


def stop(*_: object) -> None:
    global running
    running = False


def main() -> None:
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    consumer = Consumer({
        "bootstrap.servers": settings.kafka_bootstrap_servers,
        "group.id": settings.consumer_group,
        "auto.offset.reset": "earliest",
        "enable.auto.commit": False,
        "partition.assignment.strategy": "cooperative-sticky",
    })
    consumer.subscribe([settings.interactions_topic])
    store = redis_client()
    model = Recommender(settings.feature_decay_lambda)
    windows: dict[str, deque[InteractionEvent]] = defaultdict(
        lambda: deque(maxlen=settings.profile_window_size)
    )
    log.info("processor started group=%s", settings.consumer_group)

    try:
        while running:
            message = consumer.poll(1.0)
            if message is None:
                continue
            if message.error():
                if message.error().code() != KafkaError._PARTITION_EOF:
                    log.error("consumer error: %s", message.error())
                continue
            try:
                event = InteractionEvent.model_validate_json(message.value())
                windows[event.user_id].append(event)
                recommendation = model.score(event.user_id, list(windows[event.user_id]))
                payload = recommendation.model_dump(mode="json")
                save_recommendation(store, event.user_id, payload)
                publish(settings.recommendations_topic, event.user_id, payload)
                consumer.commit(message=message, asynchronous=False)
                log.info(
                    "processed event=%s user=%s latency_ms=%.3f inference_ms=%.3f",
                    event.event_id, event.user_id,
                    recommendation.event_latency_ms, recommendation.inference_time_ms,
                )
            except Exception as error:
                log.exception("failed to process event")
                publish(settings.dlq_topic, message.key().decode() if message.key() else "unknown", {
                    "error": str(error),
                    "source_topic": message.topic(),
                    "source_partition": message.partition(),
                    "source_offset": message.offset(),
                    "payload": message.value().decode(errors="replace"),
                })
                consumer.commit(message=message, asynchronous=False)
    finally:
        consumer.close()
        store.close()


if __name__ == "__main__":
    main()
