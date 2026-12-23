import numpy as np
import pytest
from fastapi.testclient import TestClient

from pillowtest.api import pipeline
from pillowtest.api.app import create_app
from pillowtest.core.config import Settings
from pillowtest.core.errors import InvalidAudio
from pillowtest.domain.models import AlarmPattern, Analysis, Detection, Levels, Signal

KEY = {"X-PillowTest-Key": "k" * 32}


@pytest.fixture(autouse=True)
def stub_audio(monkeypatch):
    def decode(data, max_seconds):
        if data == b"bad":
            raise InvalidAudio("Not a WAV file.")
        return Signal(np.zeros(800), 8000)

    monkeypatch.setattr(pipeline, "decode", decode)
    monkeypatch.setattr(pipeline, "encode", lambda sig: b"RIFF")
    monkeypatch.setattr(pipeline, "synthesize", lambda p, a: Signal(np.zeros(8), 8000))
    monkeypatch.setattr(pipeline, "analyse", lambda sig: Analysis(
        Detection(AlarmPattern.T3, 0.9, 3100.0), Levels(-20.0, -60.0, -3.0, 0.0)))


@pytest.fixture
def client(tmp_path):
    settings = Settings(db_path=str(tmp_path / "a.db"), max_upload_mb=1, max_seconds=30)
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def post(client, url, **kwargs):
    response = client.post("/api/v1" + url, **kwargs)
    assert response.status_code < 300, response.text
    return response.json()


def make_room(client, headers=None):
    home = post(client, "/homes", json={"name": "H"}, headers=headers)
    room = {"name": "Bed"}
    return home, post(client, f"/homes/{home['id']}/rooms", json=room, headers=headers)


def make_device(client):
    body = {"device_name": "p", "readings": [{"measured_dbfs_a": -20, "meter_dba": 80}]}
    return post(client, "/devices", json=body)


def test_health_and_headers(client):
    response = client.get("/api/v1/health")
    assert response.json() == {"status": "ok"}
    assert response.headers["x-content-type-options"] == "nosniff"


def test_error_shape(client):
    missing = client.get("/api/v1/measurements/9")
    assert missing.status_code == 404 and missing.json()["error"]["code"] == "not_found"
    invalid = client.post("/api/v1/homes", json={})
    assert invalid.json()["error"]["code"] == "invalid_input"
    assert client.get("/api/v1/nope").json()["error"]["code"] == "http_error"


def test_uncalibrated_analysis_is_inconclusive(client):
    body = post(client, "/analyze", content=b"wav")
    assert body["assessment"]["verdict"] == "inconclusive" and body["measurement_id"] is None


def test_full_flow(client):
    home, room = make_room(client)
    device = make_device(client)
    for closed in (False, True):
        body = post(client, "/analyze", content=b"wav", params={
            "device_id": device["id"], "room_id": room["id"], "door_closed": closed,
            "age": 80, "sex": "female"})
    assert body["assessment"]["verdict"] == "meets_target"
    assert body["assessment"]["audibility_margin_db"] is not None
    base = f"/api/v1/rooms/{room['id']}"
    assert len(client.get(base + "/history").json()) == 2
    rows = client.get(f"/api/v1/homes/{home['id']}/report", params={"format": "csv"}).text
    assert ",Bed," in rows
    assert client.get(base + "/door-comparison").json()["available"]
    assert client.get(base + "/trend").json()["available"] is False
    ranking = client.get(f"/api/v1/homes/{home['id']}/ranking").json()
    assert ranking[0]["verdict"] == "meets_target"
    assert client.get("/api/v1/reminders").json() == []
    measurement = f"/api/v1/measurements/{body['measurement_id']}"
    assert client.get(measurement).json()["door_closed"] is True
    for url in (measurement, f"/api/v1/homes/{home['id']}"):
        for fmt, kind in (("json", "application/json"), ("csv", "text/csv"),
                          ("html", "text/html")):
            report = client.get(f"{url}/report", params={"format": fmt})
            assert report.status_code == 200 and report.headers["content-type"].startswith(kind)
    assert "default-src 'none'" in report.headers["content-security-policy"]
    assert client.delete(measurement).status_code == 204
    assert client.get(measurement).status_code == 404


