"""Read Line 2 from the weekly production workbook and export its CSV."""

import argparse
import csv
import logging
import re
from itertools import pairwise
from pathlib import Path
from typing import BinaryIO, get_args

from openpyxl import load_workbook

from app.domain.models import PlanSlot, Variant
from app.importers.names import normalise_variant

logger = logging.getLogger(__name__)

DAYS = get_args(PlanSlot.model_fields["day"].annotation)
CSV_FIELDS = ("day", "shift", "seq", "variant", "drive", "packaging", "qty")
ROMAN = re.compile(r"M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})")
ROMAN_VALUES = dict(zip("IVXLCDM", (1, 5, 10, 50, 100, 500, 1000), strict=True))


def _sequence(value: object) -> int:
    numeral = str(value).strip().upper()
    if not numeral or not ROMAN.fullmatch(numeral):
        raise ValueError(f"Expected a Roman sequence number, got {value!r}")
    digits = [ROMAN_VALUES[letter] for letter in numeral]
    return (
        sum(-left if left < right else left for left, right in pairwise(digits))
        + digits[-1]
    )


def parse_plan(
    source: str | Path | BinaryIO, *, warnings: list[str] | None = None
) -> list[PlanSlot]:
    """Read the Line 2 block from a workbook in the bundled plan format."""

    def warn(message: str) -> None:
        logger.warning(message)
        if warnings is not None:
            warnings.append(message)

    workbook = load_workbook(source, read_only=True, data_only=True)
    try:
        if "Plan" not in workbook.sheetnames:
            raise ValueError("Expected a worksheet named 'Plan'")
        rows = workbook["Plan"].iter_rows(min_row=65, max_col=22, values_only=True)
        header = next(rows, ())
        next(rows, None)  # Slovak translation of the header
        shift_row = next(rows, ())
        if header[8:21:2] != DAYS or len(shift_row) < 21:
            raise ValueError("Expected the Line 2 weekday headers and shift row")
        shifts = shift_row[7:20:2]  # H, J, …, T precede the daily quantity columns.
        for day, shift in zip(DAYS, shifts, strict=True):
            if shift not in (None, "D", "N", "D+N"):
                raise ValueError(f"Invalid Line 2 shift for {day}: {shift!r}")

        slots = []
        for row_number, row in enumerate(rows, start=68):
            if row[2] == "New projects":
                break
            for index, (day, shift) in enumerate(zip(DAYS, shifts, strict=True)):
                sequence, quantity = row[7 + index * 2 : 9 + index * 2]
                if quantity is None or quantity == 0:
                    continue
                if row[3] == "Carton NEW":
                    warn(
                        f"Plan row {row_number} ({day}): skipped {quantity} pieces packaged as Carton NEW"
                    )
                    continue
                if not row[4]:
                    warn(
                        f"Plan row {row_number} ({day}): skipped {quantity} pieces without a variant "
                        f"({row[5] or 'no description'})"
                    )
                    continue
                try:
                    slots.append(
                        PlanSlot(
                            line="Line 2",
                            day=day,
                            shift=shift,
                            seq=_sequence(sequence),
                            variant=Variant(
                                type=normalise_variant(str(row[4])), drive=row[6]
                            ),
                            packaging=row[3],
                            qty=quantity,
                        )
                    )
                except ValueError as exc:
                    raise ValueError(f"Plan row {row_number} ({day}): {exc}") from exc
        else:
            raise ValueError(
                "Expected the 'New projects' marker after the Line 2 block"
            )

        return sorted(slots, key=lambda slot: (DAYS.index(slot.day), slot.seq))
    finally:
        workbook.close()


def write_plan_csv(slots: list[PlanSlot], destination: Path) -> None:
    with destination.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(CSV_FIELDS)
        for slot in slots:
            writer.writerow(
                (
                    slot.day,
                    slot.shift,
                    slot.seq,
                    slot.variant.type,
                    slot.variant.drive,
                    slot.packaging,
                    slot.qty,
                )
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xlsx", type=Path)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    try:
        write_plan_csv(parse_plan(args.xlsx), args.csv)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
