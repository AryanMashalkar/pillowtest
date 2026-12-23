import numpy as np
import pytest

from pillowtest.audio.weighting import a_weighting_db
from pillowtest.core.errors import InvalidAudio
from pillowtest.detection.analyze import analyze
from pillowtest.domain.models import AlarmPattern as P
from pillowtest.domain.models import Signal
from pillowtest.sim.schedule import burst_schedule
from pillowtest.sim.synth import synth_alarm


@pytest.mark.parametrize(
    "pattern,freq",
    [(P.T3, 3100), (P.T3, 520), (P.T4, 3100), (P.T4, 520), (P.CONTINUOUS, 3100), (P.CHIRP, 3100)],
)
def test_patterns(pattern, freq):
    result = analyze(synth_alarm(pattern, freq, noise_dbfs=-45, seed=11)).detection
    assert result.pattern == pattern
    assert result.frequency_hz == pytest.approx(freq, abs=8)
    assert 0 < result.confidence <= 1


def test_burst_times():
    result = analyze(synth_alarm(P.T3, noise_dbfs=-45)).detection
    truth = burst_schedule(P.T3, 12)
    assert len(result.bursts) == len(truth)
    for got, want in zip(result.bursts, truth, strict=True):
        assert got.start == pytest.approx(want.start, abs=0.03)
        assert got.end == pytest.approx(want.end, abs=0.03)


@pytest.mark.parametrize("rate", [8000, 22050, 48000, 96000])
def test_sample_rates(rate):
    sig = synth_alarm(P.T3, sample_rate=rate, noise_dbfs=-40)
    assert analyze(sig).detection.pattern == P.T3


def test_low_snr_white_noise():
    assert analyze(synth_alarm(P.T3, noise_dbfs=-12, seed=2)).detection.pattern == P.T3


@pytest.mark.parametrize("noise", ["white", "pink", "speech", "tv", "fan", "beeps"])
def test_noise_alone_is_not_an_alarm(noise):
    sig = synth_alarm(P.NONE, noise_dbfs=-20, noise_type=noise, seed=21)
    result = analyze(sig).detection
    assert result.pattern == P.NONE
    assert result.bursts == ()


def test_steady_off_band_tone_is_rejected():
    t = np.arange(12 * 44100) / 44100
    sig = Signal(0.3 * np.sin(2 * np.pi * 1000 * t), 44100)
    assert analyze(sig).detection.pattern == P.NONE


def test_pure_520_sine_is_not_a_square_alarm():
    gate = synth_alarm(P.T3, 3100).samples != 0
    t = np.arange(len(gate)) / 44100
    sig = Signal(0.3 * np.sin(2 * np.pi * 520 * t) * gate, 44100)
    assert analyze(sig).detection.pattern == P.NONE


def test_levels_during_and_between():
    sig = synth_alarm(P.T3, level_dbfs=-20, noise_dbfs=-50, seed=4)
    levels = analyze(sig).levels
    assert levels.alarm_dbfs_a == pytest.approx(-20 + a_weighting_db(3100), abs=0.5)
    assert levels.ambient_dbfs_a == pytest.approx(-52.4, abs=1)
    assert levels.snr_db > 25


def test_background_is_subtracted():
    sig = synth_alarm(P.T3, level_dbfs=-20, noise_dbfs=-24, seed=4)
    assert analyze(sig).levels.alarm_dbfs_a == pytest.approx(-18.8, abs=0.8)


def test_continuous_ambient_uses_other_frequencies():
    result = analyze(synth_alarm(P.CONTINUOUS, noise_dbfs=-35))
    assert result.levels.snr_db > 15
    assert any(w.startswith("no_quiet_gap") for w in result.warnings)


def test_silence_and_tiny_input():
    silent = analyze(Signal(np.zeros(44100 * 9), 44100))
    assert silent.detection.pattern == P.NONE
    assert silent.levels.alarm_dbfs_a == -120
    with pytest.raises(InvalidAudio):
        analyze(Signal(np.zeros(100), 44100))