def test_editing_and_deleting(client):
    home, room = make_room(client)
    assert client.put(f"/api/v1/homes/{home['id']}", json={"name": "N"}).json()["name"] == "N"
    updated = client.put(f"/api/v1/rooms/{room['id']}",
                         json={"name": "Den", "is_bedroom": False})
    assert updated.json()["is_bedroom"] is False
    assert len(client.get(f"/api/v1/homes/{home['id']}/rooms").json()) == 1
    assert client.delete(f"/api/v1/rooms/{room['id']}").status_code == 204
    assert client.delete(f"/api/v1/homes/{home['id']}").status_code == 204
    assert client.get("/api/v1/homes").json() == []
    device = make_device(client)
    assert client.get("/api/v1/devices").json()[0]["stale"] is False
    assert client.delete(f"/api/v1/devices/{device['id']}").status_code == 204


def test_calibrate_from_recording(client):
    body = post(client, "/devices/from-recording", content=b"wav",
                params={"device_name": "p", "meter_dba": 82})
    assert body["offset_db"] == 102


def test_keys_isolate_data_and_erase(client):
    home, _ = make_room(client, KEY)
    assert client.get("/api/v1/homes").json() == []
    assert client.get(f"/api/v1/homes/{home['id']}/rooms").status_code == 404
    assert client.get("/api/v1/my-data", headers=KEY).json()["homes"][0]["name"] == "H"
    erased = client.delete("/api/v1/my-data", headers=KEY).json()
    assert erased == {"deleted": {"homes": 1, "devices": 0}}
    short = client.get("/api/v1/homes", headers={"X-PillowTest-Key": "abc"})
    assert short.status_code == 422


def test_upload_limits(client):
    big = b"0" * (1024 * 1024 + 1)
    assert client.post("/api/v1/analyze", content=big).status_code == 413
    chunked = client.post("/api/v1/analyze", content=iter([big[:600_000], big[:600_000]]))
    assert chunked.status_code == 413
    assert client.post("/api/v1/analyze", content=b"").status_code == 422
    assert client.post("/api/v1/analyze", content=b"bad").json()["error"]["code"] == \
        "invalid_audio"


def test_bad_room_is_rejected_before_analysis(client):
    response = client.post("/api/v1/analyze", content=b"wav", params={"room_id": 5})
    assert response.status_code == 404


def test_hearing_endpoints(client):
    found = client.get("/api/v1/hearing/threshold", params={"age": 70}).json()
    assert found["source"] == "iso7029_median" and found["approximate"]
    assert client.get("/api/v1/hearing/threshold").status_code == 422
    wav = client.post("/api/v1/hearing/simulate", content=b"wav", params={"age": 70})
    assert wav.content == b"RIFF" and wav.headers["content-type"] == "audio/wav"


def test_demo_is_labelled_and_stores_nothing(client):
    body = client.get("/api/v1/demo", params={"age": 65}).json()
    assert body["synthetic"] and body["assessment"]["verdict"] == "borderline"
    assert client.get("/api/v1/my-data").json() == {"homes": [], "devices": []}


def test_cors_is_opt_in(monkeypatch, tmp_path):
    def allowed():
        app = create_app(Settings(db_path=str(tmp_path / "c.db")))
        response = TestClient(app).get("/api/v1/health", headers={"Origin": "http://a.test"})
        return response.headers.get("access-control-allow-origin")

    assert allowed() is None
    monkeypatch.setenv("PILLOWTEST_CORS_ORIGINS", "http://a.test")
    assert allowed() == "http://a.test"


def test_openapi_has_examples_and_audio_body(client):
    spec = client.get("/openapi.json").json()
    assert "audio/wav" in spec["paths"]["/api/v1/analyze"]["post"]["requestBody"]["content"]
    assert spec["components"]["schemas"]["HomeIn"]["examples"]


def test_json_bodies_are_capped(client):
    huge = b'{"name": "' + b"x" * 70_000 + b'"}'
    headers = {"Content-Type": "application/json"}
    response = client.post("/api/v1/homes", content=huge, headers=headers)
    assert response.status_code == 413 and response.json()["error"]["code"] == "too_large"
    parts = iter([huge[:40_000], huge[40_000:]])
    assert client.post("/api/v1/homes", content=parts, headers=headers).status_code == 413


def test_saving_needs_the_door_state(client):
    _, room = make_room(client)
    response = client.post("/api/v1/analyze", content=b"wav", params={"room_id": room["id"]})
    assert response.status_code == 422 and "door" in response.json()["error"]["message"]


def test_oversized_ids_are_rejected(client):
    assert client.get(f"/api/v1/measurements/{10**30}").status_code == 422
