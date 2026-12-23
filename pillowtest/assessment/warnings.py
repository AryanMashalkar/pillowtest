"""Caveats that do not change the verdict but change how to read it."""

from pillowtest.domain.models import AlarmPattern, Analysis
from pillowtest.hearing.profile import SleeperProfile


def context_warnings(
    analysis: Analysis,
    sleeper: SleeperProfile | None,
    quiet_ambient_dba: float | None,
    measured_door_closed: bool | None,
) -> tuple[str, ...]:
    found = []
    if quiet_ambient_dba is None:
        found.append("Background was measured between beeps and may include echo of the alarm.")
    if analysis.detection.pattern == AlarmPattern.T4:
        found.append("This is the carbon monoxide pattern; the target is meant for fire alarms.")
    if sleeper:
        if sleeper.sleeps_door_closed and measured_door_closed is False:
            found.append("You sleep with the door closed but measured with it open.")
        if sleeper.removes_hearing_aids and not sleeper.audiogram:
            found.append("Hearing aids are out at night; age medians likely overstate hearing.")
        if sleeper.known_hearing_loss and not sleeper.audiogram:
            found.append("Known hearing loss without an audiogram is not in the audibility figure.")
        found.append("Audibility is estimated for an awake listener and does not predict waking.")
    return tuple(found)
