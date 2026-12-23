import math
from datetime import UTC, datetime, timedelta

import pytest

from pillowtest.calibration.core import (
    UNCALIBRATED,
    from_levels,
    from_readings,
    from_reference,
)
from pillowtest.calibration.errors import InvalidInput
from pillowtest.calibration.profiles import DeviceProfile
from pillowtest.domain.models import Levels


def test_reference_offset():
    cal = from_reference(-20.0, 78.0)
    assert cal.offset_db == 98.0 and cal.method == "reference_meter"
    assert cal.uncertainty_db == pytest.approx(math.hypot(1.5, 1.5), abs=0.01)


def test_uncalibrated_is_marked():
    assert UNCALIBRATED.method == "none" and math.isinf(UNCALIBRATED.uncertainty_db)


@pytest.mark.parametrize("measured,meter", [(5, 70), (-20, 200), (float("nan"), 70)])
def test_bad_readings_rejected(measured, meter):
    with pytest.raises(InvalidInput):
        from_reference(measured, meter)


def test_meter_class_changes_uncertainty():
    assert (from_reference(-20, 78, "class1").uncertainty_db
            < from_reference(-20, 78, "phone_app").uncertainty_db)
    with pytest.raises(InvalidInput):
        from_reference(-20, 78, "guess")


def test_multiple_readings_average_and_disagreement_widens():
    close = from_readings([(-20, 78), (-30, 68.2)])
    apart = from_readings([(-20, 78), (-30, 74)])
    assert close.offset_db == pytest.approx(98.1)
    assert apart.uncertainty_db > close.uncertainty_db
    with pytest.raises(InvalidInput):
        from_readings([])


def test_unfit_recordings_refused():
    with pytest.raises(InvalidInput, match="clipped"):
        from_levels(Levels(-10, -60, 0, 0.05), 80)
    with pytest.raises(InvalidInput, match="background"):
        from_levels(Levels(-40, -45, -20, 0), 60)
    assert from_levels(Levels(-20, -60, -3, 0), 80).offset_db == 100


def test_stale_profile_widens_band():
    created = datetime(2026, 1, 1, tzinfo=UTC)
    profile = DeviceProfile(1, "p", from_reference(-20, 78), created)
    fresh, old = created + timedelta(days=10), created + timedelta(days=200)
    assert not profile.is_stale(fresh) and profile.is_stale(old)
    assert profile.effective_calibration(old).uncertainty_db == pytest.approx(
        profile.calibration.uncertainty_db + 1.0)
