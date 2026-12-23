"""The /level route and the bundled door recordings."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pillowtest.api.app import WEB, create_app
from pillowtest.audio.wavio import write_wav
from pillowtest.core.config import Settings
from pillowtest.domain.models import AlarmPattern
from pillowtest.sim.synth import synth_alarm


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    return TestClient(create_app(Settings(db_path=str(tmp_path / "level.db"))))


def level(client: TestClient, wav: bytes) -> dict:
    response = client.post("/api/v1/level", content=wav, headers={"Content-Type": "audio/wav"})
    assert response.status_code == 200
    return response.json()


def test_difference_matches_the_attenuation(client: TestClient) -> None:
    readings = [level(client, write_wav(synth_alarm(AlarmPattern.T3, noise_dbfs=-70,
                                                    attenuation_db=a))) for a in (0, 18)]
    assert readings[0]["relative_db"] - readings[1]["relative_db"] == pytest.approx(18, abs=1)


def test_bundled_recordings_show_the_door_effect(client: TestClient) -> None:
    opened, closed = (level(client, (WEB / "samples" / f"door-{n}.wav").read_bytes())
                      for n in ("open", "closed"))
    assert opened["pattern"] == closed["pattern"] == "t3"
    assert 20 < opened["relative_db"] - closed["relative_db"] < 26
