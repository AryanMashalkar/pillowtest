import numpy as np
import pytest

from pillowtest.audio.bands import band_levels
from pillowtest.audio.levels import rms_dbfs
from pillowtest.domain.models import AlarmPattern as P
from pillowtest.sim.effects import clip, dc_offset, noise_gate, reverberate
from pillowtest.sim.noise import NOISES, make_noise
from pillowtest.sim.schedule import burst_schedule
from pillowtest.sim.synth import synth_alarm
from pillowtest.sim.tone import alarm_tone, attenuation_at


def test_schedules():
    assert [round(b.start, 1) for b in burst_schedule(P.T3, 6)] == [0.5, 1.5, 2.5, 4.5, 5.5]
    assert len(burst_schedule(P.T4, 6)) == 4
    assert burst_schedule(P.CONTINUOUS, 3)[0].end == 3
    assert len(burst_schedule(P.CHIRP, 12)) == 1
    assert burst_schedule(P.NONE, 12) == []


def test_level_and_seed():
    sig = synth_alarm(P.CONTINUOUS, level_dbfs=-20, seconds=2)
    assert rms_dbfs(sig.samples) == pytest.approx(-20, abs=0.1)
    a = synth_alarm(P.T3, noise_dbfs=-30, seed=5)
    np.testing.assert_array_equal(a.samples, synth_alarm(P.T3, noise_dbfs=-30, seed=5).samples)
    assert not np.array_equal(a.samples, synth_alarm(P.T3, noise_dbfs=-30, seed=6).samples)


def test_square_wave_has_harmonics():
    bands = band_levels(alarm_tone(520, 44100, 44100, -12), 44100, 3)
    third = min(bands, key=lambda f: abs(f - 1560))
    fundamental = min(bands, key=lambda f: abs(f - 520))
    assert bands[fundamental] - bands[third] == pytest.approx(9.5, abs=0.3)


def test_frequency_dependent_attenuation():
    profile = {500: 5.0, 3000: 25.0}
    assert attenuation_at(profile, 500) == 5
    assert 5 < attenuation_at(profile, 1500) < 25
    assert attenuation_at(lambda f: f / 100, 1000) == 10
    low = alarm_tone(520, 44100, 44100, -12, profile)
    high = alarm_tone(3000, 44100, 44100, -12, profile)
    assert rms_dbfs(low) - rms_dbfs(high) > 15


@pytest.mark.parametrize("kind", sorted(NOISES))
def test_noise_level(kind):
    noise = make_noise(kind, 44100, 44100, -30, np.random.default_rng(1))
    assert rms_dbfs(noise) == pytest.approx(-30, abs=0.01)


def test_effects():
    sig = synth_alarm(P.T3, noise_dbfs=-60)
    assert np.mean(noise_gate(sig).samples == 0) > 0.3
    assert np.max(clip(sig, 30).samples) == 1
    assert np.mean(dc_offset(sig, 0.1).samples) == pytest.approx(0.1, abs=0.01)
    wet = reverberate(sig, 0.5)
    after = slice(int(1.05 * 44100), int(1.2 * 44100))
    assert rms_dbfs(wet.samples[after]) > rms_dbfs(sig.samples[after]) + 10
