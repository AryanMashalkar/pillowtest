"""Result of an assessment (not part of the shared domain models)."""

from dataclasses import dataclass, field

from pillowtest.domain.models import AlarmPattern, Verdict


@dataclass(frozen=True)
class Recommendation:
    id: str
    text: str
    source: str


@dataclass(frozen=True)
class Assessment:
    verdict: Verdict
    reason: str
    pattern: AlarmPattern
    frequency_hz: float | None = None
    level_dba: float | None = None
    ambient_dba: float | None = None
    target_dba: float | None = None
    target_basis: str | None = None
    margin_db: float | None = None
    uncertainty_db: float | None = None
    calibration_offset_db: float | None = None
    audibility_margin_db: float | None = None
    threshold_approximate: bool | None = None
    warnings: tuple[str, ...] = field(default=())
    recommendations: tuple[Recommendation, ...] = field(default=())
