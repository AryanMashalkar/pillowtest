"""Hearing threshold estimate and listening simulation."""

from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Query, Request, Response

from pillowtest.api import pipeline
from pillowtest.api.deps import WAV_BODY, Audio, Sleeper
from pillowtest.calibration.errors import InvalidInput
from pillowtest.hearing.audibility import threshold_at
from pillowtest.hearing.profile import SleeperProfile
from pillowtest.hearing.simulate import simulate

router = APIRouter(prefix="/hearing", tags=["hearing"])


def _required(sleeper: SleeperProfile | None) -> SleeperProfile:
    if sleeper is None:
        raise InvalidInput("Give the sleeper's age.")
    return sleeper


@router.get("/threshold")
def threshold(sleeper: Sleeper,
              frequency_hz: Annotated[float, Query(ge=125, le=8000)] = 3100.0) -> dict:
    found = threshold_at(_required(sleeper), frequency_hz)
    return asdict(found) | {"frequency_hz": frequency_hz}


@router.post("/simulate", openapi_extra=WAV_BODY)
def simulate_hearing(request: Request, audio: Audio, sleeper: Sleeper) -> Response:
    signal = pipeline.decode(audio, request.app.state.settings.max_seconds)
    wav = pipeline.encode(simulate(signal, _required(sleeper)))
    return Response(wav, media_type="audio/wav")
