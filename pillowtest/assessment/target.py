"""NFPA 72 sleeping-area audibility target, measured at pillow level."""

from dataclasses import dataclass

FLOOR_DBA = 75.0
ABOVE_AVERAGE_DB = 15.0
ABOVE_MAXIMUM_DB = 5.0


@dataclass(frozen=True)
class Target:
    dba: float
    basis: str  # which of the three clauses set the number


def sleeping_area_target(
    average_ambient_dba: float, max_ambient_dba: float | None = None
) -> Target:
    """Greatest of 75 dBA, average ambient + 15 dB and maximum ambient + 5 dB."""
    options = [
        (FLOOR_DBA, "75 dBA floor"),
        (average_ambient_dba + ABOVE_AVERAGE_DB, "average background + 15 dB"),
    ]
    if max_ambient_dba is not None:
        options.append((max_ambient_dba + ABOVE_MAXIMUM_DB, "maximum background + 5 dB"))
    dba, basis = max(options, key=lambda option: option[0])
    return Target(round(dba, 1), basis)
