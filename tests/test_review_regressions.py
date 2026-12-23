"""Regressions for wrong reassuring verdicts and hostile input found in review."""

import numpy as np
import pytest
from fastapi.testclient import TestClient

from pillowtest.api.app import create_app
from pillowtest.assessment.core import assess
from pillowtest.audio.wavio import read_wav, write_wav
from pillowtest.calibration.core import from_analysis, from_readings, from_reference
from pillowtest.calibration.errors import InvalidInput
from pillowtest.core.config import Settings
from pillowtest.detection.analyze import analyze
from pillowtest.detection.patterns import classify
from pillowtest.domain.models import AlarmPattern, Burst, Calibration, Signal, Verdict
from pillowtest.hearing.audibility import audibility_margin_db
from pillowtest.hearing.profile import SleeperProfile
from pillowtest.sim.effects import noise_gate
from pillowtest.sim.synth import synth_alarm
from pillowtest.storage import homes, insights, measurements
from pillowtest.storage.db import connect
from tests.wavs import float_wav

LOUD = Calibration(offset_db=120.0, uncertainty_db=2.0, method="reference_meter")
RATE = 44100


def alarm(pattern=AlarmPattern.T3, **kwargs):
    return synth_alarm(pattern, noise_dbfs=-60.0, **kwargs)


@pytest.mark.parametrize("seconds", [0.4, 3.0, 6.0])
def test_short_beep_gets_no_verdict(seconds):
    result = assess(analyze(alarm(AlarmPattern.CONTINUOUS, seconds=seconds)), LOUD, None)
    assert result.verdict == Verdict.INCONCLUSIVE


def test_steady_tone_needs_a_quiet_room_level_to_pass():
    analysis = analyze(alarm(AlarmPattern.CONTINUOUS))
    assert assess(analysis, LOUD, None).verdict == Verdict.INCONCLUSIVE
    measured = assess(analysis, LOUD, None, quiet_ambient_dba=40)
    assert measured.verdict == Verdict.MEETS_TARGET


def test_gated_recording_cannot_pass_or_calibrate():
    analysis = analyze(noise_gate(alarm()))
    assert any(w.startswith("noise_suppression") for w in analysis.warnings)
    assert assess(analysis, LOUD, None).verdict == Verdict.INCONCLUSIVE
    with pytest.raises(InvalidInput):
        from_analysis(analysis, 85)


def test_chirp_cannot_calibrate():
    with pytest.raises(InvalidInput):
        from_analysis(analyze(alarm(AlarmPattern.CHIRP)), 85)


def test_implausible_offset_is_rejected():
    with pytest.raises(InvalidInput):
        from_reference(-110, 90)
    with pytest.raises(InvalidInput):
        from_readings([(-20, 80), (-3, 40)])


def test_one_bang_does_not_raise_the_level():
    clean = alarm(level_dbfs=-30)
    samples = clean.samples.copy()
    start, length = int(0.7 * RATE), int(0.12 * RATE)
    samples[start + int(0.8 * RATE) : start + int(0.8 * RATE) + length] += (
        0.12 * np.random.default_rng(0).standard_normal(length)
    )
    noisy = analyze(Signal(np.clip(samples, -1, 1), RATE))
    assert noisy.detection.pattern == AlarmPattern.T3
    assert noisy.levels.alarm_dbfs_a == pytest.approx(
        analyze(clean).levels.alarm_dbfs_a, abs=0.5
    )


def test_one_clipped_stereo_channel_is_reported():
    left = np.clip(alarm().samples * 8, -1, 1)
    data = float_wav(np.column_stack([left, left * 0.1]), RATE)
    assert analyze(read_wav(data, 90)).levels.clipped_fraction > 0.001


def test_long_silence_does_not_dilute_clipping():
    loud = np.clip(alarm().samples * 4.1, -1, 1)
    quiet = np.random.default_rng(0).normal(0, 0.001, 70 * RATE)
    signal = Signal(np.concatenate([loud, quiet]), RATE)
    assert analyze(signal).levels.clipped_fraction > 0.05


def test_huge_float_samples_stay_finite():
    a = 1e308  # this order makes a plain mean compute inf - inf
    frames = np.tile([a, a, 0, 0, -a, -a, 0, 0], (RATE, 1))
    assert np.isfinite(read_wav(float_wav(frames, RATE, bits=64), 90).samples).all()


