"""Saved per-device calibrations and how they age."""

from dataclasses import dataclass, replace
from datetime import datetime

from pillowtest.domain.models import Calibration

STALE_AFTER_DAYS = 180
STALE_EXTRA_DB = 1.0


@dataclass(frozen=True)
class DeviceProfile:
    id: int
    name: str
    calibration: Calibration
    created_at: datetime

    def age_days(self, now: datetime) -> int:
        return max(0, (now - self.created_at).days)

    def is_stale(self, now: datetime) -> bool:
        return self.age_days(now) > STALE_AFTER_DAYS

    def effective_calibration(self, now: datetime) -> Calibration:
        """Old calibrations get a wider uncertainty band."""
        if not self.is_stale(now):
            return self.calibration
        wider = self.calibration.uncertainty_db + STALE_EXTRA_DB
        return replace(self.calibration, uncertainty_db=round(wider, 2))
