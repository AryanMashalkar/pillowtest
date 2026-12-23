"""Saved phone calibrations."""

import sqlite3
from datetime import datetime

from pillowtest.calibration.profiles import DeviceProfile
from pillowtest.core.errors import NotFound
from pillowtest.domain.models import Calibration
from pillowtest.storage.homes import clean_name, now_iso


def _profile(row: sqlite3.Row) -> DeviceProfile:
    calibration = Calibration(row["offset_db"], row["uncertainty_db"], row["method"])
    created = datetime.fromisoformat(row["created_at"])
    return DeviceProfile(row["id"], row["name"], calibration, created)


def save(
    conn: sqlite3.Connection, owner: str, name: str, calibration: Calibration
) -> DeviceProfile:
    """Create or recalibrate a named phone."""
    name = clean_name(name)
    conn.execute(
        "INSERT INTO devices (owner, name, offset_db, uncertainty_db, method, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (owner, name) DO UPDATE SET "
        "offset_db = excluded.offset_db, uncertainty_db = excluded.uncertainty_db, "
        "method = excluded.method, created_at = excluded.created_at",
        (owner, name, calibration.offset_db, calibration.uncertainty_db, calibration.method,
         now_iso()),
    )
    row = conn.execute(
        "SELECT * FROM devices WHERE owner = ? AND name = ?", (owner, name)
    ).fetchone()
    return _profile(row)


def get(conn: sqlite3.Connection, owner: str, device_id: int) -> DeviceProfile:
    row = conn.execute(
        "SELECT * FROM devices WHERE id = ? AND owner = ?", (device_id, owner)
    ).fetchone()
    if row is None:
        raise NotFound("Device not found.")
    return _profile(row)


def list_all(conn: sqlite3.Connection, owner: str) -> list[DeviceProfile]:
    rows = conn.execute("SELECT * FROM devices WHERE owner = ? ORDER BY id", (owner,))
    return [_profile(row) for row in rows]


def delete(conn: sqlite3.Connection, owner: str, device_id: int) -> None:
    get(conn, owner, device_id)
    conn.execute("DELETE FROM devices WHERE id = ?", (device_id,))
