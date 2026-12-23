"""Synthetic alarm recordings. Everything here is artificial, not real room audio."""

import numpy as np

from pillowtest.domain.models import AlarmPattern, Signal
from pillowtest.sim.noise import make_noise
from pillowtest.sim.schedule import burst_schedule
from pillowtest.sim.tone import Attenuation, alarm_tone

_RAMP_S = 0.003


def synth_alarm(
    pattern: AlarmPattern,
    freq_hz: float = 3100.0,
    seconds: float = 12.0,
    sample_rate: int = 44100,
    level_dbfs: float = -12.0,
    noise_dbfs: float | None = None,
    attenuation_db: Attenuation = 0.0,
    seed: int = 0,
    *,
    noise_type: str = "white",
    start: float = 0.5,
) -> Signal:
    """level_dbfs is the tone RMS during bursts at the source; noise_dbfs is the noise RMS."""
    rng = np.random.default_rng(seed)
    count = round(seconds * sample_rate)
    phase = rng.uniform(0, 2 * np.pi)
    tone = alarm_tone(freq_hz, count, sample_rate, level_dbfs, attenuation_db, phase)
    samples = tone * _envelope(pattern, seconds, count, sample_rate, start)
    if noise_dbfs is not None:
        samples = samples + make_noise(noise_type, count, sample_rate, noise_dbfs, rng)
    return Signal(np.clip(samples, -1, 1), sample_rate)


def _envelope(
    pattern: AlarmPattern, seconds: float, count: int, sample_rate: int, start: float
) -> np.ndarray:
    env = np.zeros(count)
    ramp = max(1, int(_RAMP_S * sample_rate))
    for burst in burst_schedule(pattern, seconds, start):
        a, b = round(burst.start * sample_rate), round(burst.end * sample_rate)
        size = min(b, count) - a
        edge = np.minimum(1.0, np.minimum(np.arange(size), np.arange(size)[::-1]) / ramp)
        env[a : a + size] = edge
    return env
