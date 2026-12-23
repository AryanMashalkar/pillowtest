"""CSV report, safe to open in a spreadsheet."""

import csv
import io

COLUMNS = ("id", "room", "created_at", "door_closed", "verdict", "level_dba", "ambient_dba",
           "target_dba", "margin_db", "uncertainty_db", "reason")
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r", "\n")


def guard(value: object) -> object:
    """Quote text a spreadsheet would run as a formula; numbers pass through."""
    if isinstance(value, str) and value.startswith(_FORMULA_PREFIXES):
        return "'" + value
    return value


def render_csv(records: list[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(COLUMNS)
    for record in records:
        row = record.get("result", {}) | record
        writer.writerow([guard(row.get(column)) for column in COLUMNS])
    return buffer.getvalue()
