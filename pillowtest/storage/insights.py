"""Comparisons across stored measurements."""

import math
import sqlite3
from datetime import UTC, datetime, timedelta

from pillowtest.storage import homes, measurements

# Repeat spread of one reading; the calibration offset cancels between readings of one phone.
REPEAT_DB = 1.5
DROP_ALERT_DB = 3.0
_URGENCY = {"below_target": 0, "borderline": 1, "inconclusive": 2, "untested": 3,
            "meets_target": 4}


def _difference_uncertainty(first: dict, second: dict) -> float:
    spread = math.hypot(REPEAT_DB, REPEAT_DB)
    offsets = [r["result"].get("calibration_offset_db") for r in (first, second)]
    # A recalibrated phone is a different instrument: its offset no longer cancels.
    if (first["device_name"] and first["device_name"] == second["device_name"]
            and offsets[0] == offsets[1]):
        return round(spread, 1)
    bands = (first["result"]["uncertainty_db"], second["result"]["uncertainty_db"])
    return round(math.hypot(*bands), 1)


def door_comparison(conn: sqlite3.Connection, owner: str, room_id: int) -> dict:
    """Latest level with the door open against latest with it closed."""
    latest = {}
    for record in measurements.history(conn, owner, room_id):
        if record["level_dba"] is not None:
            latest[record["door_closed"]] = record
    if len(latest) < 2:
        return {"available": False, "reason": "Need a measured reading with the door open "
                "and one with it closed."}
    opened, closed = latest[False], latest[True]
    loss = opened["level_dba"] - closed["level_dba"]
    return {
        "available": True,
        "open_dba": opened["level_dba"],
        "closed_dba": closed["level_dba"],
        "door_loss_db": round(loss, 1),
        "uncertainty_db": _difference_uncertainty(opened, closed),
        "verdict_open": opened["verdict"],
        "verdict_closed": closed["verdict"],
    }


def trend(conn: sqlite3.Connection, owner: str, room_id: int) -> dict:
    """Level change between the first and latest reading taken with the same door state."""
    records = measurements.history(conn, owner, room_id)
    usable = [r for r in records if r["level_dba"] is not None]
    if usable:
        usable = [r for r in usable if r["door_closed"] == usable[-1]["door_closed"]]
    if len(usable) < 2:
        return {"available": False, "reason": "Need two comparable readings."}
    change = round(usable[-1]["level_dba"] - usable[0]["level_dba"], 1)
    uncertainty = _difference_uncertainty(usable[0], usable[-1])
    return {
        "available": True,
        "change_db": change,
        "uncertainty_db": uncertainty,
        "dropped": change <= -max(DROP_ALERT_DB, uncertainty),
    }


def rank_rooms(conn: sqlite3.Connection, owner: str, home_id: int) -> list[dict]:
    """Rooms needing attention first: below, borderline, unknown, then meeting the target."""
    ranked = []
    for room in homes.list_rooms(conn, owner, home_id):
        records = measurements.history(conn, owner, room["id"])
        # Worst of the latest per door state: an open-door pass must not hide a closed-door miss.
        latest = {record["door_closed"]: record for record in records}
        worst = min(latest.values(), key=lambda r: _URGENCY[r["verdict"]], default=None)
        ranked.append(
            room
            | {
                "verdict": worst["verdict"] if worst else "untested",
                "margin_db": worst["margin_db"] if worst else None,
                "last_tested": records[-1]["created_at"] if records else None,
            }
        )
    return sorted(
        ranked,
        key=lambda r: (
            not r["is_bedroom"],
            _URGENCY[r["verdict"]],
            r["margin_db"] if r["margin_db"] is not None else 0.0,
        ),
    )


def reminders(
    conn: sqlite3.Connection, owner: str, every_days: int = 180, now: datetime | None = None
) -> list[dict]:
    """Rooms never tested or not tested within the interval."""
    now = now or datetime.now(UTC)
    due = []
    for home in homes.list_homes(conn, owner):
        for room in rank_rooms(conn, owner, home["id"]):
            last = room["last_tested"]
            if last and now - datetime.fromisoformat(last) < timedelta(days=every_days):
                continue
            due.append(
                {"home": home["name"], "room_id": room["id"], "room": room["name"],
                 "last_tested": last}
            )
    return due
