"""A what-if model of one outpatient session. All patients in it are invented by the random generator.

Pure and seeded: the same inputs always give the same result. It reads no patient data and is not
calibrated against any real clinic, so it compares choices; it does not predict waiting times.
"""
import heapq
import math
import random
from bisect import bisect_right
from statistics import fmean

CONSULT_VARIATION = 0.4  # standard deviation of consultation length, as a share of the mean
QUEUE_STEP = 15  # minutes between queue-length samples


def _arrivals(rng: random.Random, s: dict) -> list[float]:
    session = s["session_hours"] * 60
    times = []
    for _ in range(s["doctors"]):  # each doctor has one booked patient per slot
        for booked in range(0, session, s["slot_minutes"]):
            if rng.random() >= s["no_show_rate"]:
                times.append(max(0.0, booked + rng.gauss(0, s["arrival_spread_minutes"])))  # doors open at 0
    if s["walk_ins_per_hour"]:
        t = rng.expovariate(s["walk_ins_per_hour"] / 60)
        while t < session:
            times.append(t)
            t += rng.expovariate(s["walk_ins_per_hour"] / 60)
    return sorted(times)


def _one_session(rng: random.Random, s: dict) -> tuple[dict, list[int]]:
    session = s["session_hours"] * 60
    sigma2 = math.log(1 + CONSULT_VARIATION ** 2)
    mu = math.log(s["consult_minutes"]) - sigma2 / 2  # so that the mean length is consult_minutes
    free = [0.0] * s["doctors"]  # when each doctor is next free; one shared first-come queue
    visits = []
    busy = finish = 0.0
    for arrived in _arrivals(rng, s):
        start = max(arrived, heapq.heappop(free))
        length = rng.lognormvariate(mu, math.sqrt(sigma2))
        heapq.heappush(free, start + length)
        visits.append((arrived, start))
        busy += length
        finish = max(finish, start + length)

    waits = sorted(start - arrived for arrived, start in visits)
    waiting = longest = 0
    for _, change in sorted([(a, 1) for a, _ in visits] + [(b, -1) for _, b in visits]):
        waiting += change
        longest = max(longest, waiting)
    figures = {
        "seen": len(visits), "wait_mean": fmean(waits) if waits else 0.0,
        "wait_p90": _percentile(waits, 0.9) if waits else 0.0, "queue_max": longest,
        "utilization": busy / (s["doctors"] * max(session, finish)), "overtime": max(0.0, finish - session),
    }
    # arrivals and starts are both in ascending order (first come, first served), so counting is a bisection
    arrived_at, started_at = [a for a, _ in visits], [b for _, b in visits]
    queue = [bisect_right(arrived_at, t) - bisect_right(started_at, t) for t in range(0, session + 1, QUEUE_STEP)]
    return figures, queue


def _percentile(ordered: list[float], q: float) -> float:
    return ordered[int(q * (len(ordered) - 1) + 0.5)]


def simulate(scenario: dict, runs: int, seed: int) -> dict:
    """Repeats the session and reports the average and the 10th to 90th percentile across repeats."""
    # run number, not scenario, picks the random stream, so two scenarios meet the same kind of luck
    results = [_one_session(random.Random(f"{seed}-{run}"), scenario) for run in range(runs)]
    figures = {}
    for name in results[0][0]:
        values = sorted(r[0][name] for r in results)
        figures[name] = {"mean": round(fmean(values), 3), "low": round(_percentile(values, 0.1), 3),
                         "high": round(_percentile(values, 0.9), 3)}
    queue = [{"minute": i * QUEUE_STEP, "waiting": round(fmean(r[1][i] for r in results), 2)}
             for i in range(len(results[0][1]))]
    return {"figures": figures, "queue": queue}
