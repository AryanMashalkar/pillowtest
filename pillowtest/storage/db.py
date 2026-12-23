"""SQLite connection and schema migrations."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

MIGRATIONS = (
    """
    CREATE TABLE devices (
        id INTEGER PRIMARY KEY, owner TEXT NOT NULL, name TEXT NOT NULL,
        offset_db REAL NOT NULL, uncertainty_db REAL NOT NULL, method TEXT NOT NULL,
        created_at TEXT NOT NULL, UNIQUE (owner, name));
    CREATE TABLE homes (
        id INTEGER PRIMARY KEY, owner TEXT NOT NULL, name TEXT NOT NULL,
        created_at TEXT NOT NULL, UNIQUE (owner, name));
    CREATE TABLE rooms (
        id INTEGER PRIMARY KEY,
        home_id INTEGER NOT NULL REFERENCES homes(id) ON DELETE CASCADE,
        name TEXT NOT NULL, is_bedroom INTEGER NOT NULL DEFAULT 1, UNIQUE (home_id, name));
    CREATE TABLE measurements (
        id INTEGER PRIMARY KEY,
        room_id INTEGER NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
        created_at TEXT NOT NULL, door_closed INTEGER NOT NULL, verdict TEXT NOT NULL,
        level_dba REAL, margin_db REAL, device_name TEXT, result TEXT NOT NULL);
    """,
    "CREATE INDEX measurements_room ON measurements(room_id, created_at);",
)


def migrate(conn: sqlite3.Connection) -> int:
    """Apply migrations not yet recorded in user_version; return the schema version."""
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    for number, script in enumerate(MIGRATIONS[version:], start=version + 1):
        conn.executescript(f"BEGIN; {script} PRAGMA user_version = {int(number)}; COMMIT;")
    return conn.execute("PRAGMA user_version").fetchone()[0]


@contextmanager
def connect(path: str) -> Iterator[sqlite3.Connection]:
    """A migrated connection that commits on success and rolls back on error."""
    conn = sqlite3.connect(path, check_same_thread=False)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        # Overwrite deleted rows so "delete my data" does not leave them in the file.
        conn.execute("PRAGMA secure_delete = ON")
        migrate(conn)
        with conn:
            yield conn
    finally:
        conn.close()
