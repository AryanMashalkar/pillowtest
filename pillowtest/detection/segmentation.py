"""Turn a narrow-band envelope into on/off bursts."""

import numpy as np

from pillowtest.detection.tracking import Track
from pillowtest.domain.models import Burst

ENTER_DROP = 8.0  # dB below the loud-frame level
_STAY_EXTRA = 3.0  # hysteresis below the entry level
_ENTER_PROMINENCE, _STAY_PROMINENCE = 11.0, 8.0
_MERGE_GAP_S = 0.035
_MIN_BURST_S = 0.025


def active_frames(track: Track, percentile: float, drop: float = ENTER_DROP) -> np.ndarray:
    """Hysteresis threshold below the loud level, taken at a percentile of tonal frames."""
    tonal = track.prominence_db >= _ENTER_PROMINENCE
    if not tonal.any():
        return np.zeros(len(tonal), dtype=bool)
    loud = np.percentile(track.power_db[tonal], percentile)
    enter = tonal & (track.power_db >= loud - drop)
    stay = (track.prominence_db >= _STAY_PROMINENCE) & (track.power_db >= loud - drop - _STAY_EXTRA)
    edges = np.flatnonzero(np.diff(np.r_[False, stay, False].astype(int)))
    active = np.zeros(len(tonal), dtype=bool)
    for start, end in zip(edges[::2], edges[1::2], strict=True):
        if enter[start:end].any():
            active[start:end] = True
    return active


def consistent_bursts(
    bursts: tuple[Burst, ...], track: Track, freq_hz: float, hop_s: float,
    drop: float = ENTER_DROP,
) -> tuple[Burst, ...]:
    """Drop blips whose pitch or level does not match the main tone (speech, clatter)."""
    if not bursts:
        return bursts
    spans = [slice(round(b.start / hop_s), max(round(b.end / hop_s), 1)) for b in bursts]
    levels = np.array([np.median(track.power_db[s]) for s in spans])
    lengths = np.array([b.end - b.start for b in bursts])
    order = np.argsort(levels)[::-1]
    # Level of the loud bursts, weighted by length so that short spikes count little.
    covered = np.cumsum(lengths[order]) / lengths.sum()
    typical = levels[order][np.searchsorted(covered, 0.3)]
    keep = []
    for burst, span, level in zip(bursts, spans, levels, strict=True):
        freqs = track.freq[span]
        steady = abs(np.median(freqs) - freq_hz) <= 30 and np.subtract(
            *np.percentile(freqs, [80, 20])
        ) <= 45
        # A wider entry threshold also tolerates weaker bursts.
        if steady and level >= typical - max(6.0, drop - 4):
            keep.append(burst)
    return tuple(keep)


def to_bursts(active: np.ndarray, hop_s: float, duration: float) -> tuple[Burst, ...]:
    edges = np.flatnonzero(np.diff(np.r_[False, active, False].astype(int)))
    merged: list[list[float]] = []
    for start, end in zip(edges[::2] * hop_s, edges[1::2] * hop_s, strict=True):
        if merged and start - merged[-1][1] <= _MERGE_GAP_S:
            merged[-1][1] = end
        else:
            merged.append([start, end])
    return tuple(
        Burst(float(a), float(min(b, duration))) for a, b in merged if b - a >= _MIN_BURST_S
    )
