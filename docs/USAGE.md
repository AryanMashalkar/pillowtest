# Usage and settings

Interactive API docs: http://127.0.0.1:8000/docs . Without a recording: `GET /api/v1/demo?age=70&attenuation_db=25`.

## Typical flow

1. Calibrate: record the alarm test while a sound level meter beside the phone reads the level,
   then `POST /api/v1/devices/from-recording?device_name=phone&meter_dba=82` with the WAV as body.
2. Add a home and a room: `POST /api/v1/homes`, `POST /api/v1/homes/{id}/rooms`.
3. Test at the pillow: `POST /api/v1/analyze?device_id=1&room_id=1&door_closed=true&age=72`.
4. Compare door open and closed, view history, and download a JSON, CSV or HTML report.

## Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| PILLOWTEST_DB_PATH | pillowtest.db | SQLite file |
| PILLOWTEST_MAX_UPLOAD_MB | 20 | Largest audio upload |
| PILLOWTEST_MAX_SECONDS | 90 | Longest recording |
| PILLOWTEST_CORS_ORIGINS | (none) | Comma separated allowed origins |

## Results

The target is the greatest of 75 dBA, average background + 15 dB and maximum background + 5 dB.

| Verdict | Meaning |
| --- | --- |
| meets_target | Above the target by more than the uncertainty |
| borderline | The target is inside the uncertainty |
| below_target | Under the target by more than the uncertainty |
| inconclusive | No judgement, with the reason |

A steady (continuous) tone cannot meet the target unless you also pass `quiet_ambient_dba`, a
quiet-room level measured separately.

## Privacy

Audio is analyzed in memory and never stored. The sleeper profile is not stored, although a
saved result can contain an audibility figure and advice derived from it.
`GET /api/v1/my-data` exports and `DELETE /api/v1/my-data` erases your data.

