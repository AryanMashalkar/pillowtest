"""Compare a recording with the sleeping-area target."""

import math
from dataclasses import replace

from pillowtest.assessment.recommend import recommend
from pillowtest.assessment.target import sleeping_area_target
from pillowtest.assessment.types import Assessment
from pillowtest.assessment.warnings import context_warnings
from pillowtest.calibration.core import MAX_CLIPPED, MIN_CONFIDENCE
from pillowtest.calibration.errors import InvalidInput
from pillowtest.domain.models import AlarmPattern, Analysis, Calibration, Verdict
from pillowtest.hearing.audibility import audibility_margin_db, threshold_at
from pillowtest.hearing.profile import SleeperProfile

# Assumed spread from phone placement and orientation, combined with the calibration error.
PLACEMENT_UNCERTAINTY_DB = 1.5
MIN_SNR_DB = 6.0


def _blocker(analysis: Analysis, calibration: Calibration) -> str | None:
    """Why no verdict can be given, or None."""
    detection, levels = analysis.detection, analysis.levels
    if detection.pattern == AlarmPattern.NONE:
        return "No alarm was detected in the recording."
    if detection.pattern == AlarmPattern.CHIRP:
        return "Only a chirp was heard, not the alarm signal. Press and hold the test button."
    if any(w.startswith("too_short:") for w in analysis.warnings):
        return "The recording is too short to judge. Record the whole alarm test."
    if detection.confidence < MIN_CONFIDENCE:
        return "The alarm pattern was too uncertain to judge."
    if levels.clipped_fraction > MAX_CLIPPED:
        return "The recording is clipped, so the true level is unknown."
    if calibration.method == "none":
        return "The phone is not calibrated, so sound pressure is unknown."
    if levels.snr_db < MIN_SNR_DB:
        return "The alarm is too close to the background noise to measure."
    return None


def _judge(margin: float, uncertainty: float) -> tuple[Verdict, str]:
    if margin >= uncertainty:
        return Verdict.MEETS_TARGET, "The level is above the target by more than the uncertainty."
    if margin <= -uncertainty:
        return Verdict.BELOW_TARGET, "The level is below the target by more than the uncertainty."
    return Verdict.BORDERLINE, "The target lies inside the measurement uncertainty."


def _doubt(analysis: Analysis, quiet_ambient_dba: float | None) -> str | None:
    """Why a level that looks high enough cannot be trusted, or None."""
    codes = {warning.split(":")[0] for warning in analysis.warnings}
    if codes & {"noise_suppression", "level_fading"}:
        return "The phone appears to have processed the sound, so a high level is not trusted."
    if analysis.detection.pattern == AlarmPattern.CONTINUOUS and quiet_ambient_dba is None:
        return (
            "A steady tone leaves no gap to measure the background. "
            "Measure the quiet room and give quiet_ambient_dba."
        )
    return None


def assess(
    analysis: Analysis,
    calibration: Calibration,
    sleeper: SleeperProfile | None,
    *,
    quiet_ambient_dba: float | None = None,
    max_ambient_dba: float | None = None,
    measured_door_closed: bool | None = None,
) -> Assessment:
    """Verdict for one recording. The optional values refine the background and context."""
    for value in (quiet_ambient_dba, max_ambient_dba):
        if value is not None and not (math.isfinite(value) and 0 <= value <= 130):
            raise InvalidInput("Background levels must be between 0 and 130 dBA.")
    detection = analysis.detection
    result = Assessment(
        verdict=Verdict.INCONCLUSIVE,
        reason="",
        pattern=detection.pattern,
        frequency_hz=detection.frequency_hz,
        warnings=analysis.warnings
        + context_warnings(analysis, sleeper, quiet_ambient_dba, measured_door_closed),
    )
    blocker = _blocker(analysis, calibration)
    if blocker:
        result = replace(result, reason=blocker)
    else:
        level = analysis.levels.alarm_dbfs_a + calibration.offset_db
        ambient = quiet_ambient_dba
        if ambient is None:
            ambient = analysis.levels.ambient_dbfs_a + calibration.offset_db
        target = sleeping_area_target(ambient, max_ambient_dba)
        margin = level - target.dba
        uncertainty = math.hypot(calibration.uncertainty_db, PLACEMENT_UNCERTAINTY_DB)
        verdict, reason = _judge(margin, uncertainty)
        doubt = _doubt(analysis, quiet_ambient_dba)
        if verdict == Verdict.MEETS_TARGET and doubt:
            verdict, reason = Verdict.INCONCLUSIVE, doubt
        result = replace(
            result,
            verdict=verdict,
            reason=reason,
            level_dba=round(level, 1),
            ambient_dba=round(ambient, 1),
            target_dba=target.dba,
            target_basis=target.basis,
            margin_db=round(margin, 1),
            uncertainty_db=round(uncertainty, 1),
            calibration_offset_db=calibration.offset_db,
        )
        if sleeper and detection.frequency_hz:
            freq = detection.frequency_hz
            result = replace(
                result,
                audibility_margin_db=audibility_margin_db(level, freq, sleeper),
                threshold_approximate=threshold_at(sleeper, freq).approximate,
            )
    return replace(result, recommendations=recommend(result, sleeper))
