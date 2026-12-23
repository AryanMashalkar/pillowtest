import pytest

from pillowtest.assessment.core import assess
from pillowtest.assessment.target import sleeping_area_target
from pillowtest.calibration.core import UNCALIBRATED
from pillowtest.calibration.errors import InvalidInput
from pillowtest.domain.models import (
    AlarmPattern,
    Analysis,
    Calibration,
    Detection,
    Levels,
    Verdict,
)
from pillowtest.hearing.profile import SleeperProfile

CAL = Calibration(100.0, 2.0, "reference_meter")  # combined band is 2.5 dB


def analysis(alarm=-20.0, ambient=-60.0, pattern=AlarmPattern.T3, confidence=0.9, clipped=0.0,
             freq=3100.0, warnings=()):
    return Analysis(Detection(pattern, confidence, freq),
                    Levels(alarm, ambient, -3.0, clipped), warnings)


def test_target_takes_the_greatest_clause():
    assert sleeping_area_target(40).basis == "75 dBA floor"
    assert sleeping_area_target(65).dba == 80
    assert sleeping_area_target(50, 78).dba == 83


@pytest.mark.parametrize("alarm,verdict", [
    (-20, Verdict.MEETS_TARGET), (-24, Verdict.BORDERLINE), (-26, Verdict.BORDERLINE),
    (-30, Verdict.BELOW_TARGET),
])
def test_verdict_band(alarm, verdict):
    result = assess(analysis(alarm=alarm), CAL, None)
    assert result.verdict == verdict and result.target_dba == 75
    assert result.uncertainty_db == 2.5
    assert result.margin_db == pytest.approx(alarm + 100 - 75)


@pytest.mark.parametrize("kwargs,calibration,words", [
    ({"pattern": AlarmPattern.NONE}, CAL, "No alarm"),
    ({"pattern": AlarmPattern.CHIRP}, CAL, "chirp"),
    ({"confidence": 0.2}, CAL, "uncertain"),
    ({"clipped": 0.02}, CAL, "clipped"),
    ({}, UNCALIBRATED, "calibrated"),
    ({"ambient": -23}, CAL, "background"),
])
def test_inconclusive_reasons(kwargs, calibration, words):
    result = assess(analysis(**kwargs), calibration, None)
    assert result.verdict == Verdict.INCONCLUSIVE and words in result.reason
    assert result.level_dba is None and result.margin_db is None


def test_quiet_and_maximum_background_refine_the_target():
    result = assess(analysis(), CAL, None, quiet_ambient_dba=62, max_ambient_dba=77)
    assert result.ambient_dba == 62 and result.target_dba == 82
    with pytest.raises(InvalidInput):
        assess(analysis(), CAL, None, quiet_ambient_dba=float("nan"))


def test_context_warnings():
    sleeper = SleeperProfile(70, known_hearing_loss=True, sleeps_door_closed=True,
                             removes_hearing_aids=True)
    text = " ".join(assess(analysis(pattern=AlarmPattern.T4, warnings=("short",)), CAL, sleeper,
                           measured_door_closed=False).warnings)
    for part in ("short", "echo", "carbon monoxide", "door closed", "Hearing aids",
                 "without an audiogram", "does not predict waking"):
        assert part in text


def test_audibility_margin_drops_with_age():
    young = assess(analysis(), CAL, SleeperProfile(25, "male"))
    old = assess(analysis(), CAL, SleeperProfile(80, "male"))
    assert young.audibility_margin_db > old.audibility_margin_db
    assert young.threshold_approximate  # 3100 Hz is between tabulated frequencies


def ids(result):
    return {r.id for r in result.recommendations}


def test_recommendations_follow_the_result():
    weak = assess(analysis(alarm=-35), CAL, SleeperProfile(75))
    assert {"bedroom_alarm", "interconnect", "bed_shaker", "low_frequency",
            "test_monthly"} <= ids(weak)
    fine = assess(analysis(), CAL, SleeperProfile(30))
    assert ids(fine) == {"test_monthly"}
    assert "chirp_battery" in ids(assess(analysis(pattern=AlarmPattern.CHIRP), CAL, None))
    assert "retest" in ids(assess(analysis(), UNCALIBRATED, None))
    low = assess(analysis(alarm=-35, freq=520), CAL, SleeperProfile(75))
    assert "low_frequency" not in ids(low)


def test_every_recommendation_has_a_source_and_no_result_says_safe():
    result = assess(analysis(alarm=-35), CAL, SleeperProfile(75))
    assert all(r.source for r in result.recommendations)
    words = [result.reason, *result.warnings, *(r.text for r in result.recommendations)]
    assert "safe" not in " ".join(words).lower()
