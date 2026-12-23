"""Recording problems, reported as "code: explanation" strings."""

import numpy as np

from pillowtest.audio.levels import rms_dbfs
from pillowtest.domain.models import AlarmPattern, Detection, Levels, Signal

MIN_SECONDS = 8.0


def check_quality(sig: Signal, detection: Detection, levels: Levels) -> tuple[str, ...]:
    found = []
    if levels.clipped_fraction > 0.001:
        found.append("clipping: the recording is overloaded, so levels read too low")
    if sig.duration < MIN_SECONDS:
        found.append(f"too_short: record at least {MIN_SECONDS:g} seconds")
    if levels.peak_dbfs < -40 or rms_dbfs(sig.samples) < -60:
        found.append("too_quiet: the recording level is very low")
    if abs(float(np.mean(sig.samples))) > 0.02:
        found.append("dc_offset: the microphone signal is off center")
    if _has_muted_stretches(sig):
        found.append("noise_suppression: parts are digitally silent, turn off noise suppression")
    if _alarm_fades(sig, detection):
        found.append("level_fading: the alarm gets quieter over time, possible phone processing")
    if detection.pattern == AlarmPattern.CONTINUOUS:
        found.append("no_quiet_gap: ambient level is estimated from other frequencies")
    elif detection.pattern != AlarmPattern.NONE and levels.snr_db < 6:
        found.append("low_snr: background noise is close to the alarm level")
    return tuple(found)


def _has_muted_stretches(sig: Signal) -> bool:
    """Real microphones always have some noise, so runs of near-zero mean gating."""
    step = max(1, int(0.05 * sig.sample_rate))
    count = len(sig.samples) // step
    if count == 0:
        return False
    blocks = sig.samples[: count * step].reshape(count, step)
    muted = np.max(np.abs(blocks), axis=1) <= 1.5 / 32768
    return bool(0.02 < muted.mean() < 0.98)


def _alarm_fades(sig: Signal, detection: Detection) -> bool:
    rate = sig.sample_rate
    bursts = [b for b in detection.bursts if b.end - b.start >= 0.05]
    if detection.pattern == AlarmPattern.CONTINUOUS:
        parts = np.array_split(sig.samples, 4)
    elif len(bursts) >= 4:
        parts = [sig.samples[int(b.start * rate) : int(b.end * rate)] for b in bursts]
    else:
        return False
    return rms_dbfs(parts[0]) - rms_dbfs(parts[-1]) > 6
