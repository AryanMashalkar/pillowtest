"""Distortions that rooms and phones add to a recording."""

import numpy as np
from scipy import signal as dsp

from pillowtest.domain.models import Signal


def reverberate(sig: Signal, rt60: float, seed: int = 0, wet_db: float = -6.0) -> Signal:
    """Add an exponentially decaying noise tail that falls 60 dB in rt60 seconds."""
    rng = np.random.default_rng(seed)
    count = int(rt60 * sig.sample_rate)
    if count == 0:
        return sig
    t = np.arange(count) / sig.sample_rate
    tail = rng.standard_normal(count) * 10 ** (-3 * t / rt60)
    tail *= 10 ** (wet_db / 20) / np.sqrt(np.sum(tail**2))
    tail[0] += 1.0
    wet = dsp.fftconvolve(sig.samples, tail)[: len(sig.samples)]
    return Signal(np.clip(wet, -1, 1), sig.sample_rate)


def noise_gate(sig: Signal, threshold_dbfs: float = -40.0, window_s: float = 0.02) -> Signal:
    """Mute quiet windows, as phone noise suppression can."""
    step = max(1, int(window_s * sig.sample_rate))
    out = sig.samples.copy()
    for start in range(0, len(out), step):
        block = out[start : start + step]
        if np.sqrt(np.mean(block**2)) < 10 ** (threshold_dbfs / 20):
            block[:] = 0.0
    return Signal(out, sig.sample_rate)


def clip(sig: Signal, gain_db: float) -> Signal:
    return Signal(np.clip(sig.samples * 10 ** (gain_db / 20), -1, 1), sig.sample_rate)


def dc_offset(sig: Signal, offset: float) -> Signal:
    return Signal(np.clip(sig.samples + offset, -1, 1), sig.sample_rate)
