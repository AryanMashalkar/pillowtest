"""Decibel helpers on digital full scale."""

import numpy as np

FLOOR_DB = -120.0


def power_db(mean_square: np.ndarray | float) -> np.ndarray:
    return 10 * np.log10(np.maximum(mean_square, 10 ** (FLOOR_DB / 10)))


def rms_dbfs(samples: np.ndarray) -> float:
    """RMS level (Leq) relative to a full-scale value of 1.0."""
    if len(samples) == 0:
        return FLOOR_DB
    return float(power_db(np.mean(np.square(samples))))


def peak_dbfs(samples: np.ndarray) -> float:
    peak = float(np.max(np.abs(samples), initial=0.0))
    return float(power_db(peak**2))


def percentile_levels(
    samples: np.ndarray, sample_rate: int, percentiles=(10, 50, 90), window_s: float = 0.125
) -> dict[int, float]:
    """Statistical levels: L90 is the level exceeded 90 percent of the time."""
    step = max(1, int(window_s * sample_rate))
    count = max(1, len(samples) // step)
    levels = [rms_dbfs(samples[i * step : (i + 1) * step]) for i in range(count)]
    return {p: float(np.percentile(levels, 100 - p)) for p in percentiles}
