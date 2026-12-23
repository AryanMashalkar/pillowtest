"""Per-frame tone frequency and prominence inside a search band."""

from dataclasses import dataclass

import numpy as np

from pillowtest.detection.spectrogram import Spectrogram

_REFERENCE_HZ = 600.0
_EXCLUDE_HZ = 100.0


@dataclass(frozen=True)
class Track:
    freq: np.ndarray  # peak frequency per frame, interpolated
    power_db: np.ndarray
    prominence_db: np.ndarray  # peak over the median of neighboring bins


def track_tone(spec: Spectrogram, low_hz: float, high_hz: float) -> Track:
    lo, hi = int(np.floor(low_hz / spec.bin_hz)), int(np.ceil(high_hz / spec.bin_hz))
    peak = lo + np.argmax(spec.power[:, lo : hi + 1], axis=1)
    rows = np.arange(len(peak))
    left, mid, right = (10 * np.log10(spec.power[rows, peak + d] + 1e-20) for d in (-1, 0, 1))
    curve = left - 2 * mid + right
    shift = np.where(np.abs(curve) > 1e-9, 0.5 * (left - right) / np.where(curve, curve, 1), 0)
    freq = (peak + np.clip(shift, -0.5, 0.5)) * spec.bin_hz

    center = (low_hz + high_hz) / 2
    bins = np.arange(spec.power.shape[1]) * spec.bin_hz
    near = (np.abs(bins - center) <= _REFERENCE_HZ) & (
        (bins < low_hz - _EXCLUDE_HZ / 2) | (bins > high_hz + _EXCLUDE_HZ / 2)
    )
    floor = np.median(spec.power[:, near], axis=1)
    return Track(freq, mid, mid - 10 * np.log10(floor + 1e-20))


def dominant_frequency(track: Track, min_prominence_db: float = 14.0) -> float | None:
    """Frequency carrying the most energy among clearly tonal frames."""
    tonal = (track.prominence_db >= min_prominence_db) & (track.power_db > -60)
    if np.count_nonzero(tonal) < 3:
        return None
    freqs = track.freq[tonal]
    weights = 10 ** (track.power_db[tonal] / 10)
    bins = np.round(freqs / 20).astype(int)
    totals = np.bincount(bins - bins.min(), weights)
    best = bins.min() + int(np.argmax(totals))
    close = np.abs(bins - best) <= 1
    return float(np.average(freqs[close], weights=weights[close]))
