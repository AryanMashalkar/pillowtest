import numpy as np
import pytest

from pillowtest.audio.weighting import a_weighting_db
from pillowtest.calibration.errors import InvalidInput
from pillowtest.domain.models import Signal
from pillowtest.hearing import iso7029
from pillowtest.hearing.audibility import audibility_margin_db, threshold_at
from pillowtest.hearing.profile import SleeperProfile, parse_audiogram
from pillowtest.hearing.simulate import simulate


def test_iso7029_values_from_table():
    # 60-year-old male at 4 kHz: 3.40e-3 * 42 ** 2.325
    assert iso7029.median_deviation_db(60, "male", 4000) == pytest.approx(20.2, abs=0.1)
    assert iso7029.median_deviation_db(18, "female", 4000) == 0
    male = iso7029.median_deviation_db(70, "male", 3000)
    female = iso7029.median_deviation_db(70, "female", 3000)
    assert female < iso7029.median_deviation_db(70, "unspecified", 3000) < male


def test_iso7029_flags_approximations_and_clamps_age():
    assert not iso7029.is_approximate(60, "male", 4000)
    for args in ((90, "male", 4000), (60, "unspecified", 4000), (60, "male", 3100)):
        assert iso7029.is_approximate(*args)
    assert iso7029.median_deviation_db(95, "male", 4000) == iso7029.median_deviation_db(
        80, "male", 4000)


def test_a_weighting():
    assert a_weighting_db(1000) == pytest.approx(0, abs=0.05)
    assert a_weighting_db(500) == pytest.approx(-3.2, abs=0.1)


def test_threshold_prefers_the_audiogram():
    median = threshold_at(SleeperProfile(60, "male"), 4000)
    own = threshold_at(SleeperProfile(60, "male", audiogram=((4000, 50),)), 4000)
    assert median.source == "iso7029_median" and own.source == "audiogram"
    assert own.spl_db == pytest.approx(-3.8 + 50) and not own.approximate


def test_audibility_margin():
    sleeper = SleeperProfile(18, "male")
    # At 1 kHz A-weighting is zero and the reference threshold is 0.8 dB.
    assert audibility_margin_db(60, 1000, sleeper) == pytest.approx(59.2, abs=0.1)


def test_profile_validation_and_loss():
    for bad in ({"age": 0}, {"age": 30, "sex": "x"}, {"age": 30, "audiogram": ((50, 10),)}):
        with pytest.raises(InvalidInput):
            SleeperProfile(**bad)
    assert SleeperProfile(30, audiogram=((3000, 40),)).has_loss
    assert not SleeperProfile(30).has_loss


def test_audiogram_parsing():
    assert parse_audiogram("3000:55,500:20") == ((500, 20), (3000, 55))
    assert parse_audiogram("") == ()
    for bad in ("abc", "500", "500:1,500:2"):
        with pytest.raises(InvalidInput):
            parse_audiogram(bad)


def tone(freq, rate=16000):
    t = np.arange(rate) / rate
    return Signal(0.5 * np.sin(2 * np.pi * freq * t), rate)


def rms(sig):
    return float(np.sqrt(np.mean(sig.samples[1000:-1000] ** 2)))


def test_simulation_attenuates_high_tones_more():
    sleeper = SleeperProfile(75, "male")
    low = rms(simulate(tone(500), sleeper)) / rms(tone(500))
    high = rms(simulate(tone(4000), sleeper)) / rms(tone(4000))
    expected = 10 ** (-iso7029.median_deviation_db(75, "male", 4000) / 20)
    assert high < low and high == pytest.approx(expected, rel=0.1)
    assert len(simulate(tone(500), sleeper).samples) == 16000


def test_simulation_uses_audiogram_and_handles_empty():
    sleeper = SleeperProfile(40, audiogram=((1000, 20),))
    assert rms(simulate(tone(1000), sleeper)) / rms(tone(1000)) == pytest.approx(0.1, rel=0.05)
    empty = Signal(np.array([]), 16000)
    assert simulate(empty, sleeper) is empty
