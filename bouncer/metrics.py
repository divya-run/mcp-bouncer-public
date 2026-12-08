"""Metrics collector — tracks Bouncer decisions for the dashboard."""
import time
from collections import deque

# Rolling window of decisions
DECISIONS = deque(maxlen=500)


def record(decision: dict):
    """Record a decision event."""
    decision["ts"] = time.time()
    DECISIONS.append(decision)


def summary() -> dict:
    """Compute metrics summary for the dashboard."""
    if not DECISIONS:
        return {
            "total_calls": 0,
            "blocked": 0,
            "allowed": 0,
            "block_rate_pct": 0.0,
            "avg_latency_ms": 0.0,
            "blocks_by_layer": {},
        }

    total = len(DECISIONS)
    blocked = sum(1 for d in DECISIONS if not d.get("allowed"))
    allowed = total - blocked
    latencies = [d.get("latency_ms", 0) for d in DECISIONS if d.get("latency_ms")]
    avg_latency = sum(latencies) / len(latencies) if latencies else 0.0

    blocks_by_layer = {}
    for d in DECISIONS:
        if not d.get("allowed"):
            layer = d.get("blocked_by", "unknown")
            blocks_by_layer[layer] = blocks_by_layer.get(layer, 0) + 1

    return {
        "total_calls": total,
        "blocked": blocked,
        "allowed": allowed,
        "block_rate_pct": round(blocked / total * 100, 1),
        "avg_latency_ms": round(avg_latency, 2),
        "blocks_by_layer": blocks_by_layer,
    }


def recent(n: int = 50) -> list:
    """Return n most recent decisions."""
    return list(DECISIONS)[-n:]
