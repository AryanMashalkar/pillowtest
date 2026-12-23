"""Try the whole flow on a synthetic alarm, with no recording and nothing stored."""

from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Query

from pillowtest.api import pipeline
from pillowtest.api.deps import Sleeper
from pillowtest.assessment.core import assess
from pillowtest.domain.models import AlarmPattern, Calibration

router = APIRouter(tags=["demo"])

# Invented offset so the demo can show a verdict. It describes no real phone.
DEMO_CALIBRATION = Calibration(offset_db=97.0, uncertainty_db=2.0, method="reference_meter")


@router.get("/demo")
def demo(
    sleeper: Sleeper,
    pattern: AlarmPattern = AlarmPattern.T3,
    attenuation_db: Annotated[float, Query(ge=0, le=60)] = 0.0,
) -> dict:
    analysis = pipeline.analyse(pipeline.synthesize(pattern, attenuation_db))
    result = assess(analysis, DEMO_CALIBRATION, sleeper)
    return {
        "synthetic": True,
        "notice": "Synthetic sound and an invented calibration. Not a measurement of any home.",
        "assessment": asdict(result),
    }
