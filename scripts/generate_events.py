import argparse
import os
import random
import statistics
import time
from uuid import uuid4

import httpx

CATEGORIES = ["electronics", "home-decor", "books", "fitness", "clothing", "beauty"]
ACTIONS = ["view"] * 7 + ["add_to_cart"] * 2 + ["purchase"]


def event(index: int) -> dict:
    category = random.choice(CATEGORIES)
    return {
        "user_id": f"user-{index % 37:03d}",
        "session_id": f"session-{index // 8:04d}",
        "action": random.choice(ACTIONS),
        "product_id": f"{category}-{random.randint(1, 50):02d}",
        "category": category,
        "dwell_time_ms": random.randint(100, 30_000),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic interaction traffic")
    parser.add_argument("--events", type=int, default=369)
    parser.add_argument("--rate", type=float, default=50, help="target events per second; 0 is unlimited")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    random.seed(args.seed)
    base_url = os.getenv("API_URL", "http://localhost:8000")
    latencies: list[float] = []
    accepted = 0
    started = time.perf_counter()

    with httpx.Client(base_url=base_url, timeout=10) as client:
        for index in range(args.events):
            tick = time.perf_counter()
            response = client.post("/v1/interactions", json=event(index), headers={"x-request-id": str(uuid4())})
            elapsed = (time.perf_counter() - tick) * 1000
            latencies.append(elapsed)
            accepted += response.status_code == 202
            if args.rate > 0:
                time.sleep(max(0, 1 / args.rate - elapsed / 1000))

    elapsed = time.perf_counter() - started
    ordered = sorted(latencies)
    p95 = ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))]
    print({
        "attempted": args.events,
        "accepted": accepted,
        "elapsed_seconds": round(elapsed, 3),
        "achieved_events_per_second": round(args.events / elapsed, 2),
        "http_latency_mean_ms": round(statistics.mean(latencies), 3),
        "http_latency_p95_ms": round(p95, 3),
    })


if __name__ == "__main__":
    main()
