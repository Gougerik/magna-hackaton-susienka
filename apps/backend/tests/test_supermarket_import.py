import csv
import logging
from pathlib import Path

from app.importers.plan import parse_plan
from app.importers.supermarket import normalise_material, parse_supermarket

BACKEND = Path(__file__).resolve().parents[1]
INPUTS = next(BACKEND.parents[1].glob("Zadanie 6 - */"))
SOURCE = INPUTS / "SM_layout_existujuci.xlsx"


def test_converter_materials_all_have_storage_capacity(caplog):
    caplog.set_level(logging.INFO, logger="app.importers.supermarket")
    mappings, materials = parse_supermarket(SOURCE)
    storage = {material.id: material for material in materials}

    assert len(mappings) == 134
    assert len(storage) == 62
    assert all(storage[m.material].pcs_per_stack > 0 for m in mappings)
    assert {m.family for m in mappings if m.variant == "55 N2"} == {
        "IS1",
        "IS2",
        "OS1",
        "OS2",
        "GRev",
        "G4",
        "G6",
        "G1",
    }
    assert any(m.variant == "34 M2" for m in mappings)
    slots = parse_plan(next(INPUTS.glob("7DCT_HDT - *.xlsx")))
    assert {slot.variant.type for slot in slots} <= {m.variant for m in mappings}
    assert (
        storage["IS2 (2_56)"].pcs_per_stack == 64
    )  # not 96 from the shifted A–D table
    assert storage["IS2 (2_56)"].current_stacks == 41
    assert storage["IS2 (2_34)"].current_stacks == 0
    variants = {m.variant for m in mappings}
    assert {
        m.variant: (m.material, m.qty) for m in mappings if m.family == "G1"
    } == dict.fromkeys(variants, ("G1 (2_XX)", 1))
    assert {
        m.variant: (m.material, m.qty) for m in mappings if m.family == "G2/Rev"
    } == {
        "34 M2": ("G2/Rev (2_34)", 1),
        "34 C2": ("G2/Rev (2_34)", 1),
        "34 H2": ("G2/Rev (2_34)", 1),
        "34 N2": ("G2/Rev (2_34)", 1),
        "35 N2": ("G2/Rev (2_35)", 1),
        "46 N2": ("G2/Rev (2_46)", 1),
    }
    assert storage["G1 (2_XX)"].pcs_per_stack == 108
    assert storage["G2/Rev (2_46)"].pcs_per_stack == 112
    assert "No G2/Rev mapping for variant 56 H2" in caplog.text

    with (BACKEND / "data/variant_materials.csv").open(
        encoding="utf-8", newline=""
    ) as stream:
        assert list(csv.reader(stream)) == [
            ["variant", "family", "material", "qty"],
            *([m.variant, m.family, m.material, str(m.qty)] for m in mappings),
        ]
    with (BACKEND / "data/materials.csv").open(encoding="utf-8", newline="") as stream:
        assert list(csv.reader(stream)) == [
            ["material", "family", "pcs_per_stack", "current_stacks"],
            *(
                [m.id, m.family, str(m.pcs_per_stack), str(m.current_stacks)]
                for m in materials
            ),
        ]


def test_material_alias_preserves_identifier_suffix():
    assert normalise_material(" G3-5&7  (2_34) ") == "G3-5/7 (2_34)"
