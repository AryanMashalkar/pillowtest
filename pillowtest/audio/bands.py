"""Octave and third-octave band levels (base-10 bands, FFT binning)."""

import numpy as np
from scipy import fft

from pillowtest.audio.levels import power_db


def band_centers(fraction: int, low: float = 31.5, high: float = 16000.0) -> list[float]:
    """Exact IEC 61260 mid-band frequencies for 1/1 (fraction=1) or 1/3 octave."""
    if fraction not in (1, 3):
        raise ValueError("fraction must be 1 or 3")
    step = 3 // fraction
    first = round(10 * np.log10(low / 1000))
    last = round(10 * np.log10(high / 1000))
    return [float(1000 * 10 ** (n / 10)) for n in range(first, last + 1) if n % step == 0]


def band_levels(samples: np.ndarray, sample_rate: int, fraction: int = 1) -> dict[float, float]:
    """Return {center Hz: dBFS} for every band that lies fully below Nyquist."""
    spectrum = fft.rfft(samples)
    freqs = fft.rfftfreq(len(samples), 1 / sample_rate)
    power = 2 * np.abs(spectrum) ** 2 / len(samples) ** 2
    power[0] /= 2
    if len(samples) % 2 == 0:
        power[-1] /= 2
    half = 10 ** (3 / (20 * fraction))
    result = {}
    for center in band_centers(fraction):
        low, high = center / half, center * half
        if high > sample_rate / 2:
            break
        inside = (freqs >= low) & (freqs < high)
        result[center] = float(power_db(power[inside].sum()))
    return result
