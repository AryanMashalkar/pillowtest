"""Filter a recording to suggest how an older or impaired ear would receive it.

Only frequency-dependent attenuation is modelled; loudness recruitment and distortion are not.
"""

import numpy as np

from pillowtest.domain.models import Signal
from pillowtest.hearing import iso7029
from pillowtest.hearing.profile import SleeperProfile


def loss_curve_db(sleeper: SleeperProfile, freqs_hz: np.ndarray) -> np.ndarray:
    if not sleeper.audiogram:
        return iso7029.deviation_curve(sleeper.age, sleeper.sex, freqs_hz)
    freqs, levels = zip(*sorted(sleeper.audiogram), strict=True)
    clipped = np.clip(freqs_hz, freqs[0], freqs[-1])
    return np.maximum(np.interp(np.log(clipped), np.log(freqs), levels), 0.0)


def simulate(sig: Signal, sleeper: SleeperProfile) -> Signal:
    size = len(sig.samples)
    if size == 0:
        return sig
    # Zero padding stops the filter wrapping the end of the clip onto its start.
    padded = 2 * size
    spectrum = np.fft.rfft(sig.samples, padded)
    freqs = np.fft.rfftfreq(padded, 1 / sig.sample_rate)
    gain = 10 ** (-loss_curve_db(sleeper, np.maximum(freqs, 1.0)) / 20)
    filtered = np.fft.irfft(spectrum * gain, padded)[:size]
    return Signal(np.clip(filtered, -1.0, 1.0), sig.sample_rate)
