from app.services.simulation import simulate

BASE = {"doctors": 2, "session_hours": 4, "slot_minutes": 15, "consult_minutes": 12, "no_show_rate": 0.1,
        "walk_ins_per_hour": 2.0, "arrival_spread_minutes": 8.0}


def mean(scenario, figure, runs=60):
    return simulate(scenario, runs, 1)["figures"][figure]["mean"]


def test_same_inputs_give_the_same_result():
    assert simulate(BASE, 20, 7) == simulate(BASE, 20, 7)
    assert simulate(BASE, 20, 7) != simulate(BASE, 20, 8)


def test_exact_case_without_randomness_in_arrivals():
    quiet = {**BASE, "doctors": 1, "no_show_rate": 0, "walk_ins_per_hour": 0, "arrival_spread_minutes": 0}
    result = simulate(quiet, 10, 1)
    assert result["figures"]["seen"] == {"mean": 16, "low": 16, "high": 16}  # 4 hours of 15 minute slots
    assert len(result["queue"]) == 17


def test_the_model_reacts_in_the_right_direction():
    assert mean({**BASE, "doctors": 3, "walk_ins_per_hour": 8.0}, "wait_mean") > 0
    crowded = {**BASE, "walk_ins_per_hour": 8.0}
    assert mean(crowded, "wait_mean") > mean(BASE, "wait_mean")
    assert mean(crowded, "overtime") > mean(BASE, "overtime")
    assert mean({**BASE, "no_show_rate": 0.5}, "seen") < mean(BASE, "seen")
    assert 0 < mean(BASE, "utilization") <= 1


def test_no_patients_is_handled():
    empty = {**BASE, "no_show_rate": 0.6, "walk_ins_per_hour": 0, "session_hours": 1, "slot_minutes": 60,
             "doctors": 1}
    assert simulate(empty, 10, 1)["figures"]["wait_mean"]["low"] == 0


def test_only_administrators_run_it_and_inputs_are_bounded(admin, patient):
    url = "/api/admin/careflow/simulate"
    body = {"scenarios": [BASE, {**BASE, "doctors": 3}], "runs": 10, "seed": 3}
    result = admin.post(url, json=body)
    assert result.status_code == 200 and len(result.json()["results"]) == 2
    assert patient.post(url, json=body).status_code == 403
    for bad in ({**body, "runs": 100000}, {**body, "scenarios": []}, {**body, "scenarios": [{**BASE, "doctors": 0}]}):
        assert admin.post(url, json=bad).status_code == 422
