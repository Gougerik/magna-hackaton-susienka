from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_materials_match_policy_schema():
    resp = client.get("/api/materials", params={"jph": 60})
    assert resp.status_code == 200
    first = resp.json()[0]
    assert {"id", "family", "min", "max", "stacks_full", "stacks_empty"} <= first.keys()
    assert first["min"] <= first["max"]


def test_invalid_param_is_rejected():
    assert client.get("/api/materials", params={"jph": -1}).status_code == 422


def test_supermarket_layout_counts_positions():
    body = client.get("/api/supermarket").json()
    assert body["positions"] == len(body["layout"])
    assert {p["kind"] for p in body["layout"]} == {"full", "empty", "changeover"}


def test_line_side_has_changeover_zone():
    kinds = [s["kind"] for s in client.get("/api/line-side").json()]
    assert kinds.count("changeover") == 1


def test_scenarios_list_six_mandatory_cases():
    ids = [s["id"] for s in client.get("/api/scenarios").json()]
    assert ids == [
        "standard",
        "mix_change",
        "changeover",
        "below_trigger",
        "amr_delay",
        "multi_critical",
    ]


def test_simulate_applies_scenario_then_overrides():
    resp = client.post(
        "/api/simulate", json={"scenario_id": "amr_delay", "params": {"jph": 50}}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["params"]["amr_delay_s"] == 300
    assert body["params"]["jph"] == 50
    assert len(body["t_s"]) == len(body["series"][0]["stock"])


def test_simulate_unknown_scenario_404():
    assert client.post("/api/simulate", json={"scenario_id": "nope"}).status_code == 404


def test_upload_rejects_non_xlsx():
    resp = client.post(
        "/api/plan/upload", files={"file": ("plan.csv", b"a,b", "text/csv")}
    )
    assert resp.status_code == 400


def test_upload_accepts_xlsx():
    resp = client.post(
        "/api/plan/upload",
        files={"file": ("plan.xlsx", b"PK", "application/octet-stream")},
    )
    assert resp.status_code == 200
    assert resp.json()["filename"] == "plan.xlsx"


def test_chat_returns_tool_calls():
    body = client.post("/api/chat", json={"message": "Why is G4 critical?"}).json()
    assert body["tool_calls"][0]["name"] == "get_material_policy"


def test_every_route_has_explicit_operation_id():
    for path in app.openapi()["paths"].values():
        for op in path.values():
            assert op["operationId"][0].islower()
            assert "_" not in op["operationId"]


def test_simulate_explicit_default_overrides_scenario():
    body = client.post(
        "/api/simulate", json={"scenario_id": "multi_critical", "params": {"jph": 55}}
    ).json()
    assert body["params"]["jph"] == 55
    assert body["params"]["amr_utilisation"] == 0.6