def test_ranking_keeps_the_worse_door_state(tmp_path):
    with connect(str(tmp_path / "r.db")) as conn:
        home = homes.add_home(conn, "a", "H")
        room = homes.add_room(conn, "a", home["id"], "Bed")
        for closed, level in ((True, -55.0), (False, -20.0)):
            result = assess(analyze(alarm(level_dbfs=level)), LOUD, None)
            measurements.save(conn, "a", room["id"], result, closed)
        assert insights.rank_rooms(conn, "a", home["id"])[0]["verdict"] == "below_target"


def test_recalibration_widens_door_comparison(tmp_path):
    analysis = analyze(alarm())
    with connect(str(tmp_path / "c.db")) as conn:
        home = homes.add_home(conn, "a", "H")
        room = homes.add_room(conn, "a", home["id"], "Bed")
        for closed, offset in ((False, 100.0), (True, 110.0)):
            result = assess(analysis, Calibration(offset, 4.0, "reference_meter"), None)
            measurements.save(conn, "a", room["id"], result, closed, "phone")
        assert insights.door_comparison(conn, "a", room["id"])["uncertainty_db"] > 3


def test_audibility_uses_the_measurement_a_weighting():
    sleeper = SleeperProfile(40)
    gap = audibility_margin_db(80, 1000, sleeper) - audibility_margin_db(70, 1000, sleeper)
    assert gap == pytest.approx(10, abs=0.11)


def test_real_audio_through_the_api(tmp_path):
    with TestClient(create_app(Settings(db_path=str(tmp_path / "e.db")))) as client:
        def post(path, body, **params):
            return client.post("/api/v1" + path, content=body, params=params)

        good = write_wav(alarm())
        device = post("/devices/from-recording", good, device_name="p", meter_dba=95).json()
        verdict = post("/analyze", good, device_id=device["id"]).json()["assessment"]
        assert verdict["verdict"] == "meets_target"
        noise = Signal(np.random.default_rng(1).normal(0, 0.1, 12 * RATE), RATE)
        chirp = alarm(AlarmPattern.CHIRP)
        for sig in (noise, chirp):
            body = post("/analyze", write_wav(sig), device_id=device["id"]).json()
            assert body["assessment"]["verdict"] == "inconclusive"
        nan = float_wav(np.full((RATE, 1), np.nan), RATE)
        for hostile in (good[:200], b"RIFF", nan):
            assert post("/analyze", hostile).status_code == 400
        for rate in (8000, 11025, 96000):
            wav = write_wav(alarm(sample_rate=rate))
            body = post("/analyze", wav, device_id=device["id"]).json()
            assert body["assessment"]["verdict"] == "meets_target", rate
        other = {"X-PillowTest-Key": "z" * 32}
        response = client.post("/api/v1/analyze", content=good, headers=other,
                               params={"device_id": device["id"]})
        assert response.status_code == 404


def test_alarm_heard_while_its_level_changes_is_still_read() -> None:
    """A real recording failed: the phone moved, so later beeps got weaker and uneven."""
    sig = synth_alarm(AlarmPattern.T3, noise_dbfs=-70, seconds=12)
    t = np.arange(len(sig.samples)) / sig.sample_rate
    flutter = 10 ** (-6 * (np.sin(2 * np.pi * 4 * t) > 0.3) / 20)
    gain = np.where(t > 3.5, 10 ** (-12 / 20) * flutter, 1.0)
    detection = analyze(Signal(sig.samples * gain, sig.sample_rate)).detection
    assert detection.pattern == AlarmPattern.T3
    assert len(detection.bursts) >= 8


def test_t3_lengthened_by_room_echo_is_still_t3() -> None:
    """Burst times from a real recording through a door: echo stretched the beeps."""
    starts = [0.8, 1.8, 2.3, 2.8, 4.8, 5.8, 6.8, 8.8, 9.8, 10.8, 12.8, 13.8, 14.8, 16.8, 17.8,
              18.8, 20.8, 21.8, 22.8, 24.8, 25.8, 26.8, 28.8]
    lengths = [.71, .38, .2, .67, .68, .67, .7, .66, .64, .65, .64, .64, .75, .7, .7, .69, .69,
               .7, .7, .73, .72, .72, .56]
    bursts = tuple(Burst(a, a + n) for a, n in zip(starts, lengths, strict=True))
    assert classify(bursts, 29.4)[0] == AlarmPattern.T3
