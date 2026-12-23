import sqlite3
from datetime import UTC, datetime, timedelta

import pytest

from pillowtest.assessment.types import Assessment
from pillowtest.calibration.core import from_reference
from pillowtest.calibration.errors import InvalidInput
from pillowtest.core.errors import Conflict, NotFound
from pillowtest.domain.models import AlarmPattern, Verdict
from pillowtest.storage import devices, homes, insights, measurements, privacy
from pillowtest.storage.db import MIGRATIONS, connect, migrate


@pytest.fixture
def conn(tmp_path):
    with connect(str(tmp_path / "t.db")) as connection:
        yield connection


def result(level=80.0, verdict=Verdict.MEETS_TARGET):
    return Assessment(verdict, "r", AlarmPattern.T3, level_dba=level,
                      margin_db=None if level is None else level - 75, uncertainty_db=2.5)


def room(conn, name="Bed", owner="a", bedroom=True, home="H"):
    found = [h for h in homes.list_homes(conn, owner) if h["name"] == home]
    home_row = found[0] if found else homes.add_home(conn, owner, home)
    return homes.add_room(conn, owner, home_row["id"], name, bedroom)


def test_migrations_are_applied_once(conn):
    assert migrate(conn) == len(MIGRATIONS) == migrate(conn)


def test_failed_work_rolls_back(tmp_path):
    path = str(tmp_path / "r.db")
    with pytest.raises(Conflict), connect(path) as conn:
        homes.add_home(conn, "a", "H")
        homes.add_home(conn, "a", "H")
    with connect(path) as conn:
        assert homes.list_homes(conn, "a") == []


def test_home_and_room_editing(conn):
    bed = room(conn)
    assert homes.rename_home(conn, "a", bed["home_id"], "New")["name"] == "New"
    assert homes.update_room(conn, "a", bed["id"], "Den", False)["is_bedroom"] is False
    homes.delete_room(conn, "a", bed["id"])
    homes.delete_home(conn, "a", bed["home_id"])
    assert homes.list_homes(conn, "a") == []


@pytest.mark.parametrize("name", ["", "   ", "x" * 81, "a\nb"])
def test_names_validated(conn, name):
    with pytest.raises(InvalidInput):
        homes.add_home(conn, "a", name)


def test_owners_cannot_see_each_other(conn):
    bed = room(conn)
    saved = measurements.save(conn, "a", bed["id"], result(), False)
    calls = [
        lambda: homes.get_home(conn, "b", bed["home_id"]),
        lambda: homes.get_room(conn, "b", bed["id"]),
        lambda: measurements.get(conn, "b", saved["id"]),
        lambda: measurements.delete(conn, "b", saved["id"]),
        lambda: measurements.save(conn, "b", bed["id"], result(), False),
    ]
    for call in calls:
        with pytest.raises(NotFound):
            call()


def test_sql_text_is_data_not_code(conn):
    name = "x'); DROP TABLE homes;--"
    homes.add_home(conn, "a", name)
    assert homes.list_homes(conn, "a")[0]["name"] == name


def test_history_is_ordered_and_deletable(conn):
    bed = room(conn)
    late = measurements.save(conn, "a", bed["id"], result(), True, created_at="2026-02-01")
    measurements.save(conn, "a", bed["id"], result(), False, created_at="2026-01-01")
    assert [r["door_closed"] for r in measurements.history(conn, "a", bed["id"])] == [False, True]
    measurements.delete(conn, "a", late["id"])
    assert len(measurements.history(conn, "a", bed["id"])) == 1


def test_door_comparison(conn):
    bed = room(conn)
    measurements.save(conn, "a", bed["id"], result(82), False, "phone")
    assert not insights.door_comparison(conn, "a", bed["id"])["available"]
    measurements.save(conn, "a", bed["id"], result(70, Verdict.BELOW_TARGET), True, "phone")
    found = insights.door_comparison(conn, "a", bed["id"])
    assert found["door_loss_db"] == 12 and found["verdict_closed"] == "below_target"
    assert found["uncertainty_db"] == 2.1
    measurements.save(conn, "a", bed["id"], result(70), True, "other")
    assert insights.door_comparison(conn, "a", bed["id"])["uncertainty_db"] == 3.5


def test_trend_flags_a_drop_and_ignores_other_door_state(conn):
    bed = room(conn)
    measurements.save(conn, "a", bed["id"], result(85), False, "p")
    measurements.save(conn, "a", bed["id"], result(60), True, "p")
    assert not insights.trend(conn, "a", bed["id"])["available"]
    measurements.save(conn, "a", bed["id"], result(78), False, "p")
    found = insights.trend(conn, "a", bed["id"])
    assert found["change_db"] == -7 and found["dropped"]


def test_rooms_ranked_by_need(conn):
    good, bad = room(conn, "good"), room(conn, "bad")
    room(conn, "untested")
    room(conn, "kitchen", bedroom=False)
    measurements.save(conn, "a", good["id"], result(), False)
    measurements.save(conn, "a", bad["id"], result(60, Verdict.BELOW_TARGET), False)
    ranked = insights.rank_rooms(conn, "a", good["home_id"])
    assert [r["name"] for r in ranked] == ["bad", "untested", "good", "kitchen"]


def test_retest_reminders(conn):
    tested = room(conn, "tested")
    room(conn, "never")
    now = datetime.now(UTC)
    measurements.save(conn, "a", tested["id"], result(), False)
    assert [d["room"] for d in insights.reminders(conn, "a", 30, now)] == ["never"]
    later = insights.reminders(conn, "a", 30, now + timedelta(days=31))
    assert {d["room"] for d in later} == {"never", "tested"}


def test_devices_recalibrate_and_delete(conn):
    first = devices.save(conn, "a", "phone", from_reference(-20, 78))
    second = devices.save(conn, "a", "phone", from_reference(-20, 80))
    assert first.id == second.id and second.calibration.offset_db == 100
    with pytest.raises(NotFound):
        devices.get(conn, "b", first.id)
    devices.delete(conn, "a", first.id)
    assert devices.list_all(conn, "a") == []


def test_export_and_erase_only_own_data(conn):
    bed = room(conn)
    measurements.save(conn, "a", bed["id"], result(), False)
    devices.save(conn, "a", "phone", from_reference(-20, 78))
    room(conn, owner="b")
    exported = privacy.export_all(conn, "a")
    assert len(exported["homes"][0]["rooms"][0]["measurements"]) == 1
    assert privacy.delete_all(conn, "a") == {"homes": 1, "devices": 1}
    assert privacy.export_all(conn, "a") == {"homes": [], "devices": []}
    assert homes.list_homes(conn, "b")
    assert conn.execute("SELECT COUNT(*) FROM measurements").fetchone()[0] == 0


def test_foreign_keys_enforced(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO rooms (home_id, name) VALUES (999, 'x')")
