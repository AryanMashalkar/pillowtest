"""Homes and rooms. Every query is scoped to one owner."""

import sqlite3
from datetime import UTC, datetime

from pillowtest.calibration.errors import InvalidInput
from pillowtest.core.errors import Conflict, NotFound

MAX_NAME = 80


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def clean_name(name: str) -> str:
    name = name.strip()
    if not 1 <= len(name) <= MAX_NAME or not name.isprintable():
        raise InvalidInput(f"Name must be 1 to {MAX_NAME} printable characters.")
    return name


def _write(conn: sqlite3.Connection, sql: str, params: tuple) -> int:
    try:
        return conn.execute(sql, params).lastrowid
    except sqlite3.IntegrityError as exc:
        raise Conflict("That name is already used.") from exc


def add_home(conn: sqlite3.Connection, owner: str, name: str) -> dict:
    home_id = _write(
        conn,
        "INSERT INTO homes (owner, name, created_at) VALUES (?, ?, ?)",
        (owner, clean_name(name), now_iso()),
    )
    return get_home(conn, owner, home_id)


def list_homes(conn: sqlite3.Connection, owner: str) -> list[dict]:
    rows = conn.execute(
        "SELECT id, name, created_at FROM homes WHERE owner = ? ORDER BY id", (owner,)
    )
    return [dict(row) for row in rows]


def get_home(conn: sqlite3.Connection, owner: str, home_id: int) -> dict:
    row = conn.execute(
        "SELECT id, name, created_at FROM homes WHERE id = ? AND owner = ?", (home_id, owner)
    ).fetchone()
    if row is None:
        raise NotFound("Home not found.")
    return dict(row)


def rename_home(conn: sqlite3.Connection, owner: str, home_id: int, name: str) -> dict:
    get_home(conn, owner, home_id)
    _write(conn, "UPDATE homes SET name = ? WHERE id = ?", (clean_name(name), home_id))
    return get_home(conn, owner, home_id)


def delete_home(conn: sqlite3.Connection, owner: str, home_id: int) -> None:
    get_home(conn, owner, home_id)
    conn.execute("DELETE FROM homes WHERE id = ?", (home_id,))


def add_room(
    conn: sqlite3.Connection, owner: str, home_id: int, name: str, is_bedroom: bool = True
) -> dict:
    get_home(conn, owner, home_id)
    room_id = _write(
        conn,
        "INSERT INTO rooms (home_id, name, is_bedroom) VALUES (?, ?, ?)",
        (home_id, clean_name(name), int(is_bedroom)),
    )
    return get_room(conn, owner, room_id)


def _room(row: sqlite3.Row) -> dict:
    return dict(row) | {"is_bedroom": bool(row["is_bedroom"])}


def get_room(conn: sqlite3.Connection, owner: str, room_id: int) -> dict:
    row = conn.execute(
        "SELECT r.id, r.home_id, r.name, r.is_bedroom FROM rooms r "
        "JOIN homes h ON h.id = r.home_id WHERE r.id = ? AND h.owner = ?",
        (room_id, owner),
    ).fetchone()
    if row is None:
        raise NotFound("Room not found.")
    return _room(row)


def list_rooms(conn: sqlite3.Connection, owner: str, home_id: int) -> list[dict]:
    get_home(conn, owner, home_id)
    rows = conn.execute(
        "SELECT id, home_id, name, is_bedroom FROM rooms WHERE home_id = ? ORDER BY id",
        (home_id,),
    )
    return [_room(row) for row in rows]


def update_room(
    conn: sqlite3.Connection, owner: str, room_id: int, name: str, is_bedroom: bool
) -> dict:
    get_room(conn, owner, room_id)
    _write(
        conn,
        "UPDATE rooms SET name = ?, is_bedroom = ? WHERE id = ?",
        (clean_name(name), int(is_bedroom), room_id),
    )
    return get_room(conn, owner, room_id)


def delete_room(conn: sqlite3.Connection, owner: str, room_id: int) -> None:
    get_room(conn, owner, room_id)
    conn.execute("DELETE FROM rooms WHERE id = ?", (room_id,))
