"""Export variant-to-material mappings and stack capacities from the supermarket workbook."""

import argparse
import csv
import logging
from collections.abc import Iterable
from pathlib import Path
from typing import NamedTuple
from zipfile import BadZipFile

from openpyxl import load_workbook

from app.domain.models import Material
from app.importers.names import normalise_variant

logger = logging.getLogger(__name__)

CONVERTER_FAMILIES = (
    "IS1",
    "IS2",
    "OS1",
    "OS2",
    "GRev",
    "G3",
    "G3-5/7",
    "G4",
    "G5",
    "G6",
    "G7",
)
STORAGE_FAMILIES = (*CONVERTER_FAMILIES, "G1", "G2/Rev")
G2_VARIANT_NUMBERS = {"34", "35", "46"}
LAYOUT_ZONES = {"PRESTAVBOVA ZONA", "PRAZDNE KOSIKY"}


class VariantMaterial(NamedTuple):
    variant: str
    family: str
    material: str
    qty: int = 1


def normalise_material(value: str) -> str:
    name = " ".join(value.split()).replace("G3-5&7", "G3-5/7")
    if name.startswith("Grev"):
        name = "GRev" + name[4:]
    if name != value:
        logger.info("Normalised material/family %r to %r", value, name)
    return name


def parse_supermarket(source: Path) -> tuple[list[VariantMaterial], list[Material]]:
    workbook = load_workbook(source, read_only=True, data_only=True)
    try:
        if not {"Prevodník", "Skladované materiály"} <= set(workbook.sheetnames):
            raise ValueError(
                "Expected 'Prevodník' and 'Skladované materiály' worksheets"
            )
        converter = workbook["Prevodník"].iter_rows(
            min_col=7, max_col=18, values_only=True
        )
        header = next(converter, ())
        if (
            tuple(normalise_material(str(cell)) for cell in header[1:])
            != CONVERTER_FAMILIES
        ):
            raise ValueError("Expected the material families in Prevodník columns H–R")

        mappings = []
        variants = set()
        for variant, *cells in converter:
            if variant is None:
                continue
            name = normalise_variant(variant)
            if name in variants:
                raise ValueError(f"Duplicate converter variant {name!r}")
            variants.add(name)
            mappings.extend(
                VariantMaterial(name, family, normalise_material(material))
                for family, material in zip(CONVERTER_FAMILIES, cells, strict=True)
                if material is not None and material.strip()
            )
            # These two families are absent from the workbook converter (mentor answers).
            mappings.append(VariantMaterial(name, "G1", "G1 (2_XX)"))
            number = name.partition(" ")[0]
            if number in G2_VARIANT_NUMBERS:
                mappings.append(VariantMaterial(name, "G2/Rev", f"G2/Rev (2_{number})"))
            else:
                logger.info("No G2/Rev mapping for variant %s", name)

        storage = workbook["Skladované materiály"].iter_rows(
            min_row=2, min_col=2, max_col=5, values_only=True
        )
        materials = {}
        for raw_name, _, capacity, stacks in storage:
            if not raw_name or raw_name in LAYOUT_ZONES:
                continue
            material_id = normalise_material(raw_name)
            family = material_id.partition(" (")[0]
            if family not in STORAGE_FAMILIES or material_id in materials:
                raise ValueError(
                    f"Unknown family or duplicate material {material_id!r}"
                )
            materials[material_id] = Material(
                id=material_id,
                family=family,
                pcs_per_stack=capacity,
                current_stacks=stacks,
            )

        for mapping in mappings:
            material = materials.get(mapping.material)
            if material is None or material.family != mapping.family:
                raise ValueError(
                    f"No stack capacity in family {mapping.family} for {mapping.material!r}"
                )
        return mappings, list(materials.values())
    finally:
        workbook.close()


def _write_csv(path: Path, header: tuple[str, ...], rows: Iterable[tuple]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xlsx", type=Path)
    parser.add_argument("variant_materials_csv", type=Path)
    parser.add_argument("materials_csv", type=Path)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    try:
        mappings, materials = parse_supermarket(args.xlsx)
        _write_csv(args.variant_materials_csv, VariantMaterial._fields, mappings)
        _write_csv(
            args.materials_csv,
            ("material", "family", "pcs_per_stack", "current_stacks"),
            ((m.id, m.family, m.pcs_per_stack, m.current_stacks) for m in materials),
        )
    except (BadZipFile, OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
