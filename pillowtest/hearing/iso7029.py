"""Median age-related hearing threshold deviation, ISO 7029:2017.

dH = a * (age - 18) ** b, ages 18 to 80. Coefficients from Table 1 of the standard's
public sample: https://cdn.standards.iteh.ai/samples/42916/
a2207a1a6c474475a6db216c9a44983c/ISO-7029-2017.pdf
"""

import numpy as np

FREQUENCIES = (125, 250, 500, 750, 1000, 1500, 2000, 3000, 4000, 6000, 8000)
_A_MALE = (2.50e-6, 1.39e-4, 4.59e-4, 5.70e-4, 7.02e-4, 1.09e-3, 1.56e-3, 2.54e-3, 3.40e-3,
           4.53e-3, 5.06e-3)
_B_MALE = (3.841, 2.832, 2.537, 2.512, 2.494, 2.446, 2.404, 2.350, 2.325, 2.315, 2.328)
_A_FEMALE = (6.16e-4, 3.98e-4, 2.61e-4, 2.25e-4, 2.21e-4, 2.53e-4, 3.12e-4, 4.88e-4, 7.37e-4,
             1.47e-3, 2.53e-3)
_B_FEMALE = (2.451, 2.568, 2.708, 2.775, 2.805, 2.813, 2.792, 2.728, 2.660, 2.539, 2.439)
_TABLE = {"male": (_A_MALE, _B_MALE), "female": (_A_FEMALE, _B_FEMALE)}

MIN_AGE, MAX_AGE = 18, 80


def _curve(age: float, sex: str) -> np.ndarray:
    alpha, beta = _TABLE[sex]
    years = min(max(age, MIN_AGE), MAX_AGE) - MIN_AGE
    return np.asarray(alpha) * years ** np.asarray(beta)


def deviation_curve(age: float, sex: str, freqs_hz: np.ndarray) -> np.ndarray:
    """Deviation in dB at any frequencies, interpolated on a log frequency axis."""
    if sex in _TABLE:
        table = _curve(age, sex)
    else:
        table = (_curve(age, "male") + _curve(age, "female")) / 2
    freqs = np.clip(freqs_hz, FREQUENCIES[0], FREQUENCIES[-1])
    return np.interp(np.log(freqs), np.log(FREQUENCIES), table)


def median_deviation_db(age: float, sex: str, freq_hz: float) -> float:
    return float(deviation_curve(age, sex, np.array([freq_hz], dtype=float))[0])


def is_approximate(age: float, sex: str, freq_hz: float) -> bool:
    """True when the value is interpolated, clamped or averaged rather than tabulated."""
    return not (MIN_AGE <= age <= MAX_AGE and sex in _TABLE and freq_hz in FREQUENCIES)
