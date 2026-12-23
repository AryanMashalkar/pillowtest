"""IEC 61672-1 frequency weighting (A and C), applied in the frequency domain."""

import numpy as np
from scipy import fft

_F1, _F2, _F3, _F4 = 20.598997, 107.65265, 737.86223, 12194.217


def a_weighting_db(freq_hz: np.ndarray | float) -> np.ndarray:
    f2 = np.square(np.asarray(freq_hz, dtype=float))
    num = _F4**2 * f2**2
    den = (f2 + _F1**2) * np.sqrt((f2 + _F2**2) * (f2 + _F3**2)) * (f2 + _F4**2)
    with np.errstate(divide="ignore"):
        return 20 * np.log10(num / den) + 2.0


def c_weighting_db(freq_hz: np.ndarray | float) -> np.ndarray:
    f2 = np.square(np.asarray(freq_hz, dtype=float))
    ratio = _F4**2 * f2 / ((f2 + _F1**2) * (f2 + _F4**2))
    with np.errstate(divide="ignore"):
        return 20 * np.log10(ratio) + 0.062


def apply_weighting(samples: np.ndarray, sample_rate: int, kind: str = "A") -> np.ndarray:
    """Return the weighted waveform (zero phase, same length)."""
    curve = {"A": a_weighting_db, "C": c_weighting_db}[kind]
    size = fft.next_fast_len(len(samples) + sample_rate // 2, real=True)
    spectrum = fft.rfft(samples, size)
    gain = 10 ** (curve(fft.rfftfreq(size, 1 / sample_rate)) / 20)
    return fft.irfft(spectrum * gain, size)[: len(samples)]
