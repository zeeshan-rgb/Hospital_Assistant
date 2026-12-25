"""A what-if model of a whole synthetic hospital: a chain of first-come queues.

Pure and seeded: the same assumptions always give the same result. It reads no hospital records and is
calibrated against no real hospital, so it compares choices; it does not predict.

Each patient's arrival, service times and path are drawn before anything is queued, from a stream chosen
by the run number. Two scenarios therefore meet the same luck, and differ only by what was changed.
"""
import heapq
import math
import random
from collections import deque
from statistics import fmean

ENGINE = "twin-1"
VARIATION = 0.4  # standard deviation of a service time, as a share of its mean
# key, name, staff field, minutes field
STAGES = [("registration", "Registration", "clerks", "register_minutes"),
          ("nursing", "Nursing intake", "nurses", "intake_minutes"),
          ("consultation", "Consultation", "doctors", "consult_minutes"),
          ("laboratory", "Laboratory", "technicians", "lab_minutes"),
          ("pharmacy", "Pharmacy", "pharmacists", "pharmacy_minutes"),
          ("beds", "Beds", "beds", "bed_hours")]


def _draw(rng: random.Random, mean: float) -> float:
    sigma2 = math.log(1 + VARIATION ** 2)
    return rng.lognormvariate(math.log(mean) - sigma2 / 2, math.sqrt(sigma2))


def _patients(rng: random.Random, a: dict) -> list[dict]:
    patients, t, session = [], 0.0, a["hours"] * 60
    while True:
        t += rng.expovariate(a["arrivals_per_hour"] / 60)
        if t >= session:
            return patients
        # every number is drawn for every patient, whether used or not, to keep the streams aligned
        needs = (True, True, True, rng.random() < a["lab_share"], rng.random() < a["pharmacy_share"],
                 rng.random() < a["admit_share"])
        times = [_draw(rng, a[minutes] * (60 if key == "beds" else 1)) for key, _, _, minutes in STAGES]
        patients.append({"arrived": t, "path": [i for i, need in enumerate(needs) if need], "times": times})


def _percentile(ordered: list[float], q: float) -> float:
    return ordered[int(q * (len(ordered) - 1) + 0.5)] if ordered else 0.0


def _one_run(rng: random.Random, a: dict) -> dict:
    session = a["hours"] * 60
    patients = _patients(rng, a)
    free = [a[staff] for _, _, staff, _ in STAGES]
    queues: list[deque] = [deque() for _ in STAGES]
    waits: list[list[float]] = [[] for _ in STAGES]
    longest, busy, last = [0] * len(STAGES), [0.0] * len(STAGES), [float(session)] * len(STAGES)
    events: list[tuple] = [(p["arrived"], i, "arrive", i, 0) for i, p in enumerate(patients)]
    heapq.heapify(events)
    order = len(events)
    stays: list[float] = []  # minutes from arrival to leaving, or to reaching a bed
    finished = 0

    def push(at: float, kind: str, patient: int, step: int):
        nonlocal order
        order += 1
        heapq.heappush(events, (at, order, kind, patient, step))

    def start(at: float, patient: int, step: int, queued_at: float):
        stage = patients[patient]["path"][step]
        length = patients[patient]["times"][stage]
        free[stage] -= 1
        waits[stage].append(at - queued_at)
        if STAGES[stage][0] == "beds":  # a stay outlasts the day, so only the part inside it is counted
            busy[stage] += max(0.0, min(at + length, session) - at)
            stays.append(at - patients[patient]["arrived"])
        else:
            busy[stage] += length
            last[stage] = max(last[stage], at + length)
        push(at + length, "finish", patient, step)

    while events:
        at, _, kind, patient, step = heapq.heappop(events)
        path = patients[patient]["path"]
        stage = path[step]
        if kind == "arrive":
            if free[stage] > 0:
                start(at, patient, step, at)
            else:
                queues[stage].append((patient, step, at))
                longest[stage] = max(longest[stage], len(queues[stage]))
            continue
        free[stage] += 1
        if queues[stage]:
            waiting, waiting_step, since = queues[stage].popleft()
            start(at, waiting, waiting_step, since)
        if STAGES[stage][0] == "beds":
            continue
        if at <= session and (step + 1 == len(path) or STAGES[path[step + 1]][0] == "beds"):
            finished += 1
        if step + 1 < len(path):
            push(at, "arrive", patient, step + 1)
        else:
            stays.append(at - patients[patient]["arrived"])

    stages = {}
    for i, (key, _, staff, _) in enumerate(STAGES):
        ordered = sorted(waits[i])
        stranded = [session - since for _, _, since in queues[i]]  # still waiting for a bed at the end
        available = a[staff] * (session if key == "beds" else last[i])
        stages[key] = {"wait_mean": fmean(ordered + stranded) if ordered or stranded else 0.0,
                       "wait_p90": _percentile(sorted(ordered + stranded), 0.9), "queue_max": longest[i],
                       "utilization": busy[i] / available if available else 0.0}
    return {"stages": stages, "arrived": len(patients), "finished": finished,
            "minutes": fmean(stays) if stays else 0.0}


