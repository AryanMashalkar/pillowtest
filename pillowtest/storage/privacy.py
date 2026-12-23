"""Export or erase everything held for one owner."""

import sqlite3
from dataclasses import asdict

from pillowtest.storage import devices, homes, measurements


def export_all(conn: sqlite3.Connection, owner: str) -> dict:
    result = []
    for home in homes.list_homes(conn, owner):
        rooms = [
            room | {"measurements": measurements.history(conn, owner, room["id"])}
            for room in homes.list_rooms(conn, owner, home["id"])
        ]
        result.append(home | {"rooms": rooms})
    phones = [
        asdict(p) | {"created_at": p.created_at.isoformat()}
        for p in devices.list_all(conn, owner)
    ]
    return {"homes": result, "devices": phones}


def delete_all(conn: sqlite3.Connection, owner: str) -> dict:
    """Rooms and measurements go with their home through foreign keys."""
    removed_homes = conn.execute("DELETE FROM homes WHERE owner = ?", (owner,)).rowcount
    removed_devices = conn.execute("DELETE FROM devices WHERE owner = ?", (owner,)).rowcount
    return {"homes": removed_homes, "devices": removed_devices}
