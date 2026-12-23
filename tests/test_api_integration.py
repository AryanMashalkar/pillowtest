"""The API against the real audio, detection and simulator modules (no stubs)."""

import pytest
from fastapi.testclient import TestClient

from pillowtest.api.app import create_app
from pillowtest.core.config import Settings


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(Settings(db_path=str(tmp_path / "i.db"))))


def test_recording_to_verdict(client):
    from pillowtest.audio.wavio import write_wav
    from pillowtest.domain.models import AlarmPattern
    from pillowtest.sim.synth import synth_alarm

    wav = write_wav(synth_alarm(AlarmPattern.T3, noise_dbfs=-60))
    device = client.post("/api/v1/devices/from-recording", content=wav,
                         params={"device_name": "p", "meter_dba": 85}).json()
    body = client.post("/api/v1/analyze", content=wav,
                       params={"device_id": device["id"], "age": 70}).json()
    assert body["assessment"]["verdict"] == "meets_target"
    assert body["assessment"]["level_dba"] == pytest.approx(85, abs=0.2)
    filtered = client.post("/api/v1/hearing/simulate", content=wav, params={"age": 75})
    assert filtered.content[:4] == b"RIFF"


@pytest.mark.parametrize("pattern,attenuation,verdict", [
    ("t3", 0, "meets_target"), ("t3", 25, "below_target"), ("chirp", 0, "inconclusive"),
    ("none", 0, "inconclusive"),
])
def test_demo_scenarios(client, pattern, attenuation, verdict):
    params = {"pattern": pattern, "attenuation_db": attenuation}
    assert client.get("/api/v1/demo", params=params).json()["assessment"]["verdict"] == verdict


def test_silence_is_inconclusive_not_an_error(client):
    import numpy as np

    from pillowtest.audio.wavio import write_wav
    from pillowtest.domain.models import Signal

    wav = write_wav(Signal(np.zeros(3 * 16000), 16000))
    response = client.post("/api/v1/analyze", content=wav)
    assert response.status_code == 200
    assert response.json()["assessment"]["verdict"] == "inconclusive"
