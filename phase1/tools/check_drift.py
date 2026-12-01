"""Compare two phase1 sweep CSVs numerically.

The sweep CSV quotes scenario names that contain commas (for example
``"1 target, 1 pass, 2 s arc"``).  ``numpy.genfromtxt`` does not honour CSV
quoting, so it splits those names across columns and raises before any
comparison happens.  This tool reads both files with the standard :mod:`csv`
module, which handles quoting, and compares every field.

Numeric fields must agree to ``ATOL``; text fields must match exactly.
Exit status is non-zero on any mismatch, so it can gate CI.
"""

from __future__ import annotations

import csv
import sys

ATOL = 1e-4


def read_rows(path: str) -> tuple[list[str], list[dict[str, str]]]:
    with open(path, newline="") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
        fields = list(reader.fieldnames or [])
    if not rows:
        raise SystemExit(f"{path}: no data rows")
    return fields, rows


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        raise SystemExit("usage: check_drift.py BASELINE CANDIDATE")

    fields_a, rows_a = read_rows(argv[0])
    fields_b, rows_b = read_rows(argv[1])

    if fields_a != fields_b:
        print(f"column names differ:\n  {fields_a}\n  {fields_b}")
        return 1
    if len(rows_a) != len(rows_b):
        print(f"row count differs: {len(rows_a)} != {len(rows_b)}")
        return 1

    failures: list[str] = []
    for line, (row_a, row_b) in enumerate(zip(rows_a, rows_b), start=2):
        for field in fields_a:
            value_a, value_b = row_a[field], row_b[field]
            try:
                number_a, number_b = float(value_a), float(value_b)
            except (TypeError, ValueError):
                if value_a != value_b:
                    failures.append(f"line {line}: {field}: {value_a!r} != {value_b!r}")
                continue
            if abs(number_a - number_b) > ATOL:
                failures.append(
                    f"line {line}: {field}: {number_a} != {number_b} "
                    f"(|d|={abs(number_a - number_b):.3g})"
                )

    if failures:
        print("\n".join(failures[:20]))
        print(f"{len(failures)} mismatch(es) beyond atol={ATOL}")
        return 1

    print(f"{len(rows_a)} rows match within atol={ATOL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
