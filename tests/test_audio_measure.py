import numpy as np
import pytest

from pillowtest.audio.bands import band_levels
from pillowtest.audio.levels import peak_dbfs, percentile_levels, rms_dbfs
from pillowtest.audio.weighting import a_weighting_db, apply_weighting, c_weighting_db

# IEC 61672-1 table: nominal frequency, exact band number, A dB, C dB
TABLE = [
    (31.5, -15, -39.4, -3.0),
    (63, -12, -26.2, -0.8),
    (125, -9, -16.1, -0.2),
    (250, -6, -8.6, 0.0),
    (500, -3, -3.2, 0.0),
    (1000, 0, 0.0, 0.0),
    (2000, 3, 1.2, -0.2),
    (4000, 6, 1.0, -0.8),
    (8000, 9, -1.1, -3.0),
    (16000, 12, -6.6, -8.5),
]


def sine(freq, rate=48000, seconds=1.0, amp=1.0):
    return amp * np.sin(2 * np.pi * freq * np.arange(int(rate * seconds)) / rate)


@pytest.mark.parametrize("nominal,n,a,c", TABLE)
def test_weighting_table(nominal, n, a, c):
    exact = 1000 * 10 ** (n / 10)
    assert a_weighting_db(exact) == pytest.approx(a, abs=0.06)
    assert c_weighting_db(exact) == pytest.approx(c, abs=0.06)


def test_apply_weighting_on_tone():
    tone = sine(100)
    gain = rms_dbfs(apply_weighting(tone, 48000)[4800:-4800]) - rms_dbfs(tone)
    assert gain == pytest.approx(-19.1, abs=0.2)


def test_levels():
    tone = sine(1000, amp=0.5)
    assert rms_dbfs(tone) == pytest.approx(-9.03, abs=0.01)
    assert peak_dbfs(tone) == pytest.approx(-6.02, abs=0.01)
    assert rms_dbfs(np.zeros(10)) == -120


def test_percentile_levels():
    x = np.r_[sine(1000, amp=0.01, seconds=9), sine(1000, amp=0.5, seconds=1)]
    levels = percentile_levels(x, 48000, percentiles=(5, 90))
    assert levels[5] > levels[90] + 20


@pytest.mark.parametrize("fraction,center", [(1, 1000.0), (3, 3162.28)])
def test_band_levels(fraction, center):
    bands = band_levels(sine(center, amp=0.5), 48000, fraction)
    loudest = max(bands, key=bands.get)
    assert loudest == pytest.approx(center, rel=0.01)
    assert bands[loudest] == pytest.approx(-9.03, abs=0.1)


def test_bands_stop_below_nyquist():
    assert max(band_levels(sine(100, rate=8000), 8000)) < 3000
