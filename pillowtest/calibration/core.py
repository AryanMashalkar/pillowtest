"""Turn a reference sound level meter reading into a dBFS to dBA offset."""

import math
import statistics

from pillowtest.calibration.errors import InvalidInput
from pillowtest.domain.models import AlarmPattern, Analysis, Calibration, Levels

UNCALIBRATED = Calibration(offset_db=0.0, uncertainty_db=float("inf"), method="none")

# Assumed (not certified) error of the reference reading, in dB.
METER_UNCERTAINTY_DB = {"class1": 1.0, "class2": 1.5, "phone_app": 5.0}
PHONE_REPEAT_DB = 1.5
METER_RANGE_DBA = (30.0, 130.0)
MIN_SNR_DB = 10.0
MAX_CLIPPED = 0.001
MIN_CONFIDENCE = 0.5
# Assumed plausible dBA at digital full scale; outside it the pair cannot belong together.
OFFSET_RANGE_DB = (60.0, 160.0)


def _check(measured_dbfs_a: float, meter_dba: float) -> None:
    if not math.isfinite(measured_dbfs_a) or not -120.0 <= measured_dbfs_a <= 3.0:
        raise InvalidInput("Recorded level must be between -120 and 3 dBFS.")
    low, high = METER_RANGE_DBA
    if not math.isfinite(meter_dba) or not low <= meter_dba <= high:
        raise InvalidInput(f"Meter reading must be between {low:.0f} and {high:.0f} dBA.")


def _check_offset(offset_db: float) -> None:
    low, high = OFFSET_RANGE_DB
    if not low <= offset_db <= high:
        raise InvalidInput(
            "The meter reading does not match the recorded level. "
            "Use a reading taken during that same recording."
        )


def _meter_error(meter_class: str) -> float:
    if meter_class not in METER_UNCERTAINTY_DB:
        raise InvalidInput(f"Meter class must be one of {sorted(METER_UNCERTAINTY_DB)}.")
    return METER_UNCERTAINTY_DB[meter_class]


def from_reference(
    measured_dbfs_a: float, meter_dba: float, meter_class: str = "class2"
) -> Calibration:
    """Calibrate from one simultaneous phone recording and meter reading."""
    _check(measured_dbfs_a, meter_dba)
    _check_offset(meter_dba - measured_dbfs_a)
    uncertainty = math.hypot(_meter_error(meter_class), PHONE_REPEAT_DB)
    return Calibration(round(meter_dba - measured_dbfs_a, 2), round(uncertainty, 2), "reference_meter")


def from_readings(
    readings: list[tuple[float, float]], meter_class: str = "class2"
) -> Calibration:
    """Average several (dBFS(A), meter dBA) pairs; disagreement widens the uncertainty."""
    if not 1 <= len(readings) <= 20:
        raise InvalidInput("Give between 1 and 20 readings.")
    for measured, meter in readings:
        _check(measured, meter)
    offsets = [meter - measured for measured, meter in readings]
    for offset in offsets:
        _check_offset(offset)
    spread = statistics.stdev(offsets) if len(offsets) > 1 else PHONE_REPEAT_DB
    repeat = spread / math.sqrt(len(offsets))
    uncertainty = math.hypot(_meter_error(meter_class), max(repeat, 0.5))
    return Calibration(
        round(statistics.fmean(offsets), 2), round(uncertainty, 2), "reference_meter"
    )


def from_levels(levels: Levels, meter_dba: float, meter_class: str = "class2") -> Calibration:
    """Calibrate from an analyzed recording, refusing recordings unfit for the job."""
    if levels.clipped_fraction > MAX_CLIPPED:
        raise InvalidInput("Recording is clipped; move the phone further away and record again.")
    if levels.snr_db < MIN_SNR_DB:
        raise InvalidInput("Reference sound is too close to the background noise.")
    return from_reference(levels.alarm_dbfs_a, meter_dba, meter_class)


def from_analysis(
    analysis: Analysis, meter_dba: float, meter_class: str = "class2"
) -> Calibration:
    """Like from_levels, but only for a recording that clearly holds an unprocessed alarm."""
    detection = analysis.detection
    if (
        detection.pattern in (AlarmPattern.NONE, AlarmPattern.CHIRP)
        or detection.confidence < MIN_CONFIDENCE
    ):
        raise InvalidInput("No alarm was clearly heard; record the whole alarm test.")
    codes = {warning.split(":")[0] for warning in analysis.warnings}
    if codes & {"too_short", "noise_suppression", "level_fading"}:
        raise InvalidInput("Recording is too short or processed by the phone; record again.")
    return from_levels(analysis.levels, meter_dba, meter_class)
