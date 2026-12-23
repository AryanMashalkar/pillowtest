"""Alarm tone generation with per-frequency room attenuation."""

from collections.abc import Callable, Mapping

import numpy as np

Attenuation = float | Mapping[float, float] | Callable[[float], float]

SQUARE_BELOW_HZ = 1000.0  # low-frequency alarms use a square wave


def attenuation_at(attenuation: Attenuation, freq_hz: float) -> float:
    """Loss in dB at one frequency. A mapping is interpolated on a log-frequency axis."""
    if callable(attenuation):
        return float(attenuation(freq_hz))
    if isinstance(attenuation, Mapping):
        points = sorted(attenuation.items())
        return float(
            np.interp(np.log(freq_hz), np.log([f for f, _ in points]), [d for _, d in points])
        )
    return float(attenuation)


def alarm_tone(
    freq_hz: float,
    count: int,
    sample_rate: int,
    level_dbfs: float,
    attenuation: Attenuation = 0.0,
    phase: float = 0.0,
) -> np.ndarray:
    """Steady tone whose RMS before attenuation is level_dbfs."""
    t = np.arange(count) / sample_rate
    if freq_hz < SQUARE_BELOW_HZ:
        orders = np.arange(1, int(0.45 * sample_rate / freq_hz) + 1, 2)
        amplitudes = 1 / orders
    else:
        orders, amplitudes = np.array([1]), np.array([1.0])
    scale = 10 ** (level_dbfs / 20) / np.sqrt(np.sum(amplitudes**2) / 2)
    out = np.zeros(count)
    for order, amplitude in zip(orders, amplitudes, strict=True):
        loss = attenuation_at(attenuation, freq_hz * order)
        out += amplitude * 10 ** (-loss / 20) * np.sin(order * (2 * np.pi * freq_hz * t + phase))
    return scale * out
