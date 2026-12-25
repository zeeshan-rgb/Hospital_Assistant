"""The simulated hospital: repeatable, saved with its assumptions, and exported as shown."""
import csv
import io

from app.schemas import TwinAssumptions
from app.services import twin

from .conftest import signed_in

QUIET = TwinAssumptions(runs=5, hours=4).model_dump()


def test_same_seed_same_result_and_more_staff_never_adds_waiting():
    first = twin.simulate(QUIET)
    assert first == twin.simulate(dict(reversed(QUIET.items())))
    assert first != twin.simulate({**QUIET, "seed": 2})
    busy = {**QUIET, "arrivals_per_hour": 30, "doctors": 2}
    crowded, helped = twin.simulate(busy), twin.simulate({**busy, "doctors": 8})
    assert crowded["bottleneck"] == "consultation"
    assert helped["stages"]["consultation"]["wait_mean"]["mean"] < crowded["stages"]["consultation"]["wait_mean"]["mean"]
    assert helped["totals"]["arrived"] == crowded["totals"]["arrived"]  # the same invented patients
    assert all(0 <= s["utilization"]["mean"] <= 1 for s in crowded["stages"].values())


def test_one_patient_at_a_time_never_waits():
    lonely = {**QUIET, "arrivals_per_hour": 1, "clerks": 20, "nurses": 20, "doctors": 30, "technicians": 20,
              "pharmacists": 20, "beds": 200}
    result = twin.simulate(lonely)
    assert all(s["wait_mean"]["mean"] == 0 for s in result["stages"].values()) and result["bottleneck"] is None


def test_an_experiment_is_saved_repeated_and_exported_as_shown(db):
    ops = signed_in("operations@demo.example.com")
    made = ops.post("/api/admin/twin", json={"name": "=One nurse", "assumptions": {**QUIET, "nurses": 1}})
    assert made.status_code == 201, made.text
    run = made.json()
    assert run["assumptions"]["nurses"] == 1 and "Simulated" in run["notice"]
    assert ops.get(f"/api/admin/twin/{run['id']}").json()["tables"] == run["tables"]
    assert ops.post(f"/api/admin/twin/{run['id']}/repeat").json()["identical"] is True

    text = ops.get(f"/api/admin/twin/{run['id']}/export.csv").text
    rows = list(csv.reader(io.StringIO(text)))
    assert rows[0] == ["'=One nurse"]
    for table in run["tables"]:
        assert all(row in rows for row in table["rows"])
    pdf = ops.get(f"/api/admin/twin/{run['id']}/export.pdf")
    assert pdf.content.startswith(b"%PDF")
    assert ops.post("/api/admin/twin", json={"name": "x", "assumptions": {"runs": 5000}}).status_code == 422
