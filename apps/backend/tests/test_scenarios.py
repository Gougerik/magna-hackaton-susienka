"""The 6 mandatory test scenarios (MAG-54) and the longer changeover (MAG-74) run end-to-end."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def simulate(client, scenario_id: str) -> dict:
    resp = client.post("/api/simulate", json={"scenario_id": scenario_id})
    assert resp.status_code == 200
    return resp.json()


def test_standard_plan_runs_without_stockout(client):
    body = simulate(client, "standard")
    assert body["params"]["jph"] == 55
    assert body["kpis"]["stockouts"] == 0
    assert body["kpis"]["line_stop_risks"] == 0


def test_mix_change_changes_stack_count(client):
    std = client.get("/api/supermarket").json()
    mix = client.get("/api/supermarket", params={"scenario_id": "mix_change"}).json()
    assert mix["positions"] < std["positions"]
    assert simulate(client, "mix_change")["kpis"]["stockouts"] == 0


def test_changeover_stages_all_new_material_in_time(client):
    body = simulate(client, "changeover")
    requests = {r["id"]: r for r in body["requests"]}
    big = next(w for w in body["changeovers"] if len(w["changed_families"]) == 8)
    staged = [requests[i] for i in big["request_ids"] if "-IN-" in i]
    assert staged
    assert all(r["delivered_s"] <= big["start_s"] for r in staged)
    assert big["start_s"] - big["prep_start_s"] == pytest.approx(600 + 8 * 420)
    assert body["kpis"]["stockouts"] == 0


def test_below_trigger_raises_priority_one_request(client):
    body = simulate(client, "below_trigger")
    first = next(r for r in body["requests"] if r["material"] == "G4 (2_56)")
    assert first["slack_s"] < 0
    assert first["priority"] == 1


def test_amr_delay_lengthens_lead_time_without_stockout(client):
    body = simulate(client, "amr_delay")
    assert body["params"]["amr_delay_s"] == 300
    policy = client.get("/api/materials", params={"scenario_id": "amr_delay"}).json()
    standard = client.get("/api/materials").json()
    assert policy[0]["lead_time_s"] == 720
    assert policy[0]["safety_stock"] > standard[0]["safety_stock"]
    assert body["kpis"]["stockouts"] == 0


def test_multi_critical_prioritises_several_materials(client):
    body = simulate(client, "multi_critical")
    first_t = min(
        r["created_s"] for r in body["requests"] if r["material"] == "G4 (2_56)"
    )
    burst = [r for r in body["requests"] if r["created_s"] == first_t]
    assert len(burst) >= 4
    assert all(r["slack_s"] < 0 for r in burst)
    assert sorted(r["priority"] for r in burst) == list(range(1, len(burst) + 1))
    by_dispatch = sorted(burst, key=lambda r: r["dispatched_s"])
    assert by_dispatch[0]["priority"] == 1
    assert body["kpis"]["line_stop_risks"] >= 4
    assert body["kpis"]["stockouts"] > 0


def test_long_changeover_lengthens_windows_but_keeps_the_week(client):
    body = simulate(client, "long_changeover")
    standard = simulate(client, "standard")
    assert all(w["end_s"] - w["start_s"] == 1800 for w in body["changeovers"])
    requests = {r["id"]: r for r in body["requests"]}
    for w in body["changeovers"]:
        staged = [requests[i] for i in w["request_ids"] if "-IN-" in i]
        assert all(r["delivered_s"] <= w["start_s"] for r in staged)

    def production_end(result: dict) -> float:
        return max(s["end_s"] for s in result["timeline"] if s["kind"] == "production")

    # 12 changeovers x 10 min more, absorbed by spare shift time: ends ~10 min later
    assert 0 < production_end(body) - production_end(standard) <= 15 * 60
    assert body["kpis"]["stockouts"] == 0
