# Real-Time Personalization PoC

A runnable proof of concept based on *Scalable Event-Driven Architecture for Machine Learning-Based Real-Time Personalization and Recommendation Systems* by Jayakumar Ramalingam.

The project demonstrates the paper's core claim: user interactions can be captured as immutable events, processed asynchronously, and converted into fresh recommendations without coupling the web request to feature engineering or model scoring.

## Architecture

```mermaid
flowchart LR
  Client[Web / mobile client] -->|POST interaction| API[FastAPI ingestion API]
  API -->|user.interactions| Kafka[Redpanda / Kafka log]
  Kafka --> Processor[Stateful stream processor]
  Processor -->|update profile| Redis[(Redis)]
  Processor -->|recommendation.generated| Kafka
  Client -->|GET recommendations| API
  API --> Redis
  Processor -->|invalid event| DLQ[user.interactions.dlq]
```

Redpanda is used as a lightweight Kafka-compatible broker for local development. The processor implements sliding-window behavioral features, exponential time decay, action weighting, low-latency scoring, consumer-group scaling, and event replay. These are the important behaviors described by the paper; production deployments can replace the processor with Apache Flink without changing the event contract.

## Quick start

Requirements: Docker with Compose.

```bash
docker compose up --build -d
curl http://localhost:8000/health
docker compose run --rm generator --events 369 --rate 50
curl http://localhost:8000/v1/recommendations/user-001
```

API documentation is available at <http://localhost:8000/docs>. Redpanda Console is available at <http://localhost:8080>.

Stop the stack with:

```bash
docker compose down -v
```

## Try one interaction

```bash
curl -X POST http://localhost:8000/v1/interactions \
  -H 'content-type: application/json' \
  -d '{"user_id":"user-001","session_id":"session-001","action":"view","product_id":"lamp-01","category":"home-decor","dwell_time_ms":4200}'
```

Then retrieve the asynchronously updated profile:

```bash
curl http://localhost:8000/v1/recommendations/user-001
```

## Measure the PoC

The generator reports accepted events, elapsed time, and HTTP latency. Processor logs include end-to-end event latency and inference time.

```bash
docker compose run --rm generator --events 369 --rate 100
docker compose logs processor
```

Scale consumers to demonstrate Kafka partition-based horizontal scaling:

```bash
docker compose up -d --scale processor=3
docker compose run --rm generator --events 3000 --rate 250
```

The paper's reported sub-50 ms latency is an experimental reference, not a guaranteed result. Docker host load, broker startup, batching, and machine resources affect local measurements.

## Event contract

Interaction events contain `event_id`, `occurred_at`, user/session identifiers, an action (`view`, `add_to_cart`, or `purchase`), product/category, and dwell time. The API adds missing IDs and timestamps. Events with invalid contracts are rejected at the API; processor failures are published to the dead-letter topic.

## Repository layout

```text
app/             API, processor, model, schemas, and storage
scripts/         Synthetic 369-event-compatible load generator
tests/           Unit tests for scoring and validation
docs/            Paper-to-implementation mapping and design notes
docker-compose.yml
```

## Local development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
pytest
```

Services expect `KAFKA_BOOTSTRAP_SERVERS` and `REDIS_URL`; the Compose file supplies both.

## Scope and next steps

This PoC intentionally focuses on architectural validation. A production version should add schema-registry compatibility enforcement, Flink checkpoints and event-time watermarks, a trained ranking model and model registry, authentication, OpenTelemetry metrics, Kubernetes autoscaling, and offline/online evaluation against a real dataset.
