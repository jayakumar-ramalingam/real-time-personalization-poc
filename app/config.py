from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    kafka_bootstrap_servers: str = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:19092")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    interactions_topic: str = os.getenv("INTERACTIONS_TOPIC", "user.interactions")
    recommendations_topic: str = os.getenv("RECOMMENDATIONS_TOPIC", "recommendation.generated")
    dlq_topic: str = os.getenv("DLQ_TOPIC", "user.interactions.dlq")
    consumer_group: str = os.getenv("CONSUMER_GROUP", "personalization-processors")
    profile_window_size: int = int(os.getenv("PROFILE_WINDOW_SIZE", "50"))
    feature_decay_lambda: float = float(os.getenv("FEATURE_DECAY_LAMBDA", "0.0001"))


settings = Settings()
