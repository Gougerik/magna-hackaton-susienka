from io import BytesIO
from pathlib import Path

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app.main import app

client = TestClient(app)
PLAN_XLSX = next(
    Path(__file__).resolve().parents[3].glob("Zadanie 6 - */7DCT_HDT - *.xlsx")
)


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


def test_upload_replaces_only_the_active_plan():
    workbook = load_workbook(PLAN_XLSX)
    with BytesIO() as upload:
        try:
            for row in workbook["Plan"].iter_rows(min_row=68, max_row=95, max_col=22):
                if row[3].value != "Carton NEW" and row[4].value:
                    cell = next((cell for cell in row[8:21:2] if cell.value), None)
                    if cell is not None:
                        cell.value += 1
                        break
            workbook.save(upload)
        finally:
            workbook.close()
        payload = upload.getvalue()

    with TestClient(app) as running:
        original = app.state.dataset
        assert sum(slot.qty for slot in original.plan) == 3300
        assert len(original.bom) == 134
        assert len(original.materials) == 62
        resp = running.post(
            "/api/plan/upload",
            files={"file": ("plan.xlsx", payload, "application/octet-stream")},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["filename"] == "plan.xlsx"
        assert body["total_qty"] == 3301
        assert body["slots"] == 16
        assert "56 H2" in body["variants"]
        assert any("Carton NEW" in warning for warning in body["warnings"])
        assert sum(slot.qty for slot in app.state.dataset.plan) == 3301
        assert app.state.dataset.bom is original.bom
        assert app.state.dataset.materials is original.materials

        active = app.state.dataset
        invalid = running.post(
            "/api/plan/upload", files={"file": ("broken.xlsx", b"PK")}
        )
        assert invalid.status_code == 400
        assert app.state.dataset is active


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
        "/api/simulate", json={"scenario_id": "changeover", "params": {"jph": 55}}
    ).json()
    assert body["params"]["jph"] == 55
    assert body["params"]["changeover_reserve_s"] == 600


def test_simulate_returns_timeline_and_changeovers():
    body = client.post("/api/simulate", json={}).json()
    assert {"timeline", "changeovers", "requests", "kpis"} <= body.keys()
    assert {s["kind"] for s in body["timeline"]} == {"production", "changeover"}
    first = body["changeovers"][0]
    assert (first["from_variant"], first["to_variant"]) == ("56 N2", "56 C2")
    assert first["prep_start_s"] < first["start_s"] < first["end_s"]
    assert first["changed_families"] == ["OS1", "OS2"]
    ids = {r["id"] for r in body["requests"]}
    assert set(first["request_ids"]) <= ids
    series = body["series"][0]
    assert series["min"] <= series["max"]


def test_simulate_below_trigger_creates_line_stop_risk():
    body = client.post("/api/simulate", json={"scenario_id": "below_trigger"}).json()
    risky = [r for r in body["requests"] if r["slack_s"] < 0]
    assert risky
    assert risky[0]["material"] == "G4 (2_56)"
    assert risky[0]["priority"] == 1
    assert body["kpis"]["line_stop_risks"] == len(risky)
