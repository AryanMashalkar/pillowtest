"""Stored assessment results. No audio and no sleeper profile is kept."""

import json
import sqlite3
from dataclasses import asdict

from pillowtest.assessment.types import Assessment
from pillowtest.core.errors import NotFound
from pillowtest.storage.homes import get_room, now_iso

_SELECT = (
    "SELECT m.* FROM measurements m JOIN rooms r ON r.id = m.room_id "
    "JOIN homes h ON h.id = r.home_id WHERE h.owner = ?"
)


def to_record(row: sqlite3.Row) -> dict:
    record = dict(row)
    record["door_closed"] = bool(record["door_closed"])
    record["result"] = json.loads(record["result"])
    return record


def save(
    conn: sqlite3.Connection,
    owner: str,
    room_id: int,
    result: Assessment,
    door_closed: bool,
    device_name: str | None = None,
    created_at: str | None = None,
) -> dict:
    get_room(conn, owner, room_id)
    cursor = conn.execute(
        "INSERT INTO measurements (room_id, created_at, door_closed, verdict, level_dba, "
        "margin_db, device_name, result) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            room_id,
            created_at or now_iso(),
            int(door_closed),
            result.verdict.value,
            result.level_dba,
            result.margin_db,
            device_name,
            json.dumps(asdict(result)),
        ),
    )
    return get(conn, owner, cursor.lastrowid)


def get(conn: sqlite3.Connection, owner: str, measurement_id: int) -> dict:
    row = conn.execute(f"{_SELECT} AND m.id = ?", (owner, measurement_id)).fetchone()
    if row is None:
        raise NotFound("Measurement not found.")
    return to_record(row)


def history(conn: sqlite3.Connection, owner: str, room_id: int) -> list[dict]:
    """Oldest first."""
    get_room(conn, owner, room_id)
    rows = conn.execute(
        f"{_SELECT} AND m.room_id = ? ORDER BY m.created_at, m.id", (owner, room_id)
    )
    return [to_record(row) for row in rows]


def delete(conn: sqlite3.Connection, owner: str, measurement_id: int) -> None:
    get(conn, owner, measurement_id)
    conn.execute("DELETE FROM measurements WHERE id = ?", (measurement_id,))
