# API

- API-01 Health check: GET /api/v1/health.
- API-02 Error format: every failure returns an error code and message.
- API-03 Analyze: a WAV body returns an assessment and can be filed under a room.
- API-04 In-memory audio: audio is a raw body so it is never spooled to disk.
- API-05 Body limits: audio is capped by the upload setting and other bodies at 64 KB.
- API-06 CORS: cross-origin access is off unless origins are configured.
- API-07 OpenAPI: request examples and the binary audio body are documented.
- API-08 Demo: a synthetic alarm runs the whole flow without storing anything.
- API-09 Response headers: no-sniff, no-store, and a strict policy on HTML reports.
- API-10 Calibrate from recording: upload the test recording with its meter reading.
- API-11 Threshold lookup: an estimated hearing threshold for a sleeper at a chosen frequency.
- API-12 Id and door checks: oversized ids, and saving without a door state, are rejected.
