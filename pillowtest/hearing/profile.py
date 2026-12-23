"""Who sleeps in the room. Kept in memory only; never stored."""

from dataclasses import dataclass, field

from pillowtest.calibration.errors import InvalidInput

SEXES = ("male", "female", "unspecified")


@dataclass(frozen=True)
class SleeperProfile:
    age: int
    sex: str = "unspecified"
    known_hearing_loss: bool = False
    # Better-ear audiogram as (frequency Hz, dB HL) pairs, if known.
    audiogram: tuple[tuple[float, float], ...] = field(default=())
    sleeps_door_closed: bool = False
    removes_hearing_aids: bool = False

    def __post_init__(self) -> None:
        if not 1 <= self.age <= 120:
            raise InvalidInput("Age must be between 1 and 120.")
        if self.sex not in SEXES:
            raise InvalidInput(f"Sex must be one of {list(SEXES)}.")
        for freq, level in self.audiogram:
            if not (100 <= freq <= 10000 and -10 <= level <= 120):
                raise InvalidInput("Audiogram needs 100-10000 Hz and -10 to 120 dB HL.")

    @property
    def has_loss(self) -> bool:
        return self.known_hearing_loss or any(level > 25 for _, level in self.audiogram)


def parse_audiogram(text: str) -> tuple[tuple[float, float], ...]:
    """Parse "500:20,3000:55" into sorted pairs."""
    if not text.strip():
        return ()
    try:
        pairs = [part.split(":") for part in text.split(",")]
        result = tuple(sorted((float(freq), float(level)) for freq, level in pairs))
    except ValueError as exc:
        raise InvalidInput('Audiogram must look like "500:20,3000:55".') from exc
    if len({freq for freq, _ in result}) != len(result):
        raise InvalidInput("Audiogram repeats a frequency.")
    return result
