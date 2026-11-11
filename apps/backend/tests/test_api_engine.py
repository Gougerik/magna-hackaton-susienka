import ast
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

GOLDEN = json.loads(
    (Path(__file__).parent / "golden" / "minmax_standard_mix.json").read_text()
)
ENGINE_DIR = Path(__file__).resolve().parents[1] / "app" / "engine"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def by_id(rows):
    return {r["id"]: r for r in rows}


@pytest.mark.parametrize("row", GOLDEN["materials"], ids=lambda r: r["material"])
def test_materials_from_bundled_plan_match_golden(client, row):
    material = by_id(client.get("/api/materials").json())[row["material"]]
    assert material["demand_per_h"] == pytest.approx(row["demand_per_hour"], rel=1e-6)
    assert (material["min"], material["max"]) == (row["min"], row["max"])
    assert material["stacks_full"] == row["full_stacks"]


def test_materials_cover_g1_and_g2_rev_but_not_unplanned(client):
    rows = by_id(client.get("/api/materials").json())
    assert "G1 (2_XX)" in rows
    assert "G2/Rev (2_46)" in rows
    assert "IS2 (2_34)" not in rows  # no 34 variant in the Line 2 plan
    assert all(r["demand_per_h"] > 0 for r in rows.values())


def test_params_override_changes_result(client):
    base = by_id(client.get("/api/materials").json())["IS2 (2_56)"]
    delayed = by_id(client.get("/api/materials", params={"amr_delay_s": 3600}).json())[
        "IS2 (2_56)"
    ]
    assert delayed["lead_time_s"] == base["lead_time_s"] + 3600
    assert delayed["min"] > base["min"]


def test_supermarket_from_engine(client):
    body = client.get("/api/supermarket").json()
    assert body["positions"] == len(body["layout"])
    assert body["amr_fleet"] == 1
    assert body["amr_cycle_s"] == pytest.approx(420)
    changeover = [p for p in body["layout"] if p["kind"] == "changeover"]
    assert len(changeover) == 8
    assert body["area_m2"] == pytest.approx(body["width_m"] * body["depth_m"])


def test_higher_jph_never_shrinks_fleet(client):
    small = client.get("/api/supermarket").json()
    big = client.get("/api/supermarket", params={"jph": 200}).json()
    assert big["amr_fleet"] >= small["amr_fleet"]


def test_line_side_for_first_variant_of_plan(client):
    slots = client.get("/api/line-side").json()
    families = [s for s in slots if s["kind"] == "family"]
    assert len(families) == 13
    zone = slots[-1]
    assert (zone["kind"], zone["variant"], zone["next_variant"]) == (
        "changeover",
        "56 N2",
        "56 C2",
    )
    assert zone["stacks"] == 8
    os1 = next(s for s in families if s["family"] == "OS1")
    assert (os1["material"], os1["next_material"]) == ("OS1 (N2)", "OS1 (C2)")


def test_engine_does_not_import_fastapi():
    for path in ENGINE_DIR.glob("*.py"):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            assert not any(
                n.split(".")[0] in {"fastapi", "starlette"} for n in names
            ), path


def test_mix_change_scenario_reduces_stacks_and_area(client):
    std = client.get("/api/supermarket").json()
    mix = client.get("/api/supermarket", params={"scenario_id": "mix_change"}).json()
    assert std["positions"] == 138
    assert 1 / 3 <= std["width_m"] / std["depth_m"] <= 3
    assert mix["positions"] == 92
    assert mix["area_m2"] < std["area_m2"]
    full = sum(
        m["stacks_full"]
        for m in client.get(
            "/api/materials", params={"scenario_id": "mix_change"}
        ).json()
    )
    assert full == 54
    ids = {
        m["id"]
        for m in client.get(
            "/api/materials", params={"scenario_id": "mix_change"}
        ).json()
    }
    assert "IS2 (2_46)" not in ids


def test_scenario_id_then_explicit_params_on_engine_routes(client):
    body = client.get(
        "/api/supermarket", params={"scenario_id": "amr_delay", "jph": 200}
    ).json()
    assert body["amr_cycle_s"] == 420 + 300
    assert body["amr_fleet"] >= 2


def test_unknown_scenario_on_engine_route_404(client):
    assert (
        client.get("/api/materials", params={"scenario_id": "nope"}).status_code == 404
    )


def test_simulate_mix_change_runs_on_shifted_plan(client):
    body = client.post("/api/simulate", json={"scenario_id": "mix_change"}).json()
    assert "46 N2" not in {s["variant"] for s in body["timeline"]}
    assert body["kpis"]["stockouts"] == 0


def test_simulate_rejects_params_the_shifts_cannot_run(client):
    too_slow = client.post("/api/simulate", json={"params": {"jph": 5}})
    assert too_slow.status_code == 422
    assert "shift time" in too_slow.json()["detail"]

    long_break = client.post("/api/simulate", json={"params": {"break_s": 50000}})
    assert long_break.status_code == 422
