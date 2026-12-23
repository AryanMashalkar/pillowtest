"""Relative loudness of the beeps, for comparing two recordings from one phone."""

from fastapi import APIRouter, Request

from pillowtest.api import pipeline
from pillowtest.api.deps import WAV_BODY, Audio

router = APIRouter(tags=["level"])


@router.post("/level", openapi_extra=WAV_BODY)
def beep_level(request: Request, audio: Audio) -> dict:
    """Level relative to the phone's full scale. It is not dBA and only differences mean much."""
    analysis = pipeline.analyse(pipeline.decode(audio, request.app.state.settings.max_seconds))
    levels = analysis.levels
    return {
        "pattern": analysis.detection.pattern,
        "frequency_hz": analysis.detection.frequency_hz,
        "relative_db": round(levels.alarm_dbfs_a, 1),
        "snr_db": round(levels.snr_db, 1),
        "clipped": levels.clipped_fraction > 0.001,
        "processed": any(w.startswith(("noise_suppression", "level_fading"))
                         for w in analysis.warnings),
    }
