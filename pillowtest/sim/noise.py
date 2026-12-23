"""Seeded household noise generators, each returned at a requested RMS level."""

import numpy as np
from scipy import signal as dsp


def _white(n: int, rate: int, rng: np.random.Generator) -> np.ndarray:
    return rng.standard_normal(n)


def _pink(n: int, rate: int, rng: np.random.Generator) -> np.ndarray:
    spectrum = np.fft.rfft(rng.standard_normal(n))
    freqs = np.fft.rfftfreq(n, 1 / rate)
    return np.fft.irfft(spectrum / np.sqrt(np.maximum(freqs, 20.0)), n)


def _speech(n: int, rate: int, rng: np.random.Generator) -> np.ndarray:
    """Voiced syllables with wandering pitch, random formants and pauses."""
    out = np.zeros(n)
    pos = 0
    while pos < n:
        length = int(rng.uniform(0.08, 0.3) * rate)
        t = np.arange(length) / rate
        pitch = rng.uniform(90, 250) * (1 + rng.uniform(-0.2, 0.2) * t / t[-1])
        phase = 2 * np.pi * np.cumsum(pitch) / rate
        formants = (rng.uniform(300, 900), rng.uniform(900, 2300), rng.uniform(2300, 3500))
        syllable = np.zeros(length)
        for k in range(1, int(3800 / pitch.max()) + 1):
            gain = sum(1 / (1 + ((k * pitch.mean() - f) / 120) ** 2) for f in formants)
            syllable += gain * np.sin(k * phase)
        syllable *= np.hanning(length)
        syllable += 0.05 * np.std(syllable) * rng.standard_normal(length)
        take = min(length, n - pos)
        out[pos : pos + take] = syllable[:take]
        pos += length + int(rng.uniform(0.02, 0.35) * rate)
    return out


def _tv(n: int, rate: int, rng: np.random.Generator) -> np.ndarray:
    """Speech over short music notes, some of them inside the alarm bands."""
    music = np.zeros(n)
    pos = 0
    while pos < n:
        length = int(rng.uniform(0.1, 0.8) * rate)
        t = np.arange(min(length, n - pos)) / rate
        for freq in rng.uniform(200, 3600, size=3):
            music[pos : pos + len(t)] += np.sin(2 * np.pi * freq * t)
        pos += length
    speech = _speech(n, rate, rng)
    return speech / np.std(speech) + 0.6 * music / np.std(music)


def _fan(n: int, rate: int, rng: np.random.Generator) -> np.ndarray:
    sos = dsp.butter(2, 400, fs=rate, output="sos")
    rumble = dsp.sosfilt(sos, rng.standard_normal(n))
    t = np.arange(n) / rate
    blade = rng.uniform(95, 125)
    hum = sum(np.sin(2 * np.pi * k * blade * t) / k for k in range(1, 7))
    return rumble / np.std(rumble) + 0.5 * hum


def _beeps(n: int, rate: int, rng: np.random.Generator) -> np.ndarray:
    """Appliance beeps (about 2 kHz): a tonal distractor that is not an alarm."""
    t = np.arange(n) / rate
    freq = rng.uniform(1800, 2300)
    gate = (t % 1.0) < 0.5
    return np.sin(2 * np.pi * freq * t) * gate + 0.02 * rng.standard_normal(n)


NOISES = {
    "white": _white,
    "pink": _pink,
    "speech": _speech,
    "tv": _tv,
    "fan": _fan,
    "beeps": _beeps,
}


def make_noise(
    kind: str, count: int, sample_rate: int, level_dbfs: float, rng: np.random.Generator
) -> np.ndarray:
    raw = NOISES[kind](count, sample_rate, rng)
    rms = np.sqrt(np.mean(raw**2))
    return raw * (10 ** (level_dbfs / 20) / rms if rms > 0 else 0.0)
