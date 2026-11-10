from collections import Counter
from io import BytesIO
from pathlib import Path

import pytest
from openpyxl import load_workbook

from app.importers.names import normalise_variant
from app.importers.plan import parse_plan, write_plan_csv

BACKEND = Path(__file__).resolve().parents[1]
SOURCE = next(BACKEND.parents[1].glob("Zadanie 6 - */7DCT_HDT - *.xlsx"))


def test_line_2_slots_match_workbook_totals(caplog, tmp_path):
    with BytesIO(SOURCE.read_bytes()) as source:
        slots = parse_plan(source)

    workbook = load_workbook(SOURCE, read_only=True, data_only=True)
    expected = Counter()
    try:
        for row in workbook["Plan"].iter_rows(
            min_row=67, max_row=96, max_col=22, values_only=True
        ):
            if row[3] != "Carton NEW" and row[4] and row[21]:
                expected[normalise_variant(row[4])] += row[21]
    finally:
        workbook.close()

    actual = Counter()
    for slot in slots:
        actual[slot.variant.type] += slot.qty
    assert actual == expected
    assert len(slots) == 16
    assert (slots[0].day, slots[0].shift, slots[0].seq) == ("Tuesday", "D", 1)
    assert {slot.shift for slot in slots} == {"D", "N", "D+N"}
    assert actual.total() == 3300
    assert "56 H2" in actual and "56_H2" not in actual
    assert all(slot.packaging != "Carton NEW" for slot in slots)
    assert "skipped 30 pieces packaged as Carton NEW" in caplog.text
    assert "skipped 60 pieces packaged as Carton NEW" in caplog.text
    assert "skipped 220 pieces without a variant (Inv. D3.6)" in caplog.text

    output = tmp_path / "plan.csv"
    write_plan_csv(slots, output)
    assert output.read_bytes() == (BACKEND / "data/plan_line2.csv").read_bytes()


@pytest.mark.parametrize(
    ("source", "expected"), [("56_H2", "56 H2"), (" 34M2  ", "34 M2")]
)
def test_normalise_variant(source, expected):
    assert normalise_variant(source) == expected
