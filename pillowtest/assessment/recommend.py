"""Plain-language next steps for an assessment."""

from pillowtest.assessment.sources import APP, BRUCK, NFPA72, USFA
from pillowtest.assessment.types import Assessment, Recommendation
from pillowtest.domain.models import AlarmPattern, Verdict
from pillowtest.hearing.profile import SleeperProfile

OLDER_AGE = 65
LOW_FREQUENCY_MAX_HZ = 600.0
LOW_AUDIBILITY_DB = 30.0


def _sound_level(result: Assessment) -> list[Recommendation]:
    if result.verdict not in (Verdict.BELOW_TARGET, Verdict.BORDERLINE):
        return []
    return [
        Recommendation(
            "bedroom_alarm",
            "Put a smoke alarm inside the bedroom as well as outside it.",
            USFA,
        ),
        Recommendation(
            "interconnect",
            "Use interconnected alarms so that when one sounds, they all sound.",
            USFA,
        ),
        Recommendation(
            "retest_after_change",
            "After any change, test again with the phone on the pillow and the door as you sleep.",
            NFPA72,
        ),
    ]


def _sleeper(result: Assessment, sleeper: SleeperProfile | None) -> list[Recommendation]:
    if sleeper is None:
        return []
    weak = (
        result.audibility_margin_db is not None
        and result.audibility_margin_db < LOW_AUDIBILITY_DB
    )
    if not (sleeper.has_loss or sleeper.age >= OLDER_AGE or sleeper.removes_hearing_aids or weak):
        return []
    found = [
        Recommendation(
            "bed_shaker",
            "Consider an alarm with a bed or pillow shaker. Do not rely on a strobe light alone.",
            BRUCK,
        )
    ]
    if result.frequency_hz is None or result.frequency_hz > LOW_FREQUENCY_MAX_HZ:
        found.append(
            Recommendation(
                "low_frequency",
                "Consider a 520 Hz square-wave alarm: in one study it woke more hard of hearing "
                "adults than the usual high-pitched tone.",
                BRUCK,
            )
        )
    return found


def _retest(result: Assessment) -> list[Recommendation]:
    if result.verdict != Verdict.INCONCLUSIVE:
        return []
    if result.pattern == AlarmPattern.CHIRP:
        return [
            Recommendation(
                "chirp_battery",
                "A single chirp often means a low battery. Replace the battery, then press test.",
                APP,
            )
        ]
    return [
        Recommendation(
            "retest",
            "Record again: calibrate first, put the phone on the pillow and capture the whole "
            "alarm test without clipping.",
            APP,
        )
    ]


def recommend(result: Assessment, sleeper: SleeperProfile | None) -> tuple[Recommendation, ...]:
    always = [
        Recommendation("test_monthly", "Test every smoke alarm once a month.", USFA),
    ]
    return tuple(_retest(result) + _sound_level(result) + _sleeper(result, sleeper) + always)
