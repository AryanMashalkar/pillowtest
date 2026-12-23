"""Calibrate phones and manage saved profiles."""

from datetime import UTC, datetime

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field

from pillowtest.api import pipeline
from pillowtest.api.deps import WAV_BODY, Audio, Db, Id, Owner
from pillowtest.calibration.core import from_analysis, from_readings
from pillowtest.calibration.profiles import DeviceProfile
from pillowtest.storage import devices

router = APIRouter(tags=["calibration"])


class Reading(BaseModel):
    measured_dbfs_a: float
    meter_dba: float


class CalibrationRequest(BaseModel):
    device_name: str = Field(max_length=80)
    readings: list[Reading] = Field(min_length=1, max_length=20)
    meter_class: str = "class2"
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"device_name": "my phone",
                 "readings": [{"measured_dbfs_a": -20.5, "meter_dba": 78.0}]}
            ]
        }
    )


def view(profile: DeviceProfile) -> dict:
    now = datetime.now(UTC)
    return {
        "id": profile.id,
        "name": profile.name,
        "offset_db": profile.calibration.offset_db,
        "uncertainty_db": profile.effective_calibration(now).uncertainty_db,
        "method": profile.calibration.method,
        "created_at": profile.created_at.isoformat(),
        "stale": profile.is_stale(now),
    }


@router.post("/devices", status_code=201)
def calibrate(body: CalibrationRequest, db: Db, owner: Owner) -> dict:
    pairs = [(r.measured_dbfs_a, r.meter_dba) for r in body.readings]
    calibration = from_readings(pairs, body.meter_class)
    return view(devices.save(db, owner, body.device_name, calibration))


@router.post("/devices/from-recording", status_code=201, openapi_extra=WAV_BODY)
def calibrate_from_recording(
    request: Request, audio: Audio, db: Db, owner: Owner,
    device_name: str, meter_dba: float, meter_class: str = "class2",
) -> dict:
    signal = pipeline.decode(audio, request.app.state.settings.max_seconds)
    calibration = from_analysis(pipeline.analyse(signal), meter_dba, meter_class)
    return view(devices.save(db, owner, device_name, calibration))


@router.get("/devices")
def list_devices(db: Db, owner: Owner) -> list[dict]:
    return [view(p) for p in devices.list_all(db, owner)]


@router.delete("/devices/{device_id}", status_code=204)
def delete_device(device_id: Id, db: Db, owner: Owner) -> None:
    devices.delete(db, owner, device_id)
