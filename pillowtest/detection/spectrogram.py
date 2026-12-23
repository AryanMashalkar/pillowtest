"""Short-time power spectra at a fixed analysis rate."""

from dataclasses import dataclass
from math import gcd

import numpy as np
from scipy import signal as dsp

from pillowtest.domain.models import Signal

RATE = 12000
WINDOW = 384  # 32 ms
HOP = 120  # 10 ms
NFFT = 1024


@dataclass(frozen=True)
class Spectrogram:
    power: np.ndarray  # frames x bins
    bin_hz: float
    hop_s: float

    def time(self, frame: int) -> float:
        """Center time of a frame."""
        return frame * self.hop_s


def spectrogram(sig: Signal) -> Spectrogram:
    samples = sig.samples - np.mean(sig.samples)
    if sig.sample_rate != RATE:
        common = gcd(RATE, sig.sample_rate)
        samples = dsp.resample_poly(samples, RATE // common, sig.sample_rate // common)
    padded = np.pad(samples, (WINDOW // 2, WINDOW))
    frames = np.lib.stride_tricks.sliding_window_view(padded, WINDOW)[::HOP]
    frames = frames[: len(samples) // HOP + 1]
    power = np.abs(np.fft.rfft(frames * np.hanning(WINDOW), NFFT, axis=1)) ** 2
    return Spectrogram(power, RATE / NFFT, HOP / RATE)
