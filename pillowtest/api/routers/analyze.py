"""Analyse a recording and optionally file the result under a room."""

from dataclasses import asdict
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Query, Request

from pillowtest.api import pipeline
from pillowtest.api.deps import MAX_ID, WAV_BODY, Audio, Db, Owner, Sleeper
from pillowtest.assessment.core import assess
from pillowtest.calibration.core import UNCALIBRATED
from pillowtest.calibration.errors import InvalidInput
from pillowtest.storage import devices, homes, measurements

router = APIRouter(tags=["analyze"])


@router.post("/analyze", openapi_extra=WAV_BODY)
def analyze_recording(
    request: Request, audio: Audio, db: Db, owner: Owner, sleeper: Sleeper,
    device_id: Annotated[int | None, Query(ge=1, le=MAX_ID)] = None,
    room_id: Annotated[int | None, Query(ge=1, le=MAX_ID)] = None,
    door_closed: bool | None = None,
    quiet_ambient_dba: float | None = None,
    max_ambient_dba: float | None = None,
) -> dict:
    profile = devices.get(db, owner, device_id) if device_id is not None else None
    if room_id is not None:
        homes.get_room(db, owner, room_id)
        if door_closed is None:
            raise InvalidInput("Say whether the door was open or closed to save a result.")
    calibration = profile.effective_calibration(datetime.now(UTC)) if profile else UNCALIBRATED
    signal = pipeline.decode(audio, request.app.state.settings.max_seconds)
    result = assess(
        pipeline.analyse(signal), calibration, sleeper,
        quiet_ambient_dba=quiet_ambient_dba, max_ambient_dba=max_ambient_dba,
        measured_door_closed=door_closed,
    )
    saved = None
    if room_id is not None:
        name = profile.name if profile else None
        saved = measurements.save(db, owner, room_id, result, door_closed, name)["id"]
    return {"assessment": asdict(result), "measurement_id": saved}
