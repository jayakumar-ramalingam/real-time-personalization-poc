# Paper-to-PoC mapping

| Paper concept | PoC implementation | Validation path |
|---|---|---|
| Discrete, timestamped user events | Pydantic `InteractionEvent` contract | POST `/v1/interactions` |
| Distributed durable log | Redpanda using the Kafka protocol | Redpanda Console topics view |
| Partitioning by user identity | Kafka message key is `user_id` | Add processor replicas and inspect partitions |
| Sliding-window feature engineering | Per-user bounded event deque | `PROFILE_WINDOW_SIZE` setting |
| Exponential temporal weighting | `exp(-lambda * age)` in the ranker | Unit test for recent versus old signals |
| Lightweight, low-latency inference | Deterministic online category ranker | Processor inference timing logs |
| High-write, low-latency profile store | Redis recommendation cache | GET `/v1/recommendations/{user_id}` |
| Horizontal scaling | Shared Kafka consumer group | `docker compose up --scale processor=3` |
| Replay and fault recovery | Durable topic plus manually committed offsets | Restart processor or use a new consumer group |
| Backpressure/burst absorption | Broker decouples ingestion from processing | Run generator above steady processing rate |
| Failure isolation | Dead-letter topic with source coordinates | Publish malformed data and inspect DLQ |
| 369 synthetic interactions | Generator default is 369 events | Run generator with no arguments |
| Trials from 10 to 100 events/s | Configurable `--rate` load | Execute rates 10, 25, 50, 75, and 100 |

## Deliberate substitutions

The paper names Apache Kafka and Apache Flink. This PoC uses Kafka-compatible Redpanda to reduce local resource use and a Python stateful consumer to keep the demonstration understandable and runnable on a laptop. The boundaries and event contracts allow Kafka and Flink to replace them later.

The ranker is a transparent online scoring model, not a claim to reproduce the paper's reported prediction accuracy. The PDF does not provide its dataset, trained model artifact, hyperparameters, or complete experimental code. Reproducing its accuracy or latency figures would therefore require additional source material and controlled infrastructure.

## Suggested production evolution

1. Register Avro or Protobuf schemas and enforce compatibility.
2. Replace in-memory windows with Flink keyed state, event-time watermarks, and checkpoints.
3. Train and version a ranking model from labeled impression/click/purchase data.
4. Add an item catalog and candidate-generation stage before ranking.
5. Export latency, lag, throughput, match-rate, and resource metrics to Prometheus.
6. Add Kubernetes autoscaling driven by Kafka consumer lag.
7. Run A/B tests against a batch-personalization baseline.
