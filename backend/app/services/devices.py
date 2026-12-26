"""Pretend bedside monitors. Readings are computed from the session's seed and the minute, so the same
session always shows the same figures. Some minutes are missing, as with a real lead that comes off.
No reading is called high, low, normal or abnormal anywhere."""
import random
from datetime import datetime, timezone

DEVICES = {"pulse": ("Pulse", "beats/min", 62, 96), "oxygen": ("Oxygen saturation", "%", 94, 99),
           "temperature": ("Temperature", "°C", 36.2, 37.6)}
MAX_MINUTES = 120


def readings(device: str, seed: int, started: datetime, stopped: datetime | None) -> list[dict]:
    label, unit, low, high = DEVICES[device]
    minutes = int(((stopped or datetime.now(timezone.utc)) - started).total_seconds() // 60)
    out = []
    for minute in range(max(0, minutes - MAX_MINUTES + 1), minutes + 1):
        rng = random.Random(f"{seed}:{minute}")
        value = None if rng.random() < 0.08 else round(rng.uniform(low, high), 1 if device == "temperature" else None)
        out.append({"minute": minute, "value": value})
    return out
