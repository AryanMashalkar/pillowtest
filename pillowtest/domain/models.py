"""Shared contracts between modules. Change only if every user of a type is updated."""

from dataclasses import dataclass, field
from enum import StrEnum

import numpy as np


@dataclass(frozen=True)
class Signal:
    samples: np.ndarray  # mono float64 in [-1, 1]
    sample_rate: int
    channel_clipped_fraction: float = 0.0  # worst channel before downmix

    @property
    def duration(self) -> float:
        return len(self.samples) / self.sample_rate


class AlarmPattern(StrEnum):
    T3 = "t3"  # smoke: 0.5 s on/off x3, then 1.5 s off (ISO 8201)
    T4 = "t4"  # CO: 0.1 s on/off x4, then 5 s off
    CONTINUOUS = "continuous"
    CHIRP = "chirp"  # low-battery chirp, not an alarm
    NONE = "none"


@dataclass(frozen=True)
class Burst:
    start: float
    end: float


@dataclass(frozen=True)
class Detection:
    pattern: AlarmPattern
    confidence: float  # 0..1
    frequency_hz: float | None
    bursts: tuple[Burst, ...] = ()


@dataclass(frozen=True)
class Levels:
    """Digital levels relative to full scale (dBFS). Not sound pressure until calibrated."""

    alarm_dbfs_a: float  # A-weighted level during alarm bursts
    ambient_dbfs_a: float  # A-weighted level between bursts
    peak_dbfs: float
    clipped_fraction: float

    @property
    def snr_db(self) -> float:
        return self.alarm_dbfs_a - self.ambient_dbfs_a


@dataclass(frozen=True)
class Calibration:
    offset_db: float  # dBA = dBFS(A) + offset_db
    uncertainty_db: float
    method: str  # "reference_meter" | "device_default" | "none"


@dataclass(frozen=True)
class Analysis:
    detection: Detection
    levels: Levels
    warnings: tuple[str, ...] = field(default=())


class Verdict(StrEnum):
    # Never "safe": we only compare a reading with a published target.
    MEETS_TARGET = "meets_target"
    BORDERLINE = "borderline"
    BELOW_TARGET = "below_target"
    INCONCLUSIVE = "inconclusive"