def _spread(values: list[float]) -> dict:
    ordered = sorted(values)
    return {"mean": round(fmean(ordered), 3), "low": round(_percentile(ordered, 0.1), 3),
            "high": round(_percentile(ordered, 0.9), 3)}


def _runs(a: dict) -> list[dict]:
    return [_one_run(random.Random(f"{a['seed']}-{run}"), a) for run in range(a["runs"])]


def _changes(a: dict):
    """One thing at a time: a member of staff (or a bed) either way, and arrivals by a fifth."""
    for _, name, staff, _ in STAGES:
        for step in (-1, 1):
            if a[staff] + step >= 1:
                yield f"{name}: {a[staff]} to {a[staff] + step}", {**a, staff: a[staff] + step}
    for factor, word in ((0.8, "fewer"), (1.2, "more")):
        yield f"Arrivals: 20% {word}", {**a, "arrivals_per_hour": a["arrivals_per_hour"] * factor}


def simulate(assumptions: dict) -> dict:
    base = _runs(assumptions)
    stages = {key: {m: _spread([r["stages"][key][m] for r in base]) for m in base[0]["stages"][key]}
              for key, *_ in STAGES}
    totals = {m: _spread([r[m] for r in base]) for m in ("arrived", "finished", "minutes")}
    queued = max((s for s in stages if s != "beds"), key=lambda s: stages[s]["wait_mean"]["mean"])
    sensitivity = []
    for label, changed in _changes(assumptions):
        minutes = fmean(r["minutes"] for r in _runs(changed))
        sensitivity.append({"change": label, "minutes": round(minutes, 3),
                            "difference": round(minutes - totals["minutes"]["mean"], 3)})
    sensitivity.sort(key=lambda row: -abs(row["difference"]))
    return {"stages": stages, "totals": totals, "sensitivity": sensitivity,
            "bottleneck": queued if stages[queued]["wait_mean"]["mean"] >= 1 else None}


LABELS = {
    "hours": "Hours open", "arrivals_per_hour": "Arrivals per hour", "clerks": "Registration clerks",
    "nurses": "Nurses", "doctors": "Doctors", "technicians": "Laboratory technicians", "pharmacists": "Pharmacists",
    "beds": "Beds", "register_minutes": "Registration minutes", "intake_minutes": "Intake minutes",
    "consult_minutes": "Consultation minutes", "lab_minutes": "Laboratory minutes",
    "pharmacy_minutes": "Pharmacy minutes", "bed_hours": "Hours in a bed", "lab_share": "Share needing a test",
    "pharmacy_share": "Share needing medicine", "admit_share": "Share admitted", "runs": "Repeats", "seed": "Seed",
}


def tables(assumptions: dict, results: dict) -> list[dict]:
    """What the screen shows. The CSV and PDF are written from these same rows."""
    def spread(v: dict, scale: float = 1.0, unit: str = "") -> str:
        return f"{v['mean'] * scale:.1f}{unit} ({v['low'] * scale:.1f} to {v['high'] * scale:.1f})"

    names = {key: name for key, name, *_ in STAGES}
    totals = results["totals"]
    return [
        {"title": "Simulated summary", "header": ["Figure", "Average (10th to 90th percentile)"], "rows": [
            ["Patients arriving", spread(totals["arrived"])],
            ["Finished before closing", spread(totals["finished"])],
            ["Minutes from arrival to leaving or reaching a bed", spread(totals["minutes"])],
            ["Longest average wait", names[results["bottleneck"]] if results["bottleneck"] else "No queue of note"]]},
        {"title": "Simulated stages",
         "header": ["Stage", "Average wait, min", "90th percentile wait, min", "Longest queue", "In use"],
         "rows": [[names[key], spread(s["wait_mean"]), spread(s["wait_p90"]), spread(s["queue_max"]),
                   spread(s["utilization"], 100, "%")] for key, s in results["stages"].items()]},
        {"title": "Sensitivity: one change at a time", "header": ["Change", "Minutes", "Difference"],
         "rows": [[x["change"], f"{x['minutes']:.1f}", f"{x['difference']:+.1f}"] for x in results["sensitivity"]]},
        {"title": "Assumptions", "header": ["Assumption", "Value"],
         "rows": [[LABELS[k], f"{v:g}"] for k, v in assumptions.items()]},
    ]
