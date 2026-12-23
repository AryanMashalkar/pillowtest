"""A-weighted levels during alarm bursts and between them."""

import numpy as np

from pillowtest.audio.levels import peak_dbfs, power_db, rms_dbfs
from pillowtest.audio.wavio import CLIP_LEVEL
from pillowtest.audio.weighting import apply_weighting
from pillowtest.domain.models import AlarmPattern, Detection, Levels, Signal

_TRIM_S = 0.012  # skip burst edges
_GUARD_S = 0.12  # skip echoes right after a burst


def clipped_fraction(samples: np.ndarray) -> float:
    return float(np.mean(np.abs(samples) >= CLIP_LEVEL))


def measure(sig: Signal, detection: Detection) -> Levels:
    """Without a detected alarm, both levels are the level of the whole recording."""
    rate = sig.sample_rate
    weighted = apply_weighting(sig.samples, rate, "A")
    alarm = ambient = rms_dbfs(weighted)
    clipped = max(sig.channel_clipped_fraction, clipped_fraction(sig.samples))
    if detection.pattern != AlarmPattern.NONE:
        parts = []
        during = np.zeros(len(weighted), dtype=bool)
        between = np.ones(len(weighted), dtype=bool)
        for burst in detection.bursts:
            trim = min(_TRIM_S, (burst.end - burst.start) / 4)
            span = slice(int((burst.start + trim) * rate), int((burst.end - trim) * rate))
            during[span] = True
            parts.append(weighted[span])
            between[max(0, int((burst.start - 0.03) * rate)) : int((burst.end + _GUARD_S) * rate)] = 0
        # Silence around the alarm must not dilute the share of clipped samples.
        clipped = max(clipped, clipped_fraction(sig.samples[during]))
        if detection.pattern == AlarmPattern.CONTINUOUS:
            parts = np.array_split(weighted[during], max(1, int(during.sum()) // rate))
        # The median burst: one door slam on top of a beep must not raise the level.
        alarm = float(np.median([rms_dbfs(part) for part in parts if len(part)]))
        if detection.pattern != AlarmPattern.CONTINUOUS and between.sum() >= rate // 4:
            ambient = rms_dbfs(weighted[between])
        else:
            ambient = off_tone_level(weighted, rate, detection.frequency_hz)
        alarm = remove_background(alarm, ambient)
    return Levels(alarm, ambient, peak_dbfs(sig.samples), clipped)


def remove_background(total_db: float, background_db: float) -> float:
    """Energy-subtract the background when the total stands at least 3 dB above it."""
    if total_db - background_db < 3.0:
        return total_db
    return float(power_db(10 ** (total_db / 10) - 10 ** (background_db / 10)))


def off_tone_level(weighted: np.ndarray, rate: int, freq_hz: float) -> float:
    """Ambient estimate with the alarm frequencies removed (no quiet gap to measure)."""
    spectrum = np.fft.rfft(weighted)
    freqs = np.fft.rfftfreq(len(weighted), 1 / rate)
    orders = range(1, 16, 2) if freq_hz < 1000 else (1, 2, 3)
    for order in orders:
        spectrum[np.abs(freqs - order * freq_hz) < 120] = 0
    return rms_dbfs(np.fft.irfft(spectrum, len(weighted)))
