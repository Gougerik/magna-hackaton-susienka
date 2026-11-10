"""Load the bundled CSV tables into the models used by the calculation engine."""

import csv
from dataclasses import dataclass
from pathlib import Path

from app.domain.models import BomLine, Material, PlanSlot, Variant

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


@dataclass(frozen=True)
class Dataset:
    plan: list[PlanSlot]
    bom: list[BomLine]
    materials: list[Material]


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def load_data(directory: Path = DATA_DIR) -> Dataset:
    plan = [
        PlanSlot.model_validate(
            {
                **row,
                "line": "Line 2",
                "variant": {"type": row["variant"], "drive": row["drive"]},
            }
        )
        for row in _read_csv(directory / "plan_line2.csv")
    ]
    drives = {slot.variant.type: slot.variant.drive for slot in plan}
    bom = [
        BomLine.model_validate(
            {
                **row,
                "variant": Variant(
                    type=row["variant"], drive=drives.get(row["variant"], "unknown")
                ),
            }
        )
        for row in _read_csv(directory / "variant_materials.csv")
    ]
    materials = [
        Material.model_validate(
            {
                **row,
                "id": row["material"],
                "current_stacks": row["current_stacks"] or None,
            }
        )
        for row in _read_csv(directory / "materials.csv")
    ]
    return Dataset(plan, bom, materials)
