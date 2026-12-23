"""Burst timing of each temporal pattern."""

from pillowtest.domain.models import AlarmPattern, Burst

CHIRP_SECONDS = 0.03
CHIRP_PERIOD = 30.0


def burst_schedule(pattern: AlarmPattern, seconds: float, start: float = 0.5) -> list[Burst]:
    """Ideal on-intervals inside [0, seconds], first burst at `start`."""
    if pattern == AlarmPattern.NONE:
        return []
    if pattern == AlarmPattern.CONTINUOUS:
        return [Burst(0.0, seconds)]
    on, count, gap, period = {
        AlarmPattern.T3: (0.5, 3, 0.5, 4.0),
        AlarmPattern.T4: (0.1, 4, 0.1, 5.7),
        AlarmPattern.CHIRP: (CHIRP_SECONDS, 1, 0.0, CHIRP_PERIOD),
    }[pattern]
    bursts = []
    cycle = start
    while cycle < seconds:
        for i in range(count):
            begin = cycle + i * (on + gap)
            if begin < seconds:
                bursts.append(Burst(begin, min(begin + on, seconds)))
        cycle += period
    return bursts
